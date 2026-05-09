import os
import shutil
import subprocess

class GitHubPublisher:
    def __init__(self, repo_url, local_dir="stories_repo"):
        self.repo_url = repo_url
        self.local_dir = local_dir
        self.token = os.getenv("GITHUB_TOKEN")

    def _get_auth_url(self):
        if self.token and "github.com" in self.repo_url:
            # Format: https://<token>@github.com/user/repo.git
            return self.repo_url.replace("https://", f"https://{self.token}@")
        return self.repo_url

    def _run_git(self, args, cwd=None):
        if cwd is None:
            cwd = self.local_dir
        result = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            # Mask token in error messages if present
            err = result.stderr
            if self.token:
                err = err.replace(self.token, "********")
            print(f"Git error: {err}")
        return result

    def publish_story(self, story_slug, story_title, story_output_dir):
        auth_url = self._get_auth_url()
        # 1. Clone or Pull
        if not os.path.exists(self.local_dir):
            print(f"Cloning repository...")
            result = subprocess.run(["git", "clone", auth_url, self.local_dir], capture_output=True, text=True)
            if result.returncode != 0:
                # If clone fails (maybe because it's empty?), try init
                os.makedirs(self.local_dir, exist_ok=True)
                self._run_git(["init"])
                self._run_git(["remote", "add", "origin", auth_url])
        else:
            # Update remote URL in case token changed
            self._run_git(["remote", "set-url", "origin", auth_url])
            print("Pulling latest changes...")
            # Configure pull strategy to avoid divergent branches error
            self._run_git(["config", "pull.rebase", "false"])
            pull_res = self._run_git(["pull", "origin", "main"])
            if pull_res.returncode != 0:
                print("Pull failed, attempting to reset to origin/main...")
                self._run_git(["fetch", "origin"])
                self._run_git(["reset", "--hard", "origin/main"])

        # 2. Copy story files
        dest_dir = os.path.join(self.local_dir, story_slug)
        if os.path.exists(dest_dir):
            shutil.rmtree(dest_dir)
        shutil.copytree(story_output_dir, dest_dir)
        
        # 3. Update index.html
        self._update_index_html(story_slug, story_title)

        # 4. Commit and Push
        self._run_git(["add", "."])
        self._run_git(["commit", "-m", f"Add story: {story_title}"])
        
        # Check if main branch exists, otherwise use master or current
        res = self._run_git(["branch", "--show-current"])
        current_branch = res.stdout.strip() or "main"
        
        print(f"Pushing to {current_branch}...")
        # Try to push, if it fails, pull and try again (standard git flow)
        push_res = self._run_git(["push", "origin", current_branch])
        
        if push_res.returncode != 0:
            print("Push rejected, attempting pull-merge and re-push...")
            self._run_git(["pull", "origin", current_branch, "--no-rebase"])
            push_res = self._run_git(["push", "origin", current_branch])

        if push_res.returncode == 0:
            return True, f"https://iamgpreetsinghtablet.github.io/Stories/{story_slug}/story.html"
        else:
            return False, push_res.stderr

    def _update_index_html(self, story_slug, story_title):
        index_path = os.path.join(self.local_dir, "index.html")
        
        html_head = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Magic AI Stories | Children's Library</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary: #6c5ce7;
            --secondary: #a29bfe;
            --dark: #2d3436;
            --light: #f9f9f9;
            --white: #ffffff;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { 
            font-family: 'Poppins', sans-serif; 
            background-color: var(--light); 
            color: var(--dark);
            line-height: 1.6;
        }
        .header {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: var(--white);
            padding: 80px 20px;
            text-align: center;
            clip-path: polygon(0 0, 100% 0, 100% 85%, 0% 100%);
        }
        .header h1 { font-size: 3.5rem; font-weight: 800; margin-bottom: 10px; text-shadow: 2px 2px 4px rgba(0,0,0,0.2); }
        .header p { font-size: 1.2rem; opacity: 0.9; }
        
        .container {
            max-width: 1200px;
            margin: -50px auto 60px;
            padding: 0 20px;
        }
        
        .story-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 30px;
        }
        
        .story-card {
            background: var(--white);
            border-radius: 20px;
            overflow: hidden;
            box-shadow: 0 10px 20px rgba(0,0,0,0.05);
            transition: all 0.3s ease;
            text-decoration: none;
            color: inherit;
            display: flex;
            flex-direction: column;
        }
        
        .story-card:hover {
            transform: translateY(-10px);
            box-shadow: 0 15px 30px rgba(108, 92, 231, 0.2);
        }
        
        .story-image {
            width: 100%;
            height: 250px;
            object-fit: cover;
            border-bottom: 5px solid var(--secondary);
        }
        
        .story-content {
            padding: 25px;
            flex-grow: 1;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        
        .story-title {
            font-size: 1.5rem;
            font-weight: 600;
            margin-bottom: 10px;
            color: var(--dark);
        }
        
        .read-btn {
            display: inline-block;
            margin-top: 15px;
            color: var(--primary);
            font-weight: 600;
            display: flex;
            align-items: center;
        }
        
        .read-btn::after {
            content: '→';
            margin-left: 8px;
            transition: margin-left 0.2s;
        }
        
        .story-card:hover .read-btn::after {
            margin-left: 12px;
        }
        
        footer {
            text-align: center;
            padding: 40px;
            color: #777;
            font-size: 0.9rem;
        }

        @media (max-width: 768px) {
            .header h1 { font-size: 2.5rem; }
            .container { margin-top: 20px; }
        }
    </style>
</head>
<body>
    <header class="header">
        <h1>📚 My Magic Library</h1>
        <p>Enchanting children's stories created by AI</p>
    </header>

    <div class="container">
        <div class="story-grid">
"""
        html_foot = """
        </div>
    </div>

    <footer>
        <p>&copy; 2026 Magic AI Stories. Created with 🪄 and AI.</p>
    </footer>
</body>
</html>"""

        story_cards = ""
        # List all directories that have story.html
        for item in sorted(os.listdir(self.local_dir)):
            item_path = os.path.join(self.local_dir, item)
            if os.path.isdir(item_path) and not item.startswith(".") and os.path.exists(os.path.join(item_path, "story.html")):
                # Try to get the title from data.json if it was copied
                title = item.replace("_", " ").capitalize()
                data_json_path = os.path.join(item_path, "data.json")
                if os.path.exists(data_json_path):
                    try:
                        with open(data_json_path, "r") as f:
                            data = json.load(f)
                            title = data.get("title", title)
                    except:
                        pass
                
                # Check for cover image
                cover_img = f"{item}/images/cover.jpg"
                if not os.path.exists(os.path.join(self.local_dir, cover_img)):
                    cover_img = "https://via.placeholder.com/400x300?text=No+Cover"

                story_cards += f"""
            <a href="{item}/story.html" class="story-card">
                <img src="{cover_img}" alt="{title}" class="story-image">
                <div class="story-content">
                    <h2 class="story-title">{title}</h2>
                    <span class="read-btn">Read Story</span>
                </div>
            </a>
"""

        with open(index_path, "w") as f:
            f.write(html_head + story_cards + html_foot)
