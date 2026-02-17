
import json
from tqdm import tqdm
from utils import settings, setup_logger, Cleaner
from llm_client import LLMClient
from port_mapper import PortMapper
from extractor import LLMExtractor
# Import standalone functions
from validator import determine_product_line, validate
from schemas import ProcessedShipmentData, RawShipmentData

logger = setup_logger(__name__)

def main():
    logger.info("Starting Shipment Extractor Pipeline")
    
    # 1. Initialize Components
    try:
        port_mapper = PortMapper()
        client = LLMClient()
        extractor = LLMExtractor(client=client, port_mapper=port_mapper)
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
            
            # 1. Extraction
            raw_data = extractor.extract(prompt_text)
            
            # 2. Map Ports (and basic type conversion)
            mapped = port_mapper.map_ports(raw_data)
            mapped.id = email_id # Set ID
            
            # 3. Determine Product Line 
            # (MUST happen after mapping, using codes)
            product_line = determine_product_line(
                mapped.origin_port_code,
                mapped.destination_port_code
            )
            mapped.product_line = product_line
            
            # 4. Validation 
            # (Rounding, Defaulting, Final checks)
            validated = validate(mapped)
            
            results.append(validated.model_dump())
            
        except Exception as e:
            logger.error(f"Error processing {email_id}: {e}")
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
