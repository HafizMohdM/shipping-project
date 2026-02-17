from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import json
import shutil
import os
from pathlib import Path

from shipment_extractor.extraction.llm_extractor import LLMExtractor
from shipment_extractor.postprocessing.port_mapper import PortMapper
from shipment_extractor.postprocessing.unit_normalizer import normalize_weight, normalize_volume
from shipment_extractor.postprocessing.business_rules import determine_product_line, default_incoterm
from shipment_extractor.config.settings import settings
from shipment_extractor.evaluation.evaluator import calculate_metrics

app = FastAPI(title="Shipment Extraction API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Components
port_mapper = PortMapper()
extractor = LLMExtractor(port_mapper=port_mapper)

class EmailInput(BaseModel):
    subject: str
    body: str
    sender_email: str
    to_emails: str
    cc_emails: Optional[str] = ""

@app.post("/extract")
async def extract_email(email: EmailInput):
    try:
        # 1. Combine Text
        full_text = f"Subject: {email.subject}\nBody: {email.body}"
        
        # 2. Extract
        raw_data = extractor.extract(full_text)
        
        # 3. Post-process
        product_line = determine_product_line(
            raw_data.origin_port_name_raw, 
            raw_data.destination_port_name_raw
        )
        
        processed_data = {
            "incoterm": raw_data.incoterm or default_incoterm(),
            "origin_port_code": port_mapper.get_code(raw_data.origin_port_name_raw) if raw_data.origin_port_name_raw else None,
            "destination_port_code": port_mapper.get_code(raw_data.destination_port_name_raw) if raw_data.destination_port_name_raw else None,
            "cargo_weight_kg": normalize_weight(raw_data.cargo_weight_kg),
            "cargo_cbm": normalize_volume(raw_data.cargo_cbm),
            "product_line": product_line,
            "is_dangerous": raw_data.is_dangerous,
            # Return raw for UI highlighting
            "raw": raw_data.model_dump()
        }
        
        return processed_data

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/evaluate")
async def evaluate_file(file: UploadFile = File(...)):
    try:
        # Save temp file
        temp_path = Path("temp_eval.json")
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        with open(temp_path, "r") as f:
            predictions = json.load(f)
            
        # Load Ground Truth (assuming it exists in root)
        gt_path = settings.ROOT_DIR / "ground_truth.json"
        if not gt_path.exists():
             raise HTTPException(status_code=404, detail="Ground truth file not found on server.")
             
        with open(gt_path, "r") as f:
            ground_truth = json.load(f)
            
        metrics = calculate_metrics(predictions, ground_truth)
        
        # Cleanup
        os.remove(temp_path)
        
        # Flatten metrics for UI
        ui_metrics = {k: v['accuracy'] for k, v in metrics.items() if k != 'overall_accuracy'}
        ui_metrics['overall'] = metrics['overall_accuracy']
        
        return ui_metrics

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
