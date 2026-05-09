import os
import json
import shutil
import re
from generator.images import ImageGenerator
from generator.instagram import InstagramStoryGenerator
from generator.poster import PosterGenerator
from generator.github import GitHubPublisher
from dotenv import load_dotenv

load_dotenv()

REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"
OUTPUT_DIR = "output"
LOCAL_REPO = "stories_repo"

class BulkGenerator:
    def __init__(self):
        self.image_gen = ImageGenerator()
        self.story_gen = InstagramStoryGenerator()
        self.poster_gen = PosterGenerator()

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

    def process_all(self):
        stories = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
        print(f"Regenerating 4:5 assets for {len(stories)} stories...")
        
        for slug in stories:
            story_path = os.path.join(OUTPUT_DIR, slug)
            images_dir = os.path.join(story_path, "images")
            story_dir = os.path.join(story_path, "instagram_stories")
            
            if not os.path.exists(images_dir):
                continue
                
            os.makedirs(story_dir, exist_ok=True)
            
            # Use data.json if exists for title, otherwise parse md
            data_json = os.path.join(story_path, "data.json")
            story_data = None
            if os.path.exists(data_json):
                with open(data_json, "r") as f:
                    story_data = json.load(f)
            
            if not story_data:
                story_data = self.parse_story_md(story_path)
                
            if not story_data:
                print(f"Skipping {slug}, no story data found.")
                continue

            title = story_data['title']
            print(f"Processing: {title}...")
            
            # 1. Instagram Stories (4:5)
            # Cover
            cover_img = os.path.join(images_dir, "cover.jpg")
            if os.path.exists(cover_img):
                self.story_gen.create_story_page(cover_img, f"New Story: {title}", os.path.join(story_dir, "0_cover.jpg"), theme=title)
            
            # Pages
            for page in story_data.get("pages", []):
                p_num = page["page_number"]
                p_img = os.path.join(images_dir, f"page_{p_num}.jpg")
                if os.path.exists(p_img):
                    self.story_gen.create_story_page(p_img, page["text"], os.path.join(story_dir, f"page_{p_num}.jpg"), theme=title)

            # 2. Instagram Poster (4:5)
            if os.path.exists(cover_img):
                self.poster_gen.create_instagram_poster(cover_img, os.path.join(story_path, "instagram_poster.jpg"), title, theme=title)

if __name__ == "__main__":
    BulkGenerator().process_all()
    # Now run existing sync
    from sync_all_stories import sync_all
    sync_all()
