import os
import re
import json
import asyncio
from openai import OpenAI
from generator.images import ImageGenerator
from generator.github import GitHubPublisher
from generator.instagram import InstagramStoryGenerator
from generator.poster import PosterGenerator
from generator.social import SocialMediaGenerator
from dotenv import load_dotenv

load_dotenv()

REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"
OUTPUT_DIR = "output"

class Recoverer:
    def __init__(self):
        self.api_key = os.getenv("NVIDIA_API_KEY")
        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key
        )
        self.image_gen = ImageGenerator()
        self.story_gen = InstagramStoryGenerator()
        self.poster_gen = PosterGenerator()
        self.social_gen = SocialMediaGenerator()

    def parse_story_md(self, story_path):
        md_path = os.path.join(story_path, "story.md")
        if not os.path.exists(md_path):
            return None
        
        with open(md_path, "r") as f:
            content = f.read()
            
        title_match = re.search(r"^# (.*)", content)
        title = title_match.group(1) if title_match else "Unknown Story"
        
        pages = []
        page_sections = re.split(r"## Page \d+", content)
        for i, section in enumerate(page_sections[1:]):
            text = re.sub(r"!\[Page \d+\]\(images/page_\d+\.jpg\)", "", section).strip()
            pages.append({"page_number": i + 1, "text": text})
            
        return {"title": title, "pages": pages}

    def generate_prompts(self, story_data):
        print(f"Generating prompts for: {story_data['title']}")
        prompt = f"""
        Given the following story titled "{story_data['title']}", generate highly descriptive illustration prompts for the cover and each page.
        Important: Describe the characters consistently.
        
        Story Pages:
        """
        for page in story_data['pages']:
            prompt += f"Page {page['page_number']}: {page['text']}\n"
            
        prompt += """
        Return ONLY a JSON object with this schema:
        {
            "cover_prompt": "...",
            "page_prompts": [
                {"page_number": 1, "prompt": "..."},
                ...
            ]
        }
        """
        
        response = self.client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4096,
            response_format={"type": "json_object"}
        )
        
        return json.loads(response.choices[0].message.content)

    async def recover_story(self, slug, missing_info):
        story_path = os.path.join(OUTPUT_DIR, slug)
        images_dir = os.path.join(story_path, "images")
        story_dir = os.path.join(story_path, "instagram_stories")
        os.makedirs(story_dir, exist_ok=True)
        
        story_data = self.parse_story_md(story_path)
        if not story_data:
            print(f"Could not parse {slug}")
            return
            
        theme = story_data['title']
        style = self.image_gen.get_style_for_theme(theme)
        print(f"Theme: {theme} | Style: {style}")

        # 1. Recover missing base images
        prompts = self.generate_prompts(story_data)
        semaphore = asyncio.Semaphore(1)
        async def sem_task(prompt, path, idx):
            async with semaphore:
                await asyncio.sleep(idx * 2)
                return await self.image_gen.generate_image_async(prompt, path, style=style)

        tasks = []
        if missing_info["cover_missing"]:
            path = os.path.join(images_dir, "cover.jpg")
            tasks.append(sem_task(prompts["cover_prompt"], path, 0))
            
        for i, page_num in enumerate(missing_info["missing_pages"]):
            page_prompt = next((p["prompt"] for p in prompts["page_prompts"] if p["page_number"] == page_num), None)
            if page_prompt:
                path = os.path.join(images_dir, f"page_{page_num}.jpg")
                tasks.append(sem_task(page_prompt, path, i + 1))
        
        if tasks:
            print(f"Generating {len(tasks)} missing images for {slug}...")
            await asyncio.gather(*tasks)

        # 2. Generate Instagram Stories (all pages) - Force Re-gen for alignment/font
        print(f"Generating Instagram Stories for {slug} (Font/Alignment Fix)...")
        self.story_gen.create_story_page(
            os.path.join(images_dir, "cover.jpg"),
            f"New Story: {story_data['title']}",
            os.path.join(story_dir, "0_cover.jpg"),
            theme=theme
        )
        for page in story_data["pages"]:
            p_num = page["page_number"]
            self.story_gen.create_story_page(
                os.path.join(images_dir, f"page_{p_num}.jpg"),
                page["text"],
                os.path.join(story_dir, f"page_{p_num}.jpg"),
                theme=theme
            )

        # 3. Generate Instagram Poster (Book Cover)
        print(f"Generating Instagram Poster for {slug}...")
        self.poster_gen.create_instagram_poster(
            os.path.join(images_dir, "cover.jpg"),
            os.path.join(story_path, "instagram_poster.jpg"),
            story_data["title"],
            theme=theme
        )

        # 4. Generate Caption & Hashtags
        print(f"Generating Instagram Caption for {slug}...")
        caption = self.social_gen.generate_caption(story_data["title"], theme)
        with open(os.path.join(story_path, "instagram_caption.txt"), "w") as f:
            f.write(caption)
            
        # Re-save data.json
        story_data["cover_prompt"] = prompts["cover_prompt"]
        story_data["style"] = style
        for page in story_data["pages"]:
            p_prompt = next((p["prompt"] for p in prompts["page_prompts"] if p["page_number"] == page["page_number"]), "")
            page["image_prompt"] = p_prompt
            
        with open(os.path.join(story_path, "data.json"), "w") as f:
            json.dump(story_data, f)

async def main():
    from check_missing_images import check_stories
    report = check_stories()
    
    # We'll always process the recent ones the user mentioned to ensure the fix is applied
    target_slugs = ["in_a_world_where_dre", "in_a_world_where_tim", "exploring_the_weight"]
    for slug in target_slugs:
        if slug not in report:
            report[slug] = {"cover_missing": False, "missing_pages": []}
            
    recoverer = Recoverer()
    for slug, data in report.items():
        await recoverer.recover_story(slug, data)
        
    # Publish updated stories
    publisher = GitHubPublisher(REPO_URL)
    for slug in report.keys():
        story_path = os.path.join(OUTPUT_DIR, slug)
        if not os.path.exists(os.path.join(story_path, "data.json")):
            continue
        with open(os.path.join(story_path, "data.json"), "r") as f:
            story_data = json.load(f)
        print(f"Re-publishing: {story_data['title']}...")
        publisher.publish_story(slug, story_data["title"], story_path)

if __name__ == "__main__":
    asyncio.run(main())
