import os
import json
from generator.social import SocialMediaGenerator
from generator.github import GitHubPublisher
from dotenv import load_dotenv

load_dotenv()

OUTPUT_DIR = "output"
REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"

def generate_all_captions():
    social_gen = SocialMediaGenerator()
    stories = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
    
    print(f"Checking {len(stories)} stories for captions...")
    
    generated_any = False
    for slug in stories:
        story_path = os.path.join(OUTPUT_DIR, slug)
        caption_file = os.path.join(story_path, "instagram_caption.txt")
        
        if not os.path.exists(caption_file):
            # Get title from data.json or slug
            title = slug.replace("_", " ").capitalize()
            data_json = os.path.join(story_path, "data.json")
            if os.path.exists(data_json):
                try:
                    with open(data_json, "r") as f:
                        title = json.load(f).get("title", title)
                except: pass
            
            print(f"Generating caption for: {title}...")
            caption = social_gen.generate_caption(title, slug.replace("_", " "))
            with open(caption_file, "w") as f:
                f.write(caption)
            generated_any = True
            
    if generated_any:
        print("Syncing new captions to git...")
        from sync_all_stories import sync_all
        sync_all()
    else:
        print("All stories already have captions.")

if __name__ == "__main__":
    generate_all_captions()
