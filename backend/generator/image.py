import os
from openai import OpenAI

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def generate_character_image(prompt: str) -> str | None:
    """Gera imagem via DALL-E 3. Retorna base64 PNG ou None se falhar."""
    client = get_client()
    try:
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1792",
            quality="standard",
            n=1,
            response_format="b64_json",
        )
        return response.data[0].b64_json
    except Exception as e:
        print(f"DALL-E 3 falhou: {e}")
        return None
