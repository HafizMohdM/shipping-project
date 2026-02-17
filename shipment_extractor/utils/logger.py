import logging
import sys
from pathlib import Path
from shipment_extractor.config.settings import settings

def setup_logger(name: str) -> logging.Logger:
    """
    Configures and returns a logger with the specified name.
    """
    logger = logging.getLogger(name)
    
    # If logger already has handlers, assume it's configured
    if logger.handlers:
        return logger
        
    logger.setLevel(settings.LOG_LEVEL)
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.LOG_LEVEL)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    
    # File Handler (Optional, log to file in root)
    log_file = settings.ROOT_DIR / "app.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(settings.LOG_LEVEL)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger
