
import httpx
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class GeminiAPIError(Exception):
    """Custom exception for Gemini API errors"""
    pass


async def generate_summary(description: str) -> str:
    """
    Generate a concise summary using Gemini API
    
    Args:
        description: The full task description to summarize
        
    Returns:
        A concise summary (max 100 characters)
        
    Raises:
        GeminiAPIError: If the API call fails
    """
    prompt = f"Summarize this task in one short sentence (max 15 words): {description}"
    
    payload = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }]
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    url = f"{settings.GEMINI_API_URL}?key={settings.GEMINI_API_KEY}"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Gemini API error: {response.status_code} - {response.text}")
                raise GeminiAPIError(f"Gemini API returned status {response.status_code}")
            
            data = response.json()
            
            # Extract the generated text from Gemini's response structure
            if "candidates" in data and len(data["candidates"]) > 0:
                candidate = data["candidates"][0]
                if "content" in candidate and "parts" in candidate["content"]:
                    parts = candidate["content"]["parts"]
                    if len(parts) > 0 and "text" in parts[0]:
                        summary = parts[0]["text"].strip()
                        # Ensure summary is concise (max 200 chars)
                        return summary[:200] if len(summary) > 200 else summary
            
            # Fallback if response structure is unexpected
            raise GeminiAPIError("Invalid response structure from Gemini API")
            
    except httpx.TimeoutException:
        logger.error("Gemini API timeout")
        raise GeminiAPIError("Request to Gemini API timed out")
    except httpx.RequestError as e:
        logger.error(f"Gemini API request error: {str(e)}")
        raise GeminiAPIError(f"Failed to connect to Gemini API: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error calling Gemini API: {str(e)}")
        raise GeminiAPIError(f"Unexpected error: {str(e)}")


def generate_summary_sync(description: str) -> str:
    """
    Synchronous version for testing purposes
    In production, prefer the async version
    """
    import asyncio
    return asyncio.run(generate_summary(description))