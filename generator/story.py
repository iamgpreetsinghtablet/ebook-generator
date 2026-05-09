from openai import OpenAI
import json
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List
from generator.database import add_story

load_dotenv()

class PageSchema(BaseModel):
    page_number: int
    text: str
    image_prompt: str

class StorySchema(BaseModel):
    title: str
    cover_prompt: str
    pages: List[PageSchema]

class StoryGenerator:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY")
        if not self.api_key:
            raise ValueError("NVIDIA_API_KEY not found in environment or passed as argument.")
        
        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key
        )

    def generate_theme(self, history=None):
        """
        Generates a new, creative children's story theme based on history.
        """
        history_context = ""
        if history:
            history_context = f"Previous story themes: {', '.join(history)}. "

        prompt = f"""
        {history_context}
        Based on the previous themes, brainstorm a unique, imaginative, and engaging new children's story theme.
        The theme should be a single short sentence.
        Avoid repeating any of the previous themes or concepts.
        Think outside the box (e.g., space adventures, deep-sea mysteries, magical objects, tiny creatures).
        
        Return ONLY the theme sentence.
        """
        response = self.client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=100
        )
        return response.choices[0].message.content.strip()

    def generate_story(self, theme, history=None):
        history_context = ""
        if history:
            history_context = f"Previous story themes or plots to avoid: {', '.join(history)}. "

        prompt = f"""
        {history_context}
        Write a unique and original children's story about: {theme}.
        Ensure this story is different from previous ones.
        The story should be around 5-8 pages long.
        
        For each page:
        1. Provide engaging story text.
        2. Provide a highly descriptive illustration prompt. 
        Important: Describe the characters' appearance (color, clothing, features) consistently across all pages so the AI draws them the same way. 
        Describe the background, colors, and specific actions in the scene to ensure it matches the text perfectly.

        Also provide a title for the book and a prompt for the cover illustration.

        Return the output strictly in JSON format that matches this schema:
        {{
            "title": "Book Title",
            "cover_prompt": "Prompt for cover art",
            "pages": [
                {{
                    "page_number": 1,
                    "text": "Story text for page 1",
                    "image_prompt": "Extremely detailed illustration prompt for page 1"
                }}
            ]
        }}
        """
        response = self.client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4096,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        story_json = json.loads(content)
        
        # Validate with Pydantic
        story_data = StorySchema(**story_json)
        
        # Add to database
        slug = theme.lower().replace(" ", "_")[:20]
        add_story(theme, slug, story_data.title)
        
        return story_data.model_dump()
