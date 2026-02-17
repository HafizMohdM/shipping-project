import logging
import sys
import re
import html
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load .env
ROOT_DIR = Path(__file__).parent
load_dotenv(dotenv_path=ROOT_DIR / ".env")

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
    RETRY_DELAY: int = 2

    model_config = SettingsConfigDict(case_sensitive=True, extra="ignore")

settings = Settings()

def setup_logger(name: str) -> logging.Logger:
    """
    Configures and returns a logger with the specified name.
    """
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger
        
    logger.setLevel(settings.LOG_LEVEL)
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.LOG_LEVEL)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    
    log_file = settings.ROOT_DIR / "app.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(settings.LOG_LEVEL)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

class Cleaner:
    """
    Handles text cleaning and normalization for email content.
    """
    
    @staticmethod
    def clean_text(text: str) -> str:
        if not text:
            return ""
            
        # 1. Decode HTML entities
        text = html.unescape(text)
        
        # 2. Remove common email signatures (heuristic)
        sig_markers = ["Best regards", "Sincerely", "Kind regards", "Thanks & Regards", "--"]
        for marker in sig_markers:
            idx = text.rfind(marker)
            if idx != -1 and len(text) - idx < 200: # Only if near end
                 text = text[:idx]
                 break
                 
        # 3. Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    @staticmethod
    def prepare_prompt_content(email_data: dict) -> str:
        """
        Combines subject and body into a single clean string for LLM.
        """
        subject = Cleaner.clean_text(email_data.get("subject", ""))
        body = Cleaner.clean_text(email_data.get("body", ""))
        return f"Subject: {subject}\nBody: {body}"
