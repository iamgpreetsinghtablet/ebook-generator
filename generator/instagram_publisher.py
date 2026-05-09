from instagrapi import Client
import os
import time
import json

class InstagramPublisher:
    def __init__(self, username, password, proxy=None):
        self.username = username
        self.password = password
        self.proxy = proxy
        self.cl = Client()
        if self.proxy:
            print(f"Using proxy: {self.proxy}")
            self.cl.set_proxy(self.proxy)
        
        # Set a more realistic user agent
        self.cl.set_user_agent()
        self.session_file = f"ig_session_{self.username}.json"

    def login(self):
        print(f"Logging in to Instagram as {self.username}...")
        try:
            # Set a consistent device to avoid frequent verification requests
            self.cl.set_device({
                "app_version": "269.0.0.18.75",
                "android_version": 26,
                "android_release": "8.0.0",
                "dpi": "480dpi",
                "resolution": "1080x1920",
                "manufacturer": "samsung",
                "device": "SM-G960F",
                "model": "starlte",
                "cpu": "exynos9810",
                "version_code": "443232421",
            })
            
            session_loaded = False
            if os.path.exists(self.session_file):
                try:
                    print("Attempting to load existing session...")
                    self.cl.load_settings(self.session_file)
                    # Use a very light request to verify session
                    self.cl.get_timeline_feed()
                    session_loaded = True
                    print("Session resumed successfully.")
                except Exception as se:
                    print(f"Session resumption failed: {se}. Resetting client...")
                    # Re-initialize client if session is dead
                    self.cl = Client()
                    if self.proxy:
                        self.cl.set_proxy(self.proxy)
                    # Re-set device after re-init
                    self.cl.set_device({
                        "app_version": "269.0.0.18.75",
                        "android_version": 26,
                        "android_release": "8.0.0",
                        "dpi": "480dpi",
                        "resolution": "1080x1920",
                        "manufacturer": "samsung",
                        "device": "SM-G960F",
                        "model": "starlte",
                        "cpu": "exynos9810",
                        "version_code": "443232421",
                    })

            if not session_loaded:
                print("Performing fresh login...")
                # Small jitter delay to seem more human
                time.sleep(2)
                self.cl.login(self.username, self.password)
                self.cl.dump_settings(self.session_file)
                print("Fresh login successful, session saved.")

            return True, "Successfully logged in."

        except Exception as e:
            print(f"DEBUG: Raw Instagram Login Error: {e}")
            error_msg = str(e).lower()
            if "challenge_required" in error_msg:
                return False, "Checkpoint Required: Please open Instagram on your phone, approve the login, and try again."
            if "checkpoint_required" in error_msg:
                return False, "Security Check: Instagram is asking for verification (Email/SMS). Please log in via a browser first to clear this."
            if "feedback_required" in error_msg or "rate limit" in error_msg:
                return False, "Rate Limited: Too many attempts. Please wait 15-30 minutes."
            if "please wait a few minutes" in error_msg:
                return False, "Rate Limited: Instagram is blocking attempts. Wait at least 10 minutes."
            if "mobile" in error_msg or "phone" in error_msg:
                return False, f"Verification Needed: Instagram requires a mobile number or verification. Error: {str(e)}"
            
            return False, f"Login Error: {str(e)}"

    def publish_carousel(self, image_paths, caption):
        """
        Publishes a carousel post to the Instagram feed.
        """
        print(f"Publishing carousel with {len(image_paths)} images...")
        try:
            # Ensure images are in the correct format for Instagram (often JPEG)
            # and within size limits. PIL can be used for pre-processing if needed.
            
            media = self.cl.album_upload(
                image_paths,
                caption=caption
            )
            return True, media.pk
        except Exception as e:
            return False, str(e)
