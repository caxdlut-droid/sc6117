import base64

from openai import OpenAI


def generate_hero_image(prompt: str, model: str) -> str:
    with OpenAI(timeout=120.0, max_retries=0) as client:
        result = client.images.generate(model=model, prompt=prompt, size="1536x1024",
                                        quality="medium", output_format="jpeg")
    image = result.data[0].b64_json if result.data else None
    if not image or len(image) > 4_000_000 or not base64.b64decode(image, validate=True).startswith(b"\xff\xd8\xff"):
        raise ValueError("Image provider did not return a supported JPEG")
    return image
