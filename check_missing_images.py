import os
import re

OUTPUT_DIR = "output"

def check_stories():
    missing_report = {}
    
    for story_slug in sorted(os.listdir(OUTPUT_DIR)):
        story_path = os.path.join(OUTPUT_DIR, story_slug)
        if not os.path.isdir(story_path):
            continue
            
        images_dir = os.path.join(story_path, "images")
        if not os.path.exists(images_dir):
            os.makedirs(images_dir, exist_ok=True)
            
        # Check cover
        cover_exists = os.path.exists(os.path.join(images_dir, "cover.jpg"))
        
        # Check pages based on story.md if possible
        md_path = os.path.join(story_path, "story.md")
        expected_pages = 0
        if os.path.exists(md_path):
            with open(md_path, "r") as f:
                content = f.read()
                page_matches = re.findall(r"## Page (\d+)", content)
                if page_matches:
                    expected_pages = max(int(m) for m in page_matches)
        
        missing_pages = []
        for i in range(1, expected_pages + 1):
            if not os.path.exists(os.path.join(images_dir, f"page_{i}.jpg")):
                missing_pages.append(i)
                
        if not cover_exists or missing_pages:
            missing_report[story_slug] = {
                "cover_missing": not cover_exists,
                "missing_pages": missing_pages,
                "expected_pages": expected_pages
            }
            
    return missing_report

if __name__ == "__main__":
    report = check_stories()
    if not report:
        print("All stories have all images!")
    else:
        print("Missing Images Report:")
        for slug, data in report.items():
            print(f"- {slug}:")
            if data["cover_missing"]:
                print("  - Cover missing")
            if data["missing_pages"]:
                print(f"  - Missing pages: {data['missing_pages']} out of {data['expected_pages']}")
