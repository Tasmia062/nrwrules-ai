from openai import AzureOpenAI
from app.core.config import settings

class AzureError(Exception):
    """Custom Azure LLM exception"""
    pass

def get_azure_client() -> AzureOpenAI:
    try:
        return AzureOpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )
    except Exception as e:
        raise AzureError(f"Failed to initialize AzureOpenAI client: {str(e)}")

def generate_with_azure(prompt: str) -> str:
    try:
        client = get_azure_client()

        response = client.chat.completions.create(
            model=settings.AZURE_CHAT_DEPLOYMENT,  # DEPLOYMENT NAME
            messages=[
                {
                    "role": "system",
                    "content": "You are Mamabot, a safe pregnancy and postpartum support assistant."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.4,
            max_tokens=120,
        )

        content = response.choices[0].message.content

        if not content:
            raise AzureError("Empty response from Azure OpenAI")

        return content.strip()

    except Exception as e:
        raise AzureError(str(e))

def embed_text(text: str) -> list[float]:
    try:
        client = get_azure_client()
        response = client.embeddings.create(
            model=settings.AZURE_EMBEDDING_DEPLOYMENT,  # DEPLOYMENT NAME
            input=text
        )
        embedding = response.data[0].embedding
        return embedding
    except Exception as e:
        raise AzureError(f"Failed to generate embedding: {str(e)}")
    
def embed_text(text: str) -> list[list[float]]:
    try:
        client = get_azure_client()
        response = client.embeddings.create(
            model=settings.AZURE_EMBEDDING_DEPLOYMENT,  # DEPLOYMENT NAME
            input=text
        )
        return [item.embedding for item in response.data]
        
    except Exception as e:
        raise AzureError(f"Failed to generate embedding: {str(e)}")