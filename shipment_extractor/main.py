import json
import logging
from tqdm import tqdm
from shipment_extractor.config.settings import settings
from shipment_extractor.utils.logger import setup_logger
from shipment_extractor.preprocessing.cleaner import Cleaner
from shipment_extractor.extraction.llm_extractor import LLMExtractor
from shipment_extractor.validation.schema import ProcessedShipmentData
from shipment_extractor.postprocessing.port_mapper import PortMapper
from shipment_extractor.postprocessing.unit_normalizer import normalize_weight, normalize_volume
from shipment_extractor.postprocessing.business_rules import determine_product_line, default_incoterm

logger = setup_logger(__name__)

def main():
    logger.info("Starting Shipment Extractor Pipeline")
    
    # 1. Initialize Components
    try:
        port_mapper = PortMapper()
        extractor = LLMExtractor(port_mapper=port_mapper)
    except Exception as e:
        logger.critical(f"Initialization failed: {e}")
        return

    # 2. Load Data
    try:
        with open(settings.INPUT_FILE, 'r', encoding='utf-8') as f:
            emails = json.load(f)
        logger.info(f"Loaded {len(emails)} emails from {settings.INPUT_FILE}")
    except Exception as e:
        logger.critical(f"Failed to load input data: {e}")
        return

    results = []
    
    # 3. Process Loop
    for email in tqdm(emails, desc="Processing Emails"):
        email_id = email.get("id")
        
        try:
            # Preprocessing
            prompt_text = Cleaner.prepare_prompt_content(email)
            
            # Extraction
            raw_data = extractor.extract(prompt_text)
            
            # Post-processing
            # 1. Ports
            origin_code, origin_name = port_mapper.find_port(raw_data.origin_port_name_raw)
            dest_code, dest_name = port_mapper.find_port(raw_data.destination_port_name_raw)
            
            # 2. Units
            weight = normalize_weight(raw_data.cargo_weight_kg)
            volume = normalize_volume(raw_data.cargo_cbm)
            
            # 3. Business Rules
            product_line = determine_product_line(origin_code, dest_code)
            incoterm = default_incoterm(raw_data.incoterm)
            
            # 4. Construct Result
            processed = ProcessedShipmentData(
                id=email_id,
                product_line=product_line,
                origin_port_code=origin_code,
                origin_port_name=origin_name,
                destination_port_code=dest_code,
                destination_port_name=dest_name,
                incoterm=incoterm,
                cargo_weight_kg=weight,
                cargo_cbm=volume,
                is_dangerous=raw_data.is_dangerous or False
            )
            
            results.append(processed.model_dump())
            
        except Exception as e:
            logger.error(f"Error processing {email_id}: {e}")
            # Add partial/failed result structure if needed, or just skip
            # Requirement says "Fail safely", so we might want to append a default object
            # or just log it. For now, valid JSON output is expected, so maybe minimal object.
            results.append({"id": email_id, "error": str(e)})

    # 4. Save Results
    try:
        with open(settings.OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        logger.info(f"Saved results to {settings.OUTPUT_FILE}")
    except Exception as e:
        logger.error(f"Failed to save results: {e}")

if __name__ == "__main__":
    main()
