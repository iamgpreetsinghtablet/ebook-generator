import streamlit as st
import os
import json
import asyncio
from generator.story import StoryGenerator
from generator.images import ImageGenerator
from generator.poster import PosterGenerator
from generator.document import DocumentGenerator
from generator.social import SocialMediaGenerator
from generator.github import GitHubPublisher
from generator.instagram import InstagramStoryGenerator
from generator.instagram_publisher import InstagramPublisher
from generator.database import get_history, update_story_title
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Magic Book AI", page_icon="📚", layout="wide")

REPO_URL = "https://github.com/iamgpreetsinghtablet/Stories.git"

# Initialize Session State
if "story_data" not in st.session_state:
    st.session_state.story_data = None
if "output_dir" not in st.session_state:
    st.session_state.output_dir = None
if "story_slug" not in st.session_state:
    st.session_state.story_slug = None
if "ig_text" not in st.session_state:
    st.session_state.ig_text = None
if "draft_mode" not in st.session_state:
    st.session_state.draft_mode = False

# Load history from DB
history = get_history()

async def generate_all_images(image_gen, story_data, images_dir, current_style, progress_callback=None):
    semaphore = asyncio.Semaphore(1) # Sequential to avoid 429
    total_images = len(story_data['pages']) + 1
    completed = 0
    
    async def sem_task(prompt, path, style, idx, label):
        nonlocal completed
        async with semaphore:
            await asyncio.sleep(idx * 0.5) # Jitter delay
            result = await image_gen.generate_image_async(prompt, path, style=style)
            completed += 1
            if progress_callback:
                progress_callback(completed / total_images, f"✅ Finished {label} ({completed}/{total_images})")
            return result

    tasks = []
    # Cover
    cover_path = os.path.join(images_dir, "cover.jpg")
    tasks.append(sem_task(story_data['cover_prompt'], cover_path, current_style, 0, "Cover"))
    
    # Pages
    for i, page in enumerate(story_data['pages']):
        p_num = page['page_number']
        page_path = os.path.join(images_dir, f"page_{p_num}.jpg")
        tasks.append(sem_task(page['image_prompt'], page_path, current_style, i + 1, f"Page {p_num}"))
    
    await asyncio.gather(*tasks)

def run_generation_pipeline(theme, style='Whimsical', story_data=None):
    story_slug = theme.lower().replace(" ", "_")[:20]
    output_dir = os.path.join("output", story_slug)
    images_dir = os.path.join(output_dir, "images")
    os.makedirs(images_dir, exist_ok=True)

    with st.status(f"🪄 Completing Magic: {theme}...", expanded=True) as status:
        progress_bar = st.progress(0, text="Starting the magic...")
        
        # 1. Images (Async)
        st.write(f"🎨 Painting all illustrations in parallel ({style})...")
        image_gen = ImageGenerator()
        
        def update_progress(pct, text):
            progress_bar.progress(pct, text=text)

        asyncio.run(generate_all_images(image_gen, story_data, images_dir, style, progress_callback=update_progress))

        cover_path = os.path.join(images_dir, "cover.jpg")

        # 2. Instagram Poster
        st.write("📱 Creating Instagram post...")
        update_progress(0.9, text="📱 Creating Instagram post...")
        poster_gen = PosterGenerator()
        poster_path = os.path.join(output_dir, "instagram_poster.jpg")
        poster_gen.create_instagram_poster(cover_path, poster_path, story_data['title'])
        
        social_gen = SocialMediaGenerator()
        ig_text = social_gen.generate_caption(story_data['title'], theme)

        # 3. Documents
        st.write("📄 Binding the book...")
        update_progress(0.95, text="📄 Binding the book...")
        doc_gen = DocumentGenerator()
        doc_gen.save_documents(story_data, output_dir)

        # 4. Instagram Stories
        st.write("📸 Creating Instagram Story slides...")
        update_progress(0.98, text="📸 Creating Instagram Story slides...")
        ig_story_gen = InstagramStoryGenerator()
        stories_dir = os.path.join(output_dir, "instagram_stories")
        os.makedirs(stories_dir, exist_ok=True)
        
        ig_story_gen.create_story_page(cover_path, f"New Story: {story_data['title']}", os.path.join(stories_dir, "0_cover.jpg"))
        for page in story_data['pages']:
            page_img = os.path.join(images_dir, f"page_{page['page_number']}.jpg")
            ig_story_gen.create_story_page(page_img, page['text'], os.path.join(stories_dir, f"page_{page['page_number']}.jpg"))

        # Finalize
        update_progress(1.0, text="✨ All done!")
        with open(os.path.join(output_dir, "data.json"), "w") as f:
            json.dump(story_data, f)
        
        update_story_title(story_slug, story_data['title'])

        st.session_state.story_data = story_data
        st.session_state.output_dir = output_dir
        st.session_state.story_slug = story_slug
        st.session_state.ig_text = ig_text
        st.session_state.draft_mode = False
        
        status.update(label="✅ Magic complete!", state="complete", expanded=False)

st.markdown("Enter a theme to generate a unique story, illustrations, ebook, and Instagram post.")

col_theme, col_style, col_auto = st.columns([2, 1, 1])
with col_theme:
    theme = st.text_input("Story Theme", placeholder="e.g. A brave squirrel who lost his nuts", value=st.session_state.get("auto_theme", ""))
with col_style:
    style = st.selectbox("Image Style", ["Whimsical", "Watercolor", "3D Render", "Oil Painting", "Pencil Sketch", "Cinematic", "Comic Book"])
with col_auto:
    st.write("") # Padding
    if st.button("🎲 Surprise Me"):
        with st.spinner("Brainstorming..."):
            story_gen = StoryGenerator(api_key=st.session_state.get("nvidia_api_key") or os.getenv("NVIDIA_API_KEY"))
            st.session_state.auto_theme = story_gen.generate_theme(history=history)
            st.rerun()

if st.button("🚀 Generate Story Draft"):
    if not theme:
        st.error("Please enter a theme!")
    else:
        with st.spinner("📖 Writing the story..."):
            story_gen = StoryGenerator(api_key=st.session_state.get("nvidia_api_key") or os.getenv("NVIDIA_API_KEY"))
            st.session_state.story_data = story_gen.generate_story(theme, history=history)
            st.session_state.draft_mode = True
            st.session_state.theme = theme
            st.session_state.style = style
            st.session_state.auto_theme = "" # Reset

# Draft Editing Mode
if st.session_state.draft_mode and st.session_state.story_data:
    st.divider()
    st.header("📝 Review & Edit Story Draft")
    st.info("Edit the title, page text, or image prompts below before generating illustrations.")
    
    draft = st.session_state.story_data
    draft['title'] = st.text_input("Book Title", draft['title'])
    draft['cover_prompt'] = st.text_area("Cover Image Prompt", draft['cover_prompt'])
    
    for i, page in enumerate(draft['pages']):
        st.subheader(f"Page {page['page_number']}")
        col_txt, col_img = st.columns(2)
        draft['pages'][i]['text'] = col_txt.text_area(f"Text (P{page['page_number']})", page['text'], key=f"txt_{i}")
        draft['pages'][i]['image_prompt'] = col_img.text_area(f"Image Prompt (P{page['page_number']})", page['image_prompt'], key=f"img_{i}")
    
    if st.button("✨ Approve & Generate Full Book"):
        st.session_state.story_data = draft
        run_generation_pipeline(st.session_state.theme, style=st.session_state.style, story_data=draft)
        st.rerun()

# UI Display from Session State (Finalized Story)
if st.session_state.story_data and not st.session_state.draft_mode:
    story_data = st.session_state.story_data
    output_dir = st.session_state.output_dir
    story_slug = st.session_state.story_slug
    ig_text = st.session_state.ig_text
    images_dir = os.path.join(output_dir, "images")
    cover_path = os.path.join(images_dir, "cover.jpg")
    poster_path = os.path.join(output_dir, "instagram_poster.jpg")

    st.divider()
    
    # Tabs for different views
    tab1, tab2 = st.tabs(["📖 Book View", "📸 Instagram Stories"])
    
    with tab1:
        col1, col2 = st.columns([1, 1])

        with col1:
            if os.path.exists(cover_path):
                st.image(cover_path, caption="Book Cover", use_container_width=True)
            else:
                st.warning("🎨 Book Cover image is missing.")
            st.subheader("Instagram Caption")
            st.code(ig_text)

        with col2:
            st.header(story_data['title'])
            for page in story_data['pages']:
                st.markdown(f"**Page {page['page_number']}**")
                st.write(page['text'])
                page_img_path = os.path.join(images_dir, f"page_{page['page_number']}.jpg")
                if os.path.exists(page_img_path):
                    st.image(page_img_path, use_container_width=True)
                else:
                    st.warning(f"🎨 Image for Page {page['page_number']} is missing. Use the 'Recover Assets' tool below.")

    with tab2:
        st.subheader("Instagram Story Slides (9:16)")
        stories_dir = os.path.join(output_dir, "instagram_stories")
        if os.path.exists(stories_dir):
            story_files = sorted([f for f in os.listdir(stories_dir) if f.endswith(".jpg")])
            
            # Display in a grid
            cols = st.columns(3)
            for idx, sfile in enumerate(story_files):
                with cols[idx % 3]:
                    st.image(os.path.join(stories_dir, sfile), caption=sfile, use_container_width=True)
        else:
            st.info("Instagram stories not generated for this older story.")

    st.divider()
    st.subheader("📥 Downloads & Publishing")
    dcol1, dcol2, dcol3, dcol4 = st.columns(4)
    
    with open(os.path.join(output_dir, "ebook.pdf"), "rb") as f:
        dcol1.download_button("Download PDF Ebook", f, "ebook.pdf", "application/pdf")
    
    with open(os.path.join(output_dir, "story.html"), "rb") as f:
        dcol2.download_button("Download Blog Post (HTML)", f, "blog.html", "text/html")
    
    with open(poster_path, "rb") as f:
        dcol3.download_button("Download Instagram Poster", f, "instagram.jpg", "image/jpeg")
        
    if dcol4.button("🚀 Push to GitHub"):
        with st.spinner("Publishing to GitHub..."):
            publisher = GitHubPublisher(REPO_URL)
            success, message = publisher.publish_story(story_slug, story_data['title'], output_dir)
            if success:
                st.success(f"Successfully published! [View Story]({message})")
            else:
                st.error(f"Failed to publish: {message}")

    st.divider()
    st.subheader("📸 Instagram Feed")
    if st.button("📱 Post Carousel to Instagram"):
        ig_user = st.session_state.get("ig_user")
        ig_pass = st.session_state.get("ig_pass")
        ig_proxy = st.session_state.get("ig_proxy")
        
        if not ig_user or not ig_pass:
            st.error("Please set Instagram credentials in the sidebar first!")
        else:
            with st.spinner("Logging in and uploading carousel..."):
                # Gather images: cover + all pages
                image_paths = [os.path.join(images_dir, "cover.jpg")]
                for page in sorted(story_data['pages'], key=lambda x: x['page_number']):
                    image_paths.append(os.path.join(images_dir, f"page_{page['page_number']}.jpg"))
                
                publisher = InstagramPublisher(ig_user, ig_pass, proxy=ig_proxy)
                login_ok, msg = publisher.login()
                if login_ok:
                    success, media_id = publisher.publish_carousel(image_paths, ig_text)
                    if success:
                        st.success(f"Successfully posted to Instagram! Media ID: {media_id}")
                    else:
                        st.error(f"Failed to post: {msg}")
                else:
                    st.error(f"Instagram Login Failed: {msg}")

    st.info(f"Story assets available in: `{output_dir}`")

# Sidebar
st.sidebar.title("🛠️ Settings & History")

st.sidebar.subheader("🔑 API Configuration")
nv_key = st.sidebar.text_input("NVIDIA API Key", os.getenv("NVIDIA_API_KEY", ""), type="password")

if st.sidebar.button("💾 Save Key"):
    st.session_state.nvidia_api_key = nv_key
    st.sidebar.success("API Key saved for this session!")

st.sidebar.divider()
st.sidebar.subheader("📸 Instagram Credentials")
ig_user_in = st.sidebar.text_input("Username", os.getenv("INSTAGRAM_USERNAME", ""))
ig_pass_in = st.sidebar.text_input("Password", os.getenv("INSTAGRAM_PASSWORD", ""), type="password")
ig_proxy_in = st.sidebar.text_input("Proxy (Optional)", placeholder="http://user:pass@host:port")

if st.sidebar.button("💾 Save IG Credentials"):
    st.session_state.ig_user = ig_user_in
    st.session_state.ig_pass = ig_pass_in
    st.session_state.ig_proxy = ig_proxy_in
    st.sidebar.success("Credentials saved for this session!")

if st.sidebar.button("🔐 Verify Instagram Login"):
    if not ig_user_in or not ig_pass_in:
        st.sidebar.error("Please enter Username and Password!")
    else:
        with st.sidebar.status("🔄 Authenticating...", expanded=False) as login_status:
            publisher = InstagramPublisher(ig_user_in, ig_pass_in, proxy=ig_proxy_in)
            ok, msg = publisher.login()
            if ok:
                login_status.update(label="✅ Connected to Instagram", state="complete")
                st.sidebar.success(msg)
            else:
                login_status.update(label="❌ Login Failed", state="error")
                st.sidebar.error(msg)

st.sidebar.divider()
st.sidebar.subheader("🤖 Autonomous Mode")
if st.sidebar.button("🎭 Create Random Story Now"):
    with st.status("🤖 AI is taking control...", expanded=True) as status:
        story_gen = StoryGenerator(api_key=st.session_state.get("nvidia_api_key") or os.getenv("NVIDIA_API_KEY"))
        st.write("🧠 Brainstorming a unique theme...")
        auto_theme = story_gen.generate_theme(history=history)
        st.write(f"🌟 Selected Theme: {auto_theme}")
        
        st.write("📖 Writing the narrative...")
        auto_story_data = story_gen.generate_story(auto_theme, history=history)
        
        # Determine a random style
        import random
        auto_style = random.choice(["Whimsical", "Watercolor", "3D Render", "Cinematic", "Comic Book"])
        
        st.write(f"🎨 Style chosen: {auto_style}")
        status.update(label=f"✅ Draft Ready: {auto_story_data['title']}", state="complete", expanded=False)
        
        st.session_state.story_data = auto_story_data
        st.session_state.theme = auto_theme
        st.session_state.style = auto_style
        st.session_state.draft_mode = True
        st.rerun()

st.sidebar.divider()
st.sidebar.subheader("GitHub Repository")
st.sidebar.code(REPO_URL)

st.sidebar.divider()
st.sidebar.subheader("⏳ Pending Generations")
if os.path.exists("output"):
    pending = []
    for d in os.listdir("output"):
        d_path = os.path.join("output", d)
        if os.path.isdir(d_path) and os.path.exists(os.path.join(d_path, "state.json")):
            pending.append(d)
    
    if pending:
        selected_pending = st.sidebar.selectbox("Select to resume", ["-- Choose --"] + sorted(pending))
        if selected_pending != "-- Choose --":
            if st.sidebar.button("⏯️ Resume Generation"):
                state_path = os.path.join("output", selected_pending, "state.json")
                with open(state_path, "r") as f:
                    resume_state = json.load(f)
                
                # Recover theme from slug-like name if needed, or better, save it in state
                # For now, we use the folder name as a proxy for theme
                resume_theme = selected_pending.replace("_", " ").capitalize()
                run_generation_pipeline(resume_theme, existing_state=resume_state)
                st.rerun()
    else:
        st.sidebar.info("No pending tasks.")

st.sidebar.divider()
st.sidebar.subheader("📚 Story Library")

if os.path.exists("output"):
    past_stories = [d for d in os.listdir("output") if os.path.isdir(os.path.join("output", d)) and os.path.exists(os.path.join("output", d, "data.json"))]
    if past_stories:
        selected_story = st.sidebar.selectbox("Select a story to view", ["-- Choose --"] + sorted(past_stories))
        if selected_story != "-- Choose --":
            if st.sidebar.button("📖 Load Story"):
                story_path = os.path.join("output", selected_story)
                data_json = os.path.join(story_path, "data.json")
                if os.path.exists(data_json):
                    with open(data_json, "r") as f:
                        st.session_state.story_data = json.load(f)
                    st.session_state.output_dir = story_path
                    st.session_state.story_slug = selected_story
                    # We can't easily recover ig_text without saving it too, 
                    # but we can just say "Reloaded"
                    st.session_state.ig_text = "Story reloaded from library."
                    st.rerun()
                else:
                    st.sidebar.error("No data.json found for this story.")
    else:
        st.sidebar.info("No stories in library yet.")

st.sidebar.divider()
st.sidebar.subheader("Recent Themes")
for h in history[::-1]:
    st.sidebar.text(f"• {h}")
