import sys
import os
sys.path.append('/home/gps/Gemini/ebook_generator')
from generator.instagram_publisher import InstagramPublisher

def test_login():
    username = "children_story_teller"
    password = "dummy_password"
    publisher = InstagramPublisher(username, password)
    success, message = publisher.login()
    print(f"Login success: {success}")
    print(f"Message: {message}")

if __name__ == "__main__":
    test_login()
