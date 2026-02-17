import re
import html
from shipment_extractor.utils.logger import setup_logger

logger = setup_logger(__name__)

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
        # Look for "Best regards", "Sincerely", etc. and cut off if found at end
        # This is simple; production systems might use ML or more complex regex
        sig_markers = ["Best regards", "Sincerely", "Kind regards", "Thanks & Regards", "--"]
        for marker in sig_markers:
            idx = text.rfind(marker)
            if idx != -1 and len(text) - idx < 200: # Only if near end
                 text = text[:idx]
                 break
                 
        # 3. Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # 4. Remove irrelevant characters
        # Keep alphanumerics, punctuation, basic symbols
        # text = re.sub(r'[^\w\s.,;:!?@#$%^&*()_+-=[]{}|\\/]', '', text) 
        # Actually, let's keep it simple to avoid over-cleaning useful chars
        
        return text

    @staticmethod
    def prepare_prompt_content(email_data: dict) -> str:
        """
        Combines subject and body into a single clean string for LLM.
        """
        subject = Cleaner.clean_text(email_data.get("subject", ""))
        body = Cleaner.clean_text(email_data.get("body", ""))
        return f"Subject: {subject}\nBody: {body}"
