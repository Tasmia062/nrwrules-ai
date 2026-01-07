from google import generativeai as genai 
from google.generativeai import configure, GenerativeModel 
from app.core.config import settings 

class GeminiError(Exception): 
    """Custom Gemini exception""" 
    pass 

# Configure Gemini once at startup
configure(api_key=settings.GEMINI_API_KEY)
model = GenerativeModel("gemini-2.5-flash-lite")

def generate_with_gemini(prompt: str) -> str:
    try:
        response = model.generate_content(
            [
                {
                    "role": "user",
                    "parts": [
                        "You are Mamabot, a safe pregnancy assistant.\n\n" + prompt
                    ]
                }
            ],
            generation_config={
                "temperature": 0.2,
                "max_output_tokens": 400
            }
        )
        if not response.text:
            raise GeminiError("Empty response from Gemini")
        return response.text
    except Exception as e:
        raise GeminiError(str(e))