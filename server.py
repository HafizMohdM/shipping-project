from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import json
import shutil
import os
from pathlib import Path
import sys

# Add current directory to path (in case of module resolution issues)
sys.path.append(os.getcwd())

from extractor import LLMExtractor
from llm_client import LLMClient
from port_mapper import PortMapper
from validator import Validator
from utils import settings
from evaluate import calculate_metrics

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
try:
    port_mapper = PortMapper()
    llm_client = LLMClient()
    extractor = LLMExtractor(client=llm_client, port_mapper=port_mapper)
except Exception as e:
    print(f"CRITICAL: Failed to initialize components: {e}")
    # In production, might want to exit or raise
    port_mapper = None
    extractor = None

class EmailInput(BaseModel):
    subject: str
    body: str
    sender_email: str
    to_emails: str
    cc_emails: Optional[str] = ""

@app.post("/extract")
async def extract_email(email: EmailInput):
    if not extractor:
        raise HTTPException(status_code=500, detail="Server initialization failed")

    try:
        # 1. Combine Text
        full_text = f"Subject: {email.subject}\nBody: {email.body}"
        
        # 2. Extract
        raw_data = extractor.extract(full_text)
        
        # 3. Post-process
        origin_code, origin_name = port_mapper.find_port(raw_data.origin_port_name)
        dest_code, dest_name = port_mapper.find_port(raw_data.destination_port_name)

        product_line = Validator.determine_product_line(origin_code, dest_code)
        
        processed_data = {
            "incoterm": Validator.default_incoterm(raw_data.incoterm),
            "origin_port_code": origin_code,
            "destination_port_code": dest_code,
            "cargo_weight_kg": Validator.normalize_weight(raw_data.cargo_weight_kg),
            "cargo_cbm": Validator.normalize_volume(raw_data.cargo_cbm),
            "product_line": product_line,
            "is_dangerous": raw_data.is_dangerous,
            # Return raw for UI highlighting if needed, preserving model_dump structure
            "raw": raw_data.model_dump()
        }
        
        return processed_data

    except Exception as e:
        import traceback
        traceback.print_exc()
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
            
        # Load Ground Truth
        gt_path = settings.ROOT_DIR / "ground_truth.json"
        
        if not gt_path.exists():
             gt_path = Path("ground_truth.json") 
             
        if not gt_path.exists():
             raise HTTPException(status_code=404, detail="Ground truth file not found on server.")
             
        with open(gt_path, "r") as f:
            ground_truth = json.load(f)
            
        # Use calculate_metrics from evaluate.py
        metrics = calculate_metrics(predictions, ground_truth)
        
        # Cleanup
        os.remove(temp_path)
        
        # Transform metrics for UI if needed
        # evaluating.py calculate_metrics returns nested dict {field: {accuracy: ...}}
        
        ui_metrics = {}
        for k, v in metrics.items():
            if isinstance(v, dict) and 'accuracy' in v:
                ui_metrics[k] = v['accuracy']
            else:
                ui_metrics[k] = v
        
        return ui_metrics

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
