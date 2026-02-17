import sys
import os
from pathlib import Path
import re

# Add shipment_extractor dir to path so we can import app
sys.path.append(os.path.join(os.getcwd(), 'shipment_extractor'))

from app.ports import PortManager
from app.extractor import Extractor

def test_ports():
    print("--- Testing PortManager ---")
    pm = PortManager(Path("port_codes_reference.json"))
    print(f"Loaded {len(pm.name_to_code)} port names.")
    
    # Check strict entries
    print(f"Has 'chennai' in keys? {'chennai' in pm.name_to_code}")
    if 'chennai' in pm.name_to_code:
        print(f"'chennai' maps to: {pm.name_to_code['chennai']}")
        
    print(f"Has 'busan' in keys? {'busan' in pm.name_to_code}")
    if 'busan' in pm.name_to_code:
        print(f"'busan' maps to: {pm.name_to_code['busan']}")
        
    # Check what maps to KRPUS
    krpus_keys = [k for k, v in pm.name_to_code.items() if v == 'KRPUS']
    print(f"Keys mapping to KRPUS: {krpus_keys}")
    
    # Trace find_port
    print("\n--- Tracing find_port('Chennai') ---")
    raw_name = "Chennai"
    cleaned = pm._clean_port_name(raw_name)
    print(f"Cleaned: '{cleaned}'")
    
    # 2. Substring debug
    matches = []
    for name_key in pm.name_to_code:
        if name_key in cleaned or (len(cleaned) > 4 and cleaned in name_key):
             matches.append(name_key)
    print(f"Substring matches in map: {matches}")
    
    code, name = pm.find_port("Chennai")
    print(f"Result: {code}, {name}")

    # Test Fuzzy
    code, name = pm.find_port("Chnnai")
    print(f"find_port('Chnnai') [Fuzzy]: {code}, {name}")

def test_heuristic():
    print("\n--- Testing Extractor Heuristic ---")
    pm = PortManager(Path("port_codes_reference.json"))
    extractor = Extractor(port_manager=pm)
    
    email_data = {
        "id": "TEST_001",
        "subject": "Inquiry 500 KGS to New York",
        "body": "Please ship 500 kgs from Chennai. Cargo is 20 cbm. 5 MT total."
    }
    
    # Force use logic (we can't easily force private method without class, but we can copy paste logic or just run extract() with mock=True)
    # Extractor.extract checks config.GROQ_API_KEY. If I unset it, it uses mock.
    
    # Let's just call _heuristic_extract directly
    result = extractor._heuristic_extract(email_data)
    print("Result:", result.model_dump_json(indent=2))

if __name__ == "__main__":
    test_ports()
    test_heuristic()
