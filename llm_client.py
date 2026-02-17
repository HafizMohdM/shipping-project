import time
import json
from groq import Groq
from openai import OpenAI
from utils import settings, setup_logger
from schemas import RawShipmentData

logger = setup_logger(__name__)

class LLMClient:
    def __init__(self):
        self.client = self._init_client()
        self.model = settings.MODEL_NAME
        self.quota_exceeded = False # Circuit breaker

    def _init_client(self):
        """Initializes API client based on available keys."""
        if settings.OPENAI_API_KEY.startswith("sk-"):
            logger.info("Using OpenAI Client")
            return OpenAI(api_key=settings.OPENAI_API_KEY)
        elif settings.GROQ_API_KEY:
            logger.info("Using Groq Client")
            return Groq(api_key=settings.GROQ_API_KEY)
        else:
            logger.warning("No valid API Key found. Extraction will fail or use mock.")
            return None

    def chat_completion(self, system_prompt: str, user_prompt: str) -> dict:
        """
        Executes chat completion with retry and backoff logic.
        Returns parsed JSON dict or empty dict on failure.
        """
        if not self.client:
            logger.warning("Client not initialized. Returning empty.")
            return {}
            
        if self.quota_exceeded:
            logger.warning("Quota previously exceeded. Skipping LLM call.")
            return {}

        retry_count = 0
        backoff = settings.RETRY_DELAY # Start at 2s

        while retry_count <= settings.MAX_RETRIES:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=settings.TEMPERATURE,
                    max_tokens=600, # Limit generation
                    response_format={"type": "json_object"}
                )
                
                content = response.choices[0].message.content
                if not content:
                     raise ValueError("Empty response from LLM")
                
                data = json.loads(content)
                if isinstance(data, list):
                    data = data[0] if data else {}
                    
                return data

            except Exception as e:
                error_msg = str(e).lower()
                logger.error(f"LLM Failed (Attempt {retry_count+1}/{settings.MAX_RETRIES + 1}): {e}")
                
                if "rate limit" in error_msg or "429" in error_msg:
                    if retry_count == settings.MAX_RETRIES:
                        logger.error("Max retries reached. Setting Circuit Breaker.")
                        self.quota_exceeded = True
                        break
                    
                    sleep_time = backoff * (2 ** retry_count) # 2s, 4s, 8s...
                    logger.warning(f"Rate Limit Hit. Sleeping {sleep_time}s...")
                    time.sleep(sleep_time)
                    retry_count += 1
                else:
                    logger.error("Non-retriable error.")
                    break
        
        return {}
