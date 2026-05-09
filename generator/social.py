from openai import OpenAI
import os
import json
from dotenv import load_dotenv

load_dotenv()

class SocialMediaGenerator:
    def __init__(self):
        self.api_key = os.getenv("NVIDIA_API_KEY")
        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key
        )

    def generate_caption(self, title, theme):
        prompt = f"""
        Write an engaging Instagram caption for a new children's ebook titled '{title}' with the theme '{theme}'.
        Include emojis, a call to action to read the blog post, and a set of 10 relevant hashtags.
        Format the output as:
        Caption: [Your Caption]
        Hashtags: [Your Hashtags]
        """
        response = self.client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content
