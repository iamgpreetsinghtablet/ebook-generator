import argparse
import os
import shutil
import asyncio
from dotenv import load_dotenv
from generator.story import StoryGenerator
from generator.images import ImageGenerator
from generator.poster import PosterGenerator
from generator.document import DocumentGenerator
from generator.github import GitHubPublisher
from generator.instagram import InstagramStoryGenerator
from generator.database import get_history

load_dotenv()

REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"

async def generate_all_images(image_gen, story_data, images_dir):
    semaphore = asyncio.Semaphore(1)
    tasks = []

    async def sem_task(prompt, path, idx):
        async with semaphore:
            await asyncio.sleep(idx * 0.5)
            return await image_gen.generate_image_async(prompt, path)

    cover_path = os.path.join(images_dir, "cover.jpg")
    tasks.append(sem_task(story_data['cover_prompt'], cover_path, 0))
    for i, page in enumerate(story_data['pages']):
        page_path = os.path.join(images_dir, f"page_{page['page_number']}.jpg")
        tasks.append(sem_task(page['image_prompt'], page_path, i + 1))
    await asyncio.gather(*tasks)

def main():
    parser = argparse.ArgumentParser(description="Automated Children's Ebook Generator")
    parser.add_argument("theme", type=str, nargs="?", help="The theme of the children's story")
    parser.add_argument("--auto", action="store_true", help="Automatically generate a unique theme")
    parser.add_argument("--push", action="store_true", help="Push the story to GitHub")
    args = parser.parse_args()

    story_gen = StoryGenerator()
    history = get_history()

    if args.auto:
        print("🤖 Autonomous Mode: Brainstorming a unique theme...")
        theme = story_gen.generate_theme(history=history)
        print(f"🌟 Selected Theme: {theme}")
    else:
        theme = args.theme

    if not theme:
        print("Error: Please provide a theme or use --auto")
        return

    story_slug = theme.lower().replace(" ", "_")[:20]
    output_dir = os.path.join("output", story_slug)
    images_dir = os.path.join(output_dir, "images")

    os.makedirs(images_dir, exist_ok=True)

    print(f"--- Starting Pipeline for Theme: {theme} ---")

    # 1. Story Generation
    print("Step 1: Generating Story...")
    story_data = story_gen.generate_story(theme)
    print(f"Story Generated: {story_data['title']}")

    # 2. Image Generation (Async)
    print("Step 2: Generating Images in parallel...")
    image_gen = ImageGenerator()
    asyncio.run(generate_all_images(image_gen, story_data, images_dir))
    cover_path = os.path.join(images_dir, "cover.jpg")

    # 3. Instagram Poster
    print("Step 3: Creating Instagram Poster...")
    poster_gen = PosterGenerator()
    poster_path = os.path.join(output_dir, "instagram_poster.jpg")
    poster_gen.create_instagram_poster(cover_path, poster_path, story_data['title'])

    # 4. Document Assembly
    print("Step 4: Assembling Documents...")
    doc_gen = DocumentGenerator()
    doc_gen.save_documents(story_data, output_dir)

    # 5. Instagram Stories
    print("Step 5: Creating Instagram Story slides...")
    ig_story_gen = InstagramStoryGenerator()
    stories_dir = os.path.join(output_dir, "instagram_stories")
    os.makedirs(stories_dir, exist_ok=True)
    
    # Cover Story
    ig_story_gen.create_story_page(cover_path, f"New Story: {story_data['title']}", os.path.join(stories_dir, "0_cover.jpg"))
    
    # Page Stories
    for page in story_data['pages']:
        page_img = os.path.join(images_dir, f"page_{page['page_number']}.jpg")
        ig_story_gen.create_story_page(page_img, page['text'], os.path.join(stories_dir, f"page_{page['page_number']}.jpg"))

    # 6. Optional GitHub Push
    if args.push:
        print("\nStep 6: Publishing to GitHub...")
        publisher = GitHubPublisher(REPO_URL)
        success, message = publisher.publish_story(story_slug, story_data['title'], output_dir)
        if success:
            print(f"Successfully published! View it here: {message}")
        else:
            print(f"Failed to publish: {message}")

    print(f"\n--- Pipeline Complete! ---")
    print(f"Find your book and assets in: {output_dir}")

if __name__ == "__main__":
    main()
