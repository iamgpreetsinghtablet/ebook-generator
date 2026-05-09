import requests
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("NVIDIA_API_KEY")
invoke_url = "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux-1-dev"

headers = {
   "Authorization": f"Bearer {api_key}",
   "Accept": "application/json",
}

payload = {
  "prompt": "a small cat",
  "image_type": "png",
  "aspect_ratio": "1:1"
}

print(f"Connecting to {invoke_url}...")
response = requests.post(invoke_url, headers=headers, json=payload)

print(f"Status Code: {response.status_code}")
print(f"Response Headers: {response.headers}")
print(f"Response Text: {response.text[:500]}")
