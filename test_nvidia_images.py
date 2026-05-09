from openai import OpenAI
import os
import base64
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY")
)

try:
    print("Testing image generation with FLUX.1-dev...")
    response = client.images.generate(
        model="black-forest-labs/flux.1-dev",
        prompt="A cute puppy in a garden, children's book illustration style",
        response_format="b64_json"
    )
    print("Success! Image generated.")
    image_data = base64.b64decode(response.data[0].b64_json)
    with open("test_image.png", "wb") as f:
        f.write(image_data)
    print("Image saved as test_image.png")
except Exception as e:
    print(f"Error: {e}")
