import requests
import os
import io
import urllib.parse
import aiohttp
import asyncio
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

class ImageGenerator:
    def __init__(self, api_key=None):
        self.base_url = "https://pollinations.ai/p/"
        self.style_map = {
            "Whimsical": "vibrant children's book illustration, whimsical digital art, soft cinematic lighting",
            "Watercolor": "beautiful watercolor painting, soft bleeding colors, hand-drawn aesthetic, high-quality paper texture",
            "3D Render": "stunning 3D Pixar-style render, octane render, volumetric lighting, cute character design",
            "Oil Painting": "rich oil painting, visible brushstrokes, classical art style, deep colors, dramatic lighting",
            "Pencil Sketch": "detailed pencil and charcoal sketch, hand-drawn, shaded, artistic cross-hatching",
            "Cinematic": "cinematic digital art, epic lighting, highly realistic detail, 8k resolution, photorealistic touches",
            "Comic Book": "vibrant comic book style, bold lines, cel-shaded, dynamic composition"
        }

    def get_style_for_theme(self, theme_text):
        theme_text = theme_text.lower()
        if any(x in theme_text for x in ["tech", "future", "robot", "time", "cyber", "digital", "clock"]):
            return "3D Render"
        if any(x in theme_text for x in ["space", "magic", "dream", "star", "galaxy", "ethereal", "fantasy"]):
            return "Cinematic"
        if any(x in theme_text for x in ["forest", "animal", "ant", "nature", "garden", "flower", "bug"]):
            return "Whimsical"
        if any(x in theme_text for x in ["old", "history", "classic", "fable", "ancient", "renaissance"]):
            return "Oil Painting"
        if any(x in theme_text for x in ["water", "ocean", "beach", "calm", "river", "sea"]):
            return "Watercolor"
        if any(x in theme_text for x in ["hero", "action", "fight", "super", "comic"]):
            return "Comic Book"
        return "Whimsical"

    def _prepare_url(self, prompt, style):
        selected_style = self.style_map.get(style, self.style_map["Whimsical"])
        quality_modifiers = "8k resolution, highly detailed, sharp focus, professional color grading, clear subjects"
        final_prompt = f"{prompt}. {selected_style}, {quality_modifiers}"
        encoded_prompt = urllib.parse.quote(final_prompt)
        return f"https://image.pollinations.ai/prompt/{encoded_prompt}?nologo=true&enhance=true"

    def generate_image(self, prompt, output_path, style='Whimsical', aspect_ratio='1:1'):
        print(f"Generating image for: {prompt[:50]} (Style: {style})...")
        url = self._prepare_url(prompt, style)
        try:
            response = requests.get(url)
            response.raise_for_status()
            image = Image.open(io.BytesIO(response.content))
            image.save(output_path)
            return output_path
        except Exception as e:
            print(f"Error generating image: {e}")
            return None

    async def generate_image_async(self, prompt, output_path, style='Whimsical'):
        url = self._prepare_url(prompt, style)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()
                        image = Image.open(io.BytesIO(content))
                        image.save(output_path)
                        return output_path
                    else:
                        print(f"Async error: Status {response.status} for {prompt[:30]}")
                        return None
        except Exception as e:
            print(f"Async exception: {e}")
            return None
