import logging
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load .env from project root
# Assuming this file is in shipment_extractor/config/settings.py
# Root is two levels up: ../../
ROOT_DIR = Path(__file__).parent.parent.parent
# Check for .env in root or shipment_extractor
env_path = ROOT_DIR / ".env"
if not env_path.exists():
    env_path = ROOT_DIR / "shipment_extractor" / ".env"

load_dotenv(dotenv_path=env_path)

class Settings(BaseSettings):
    # App Config
    APP_NAME: str = "ShipmentExtractor"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # Paths
    ROOT_DIR: Path = ROOT_DIR
    DATA_DIR: Path = ROOT_DIR
    INPUT_FILE: Path = DATA_DIR / "emails_input.json"
    OUTPUT_FILE: Path = DATA_DIR / "output.json"
    PORT_REFERENCE_FILE: Path = DATA_DIR / "port_codes_reference.json"
    
     # LLM Config
    GROQ_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    MODEL_NAME: str = "llama-3.1-8b-instant"
    TEMPERATURE: float = 0.0
    MAX_RETRIES: int = 2
    RETRY_DELAY: int = 2 # Initial delay, will handle exponential in code

    model_config = SettingsConfigDict(case_sensitive=True, extra="ignore")

settings = Settings()
