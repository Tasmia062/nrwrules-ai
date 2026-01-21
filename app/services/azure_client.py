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


def generate_with_azure(prompt: str, user_content_list: list[dict]) -> str:
    try:
        if not user_content_list or not isinstance(user_content_list, list):
            raise AzureError("user_content_list is empty or invalid")

        # Ensure at least one TEXT item exists
        has_text = any(
            item.get("type") == "text" and item.get("text", "").strip()
            for item in user_content_list
        )

        if not has_text:
            user_content_list.insert(0, {
                "type": "text",
                "text": "User shared content without text."
            })

        client = get_azure_client()

        response = client.chat.completions.create(
            model=settings.AZURE_CHAT_DEPLOYMENT,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content_list}
            ],
            temperature=0.4,
            max_tokens=3000,
        )

        content = response.choices[0].message.content
        if not content:
            raise AzureError("Empty response from Azure OpenAI")

        return content.strip()

    except Exception as e:
        raise AzureError(str(e))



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
