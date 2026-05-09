import os
import json
import shutil
from generator.github import GitHubPublisher
from dotenv import load_dotenv

load_dotenv()

REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"
OUTPUT_DIR = "output"
LOCAL_REPO = "stories_repo"

def sync_all():
    publisher = GitHubPublisher(REPO_URL, local_dir=LOCAL_REPO)
    auth_url = publisher._get_auth_url()
    
    # 1. Ensure repo is ready
    if not os.path.exists(LOCAL_REPO):
        print("Cloning repository...")
        import subprocess
        subprocess.run(["git", "clone", auth_url, LOCAL_REPO])
    else:
        print("Updating repository...")
        publisher._run_git(["remote", "set-url", "origin", auth_url])
        publisher._run_git(["pull", "origin", "main"])

    # 2. Iterate through all stories in output
    stories = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
    print(f"Found {len(stories)} stories to sync.")
    
    for slug in stories:
        src = os.path.join(OUTPUT_DIR, slug)
        dest = os.path.join(LOCAL_REPO, slug)
        
        print(f"Syncing: {slug}...")
        if os.path.exists(dest):
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
        
        # We need a title for index.html. Try to get it from data.json or story.md
        title = slug.replace("_", " ").capitalize()
        data_json = os.path.join(src, "data.json")
        if os.path.exists(data_json):
            try:
                with open(data_json, "r") as f:
                    title = json.load(f).get("title", title)
            except: pass
        
        # Internal update of index.html logic usually happens per-story in publish_story
        # But we can just run the index update once at the end
        
    # 3. Final Index Update
    print("Updating index.html...")
    # Just mock a story publish to trigger the index update if we don't want to rewrite logic
    # Better: just call the internal _update_index_html directly
    publisher._update_index_html("dummy", "dummy") # It scans the directory anyway

    # 4. Commit and Push
    print("Committing and pushing all changes...")
    publisher._run_git(["add", "."])
    publisher._run_git(["commit", "-m", "Sync all stories and images from local output"])
    publisher._run_git(["push", "origin", "main"])
    print("Done!")

if __name__ == "__main__":
    sync_all()
