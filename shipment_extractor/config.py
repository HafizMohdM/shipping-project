import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Keys
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    # Model Settings (match assessment reqs)
    MODEL_NAME = "llama-3.3-70b-versatile"
    TEMPERATURE = 0.0

    # Paths
    BASE_DIR = Path(__file__).resolve().parent
    DATA_DIR = BASE_DIR.parent
    
    INPUT_FILE = DATA_DIR / "emails_input.json"
    OUTPUT_FILE = DATA_DIR / "output.json"
    PORT_REFERENCE_FILE = DATA_DIR / "port_codes_reference.json"
    GROUND_TRUTH_FILE = DATA_DIR / "ground_truth.json"

config = Config()
