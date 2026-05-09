from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import textwrap

class InstagramStoryGenerator:
    def __init__(self):
        self.width = 1080
        self.height = 1350 # 4:5 ratio
        self.base_font_dir = "/home/gps/.fonts"
        self.fonts = {
            "Classic": os.path.join(self.base_font_dir, "Roboto-Medium.ttf"),
            "Modern": os.path.join(self.base_font_dir, "JetBrainsMono/JetBrainsMonoNerdFont-Medium.ttf"),
            "Bold": os.path.join(self.base_font_dir, "Roboto-Medium.ttf"), # Placeholder if no specific bold found
            "Fancy": os.path.join(self.base_font_dir, "Roboto-Medium.ttf") # Placeholder
        }

    def _get_font_for_theme(self, theme_text):
        theme_text = theme_text.lower()
        if any(x in theme_text for x in ["tech", "future", "time", "robot", "space", "mystery", "digital", "clock", "galaxy", "fantasy", "magic"]):
            return self.fonts["Modern"]
        return self.fonts["Classic"]

    def create_story_page(self, image_path, text, output_path, theme="General"):
        """
        Creates a 4:5 Instagram Story image with a blurred background,
        the main illustration, and the text in a centered white box.
        """
        print(f"Creating Instagram Story page for: {output_path}...")
        try:
            with Image.open(image_path) as img:
                # 1. Create base canvas (blurred background)
                background = img.resize((self.width, self.height), Image.Resampling.LANCZOS)
                background = background.filter(ImageFilter.GaussianBlur(radius=50))
                
                # 2. Paste original image at top
                img_resized = img.resize((1080, 1080), Image.Resampling.LANCZOS)
                background.paste(img_resized, (0, 0))
                
                # 3. Setup Drawing
                draw = ImageDraw.Draw(background)
                font_path = self._get_font_for_theme(theme)
                
                # 4. Draw Text with Responsive Box (fitting in bottom 270px)
                max_box_width = 1000
                max_box_height = 250
                max_font_size = 45
                min_font_size = 25
                
                font_size = max_font_size
                wrapped_lines = []
                
                while font_size >= min_font_size:
                    font = ImageFont.truetype(font_path, font_size) if font_path and os.path.exists(font_path) else ImageFont.load_default()
                    
                    chars_per_line = int(max_box_width / (font_size * 0.6))
                    wrapper = textwrap.TextWrapper(width=chars_per_line)
                    wrapped_lines = wrapper.wrap(text=text)
                    
                    line_heights = [draw.textbbox((0, 0), line, font=font)[3] - draw.textbbox((0, 0), line, font=font)[1] for line in wrapped_lines]
                    total_height = sum(line_heights) + (len(wrapped_lines) - 1) * 10
                    
                    if total_height <= max_box_height - 40:
                        break
                    font_size -= 5
                
                max_line_width = 0
                for line in wrapped_lines:
                    bbox = draw.textbbox((0, 0), line, font=font)
                    max_line_width = max(max_line_width, bbox[2] - bbox[0])
                
                actual_box_width = min(max_box_width, max_line_width + 60)
                actual_box_height = total_height + 40
                
                box_x = (self.width - actual_box_width) // 2
                box_y = 1080 + (270 - actual_box_height) // 2
                
                # Draw white box (Solid)
                draw.rectangle([box_x, box_y, box_x + actual_box_width, box_y + actual_box_height], fill=(255, 255, 255, 255))
                
                # Draw Text
                current_y = box_y + 20
                for line in wrapped_lines:
                    bbox = draw.textbbox((0, 0), line, font=font)
                    w = bbox[2] - bbox[0]
                    draw.text((box_x + (actual_box_width - w) // 2, current_y), line, font=font, fill=(40, 30, 20))
                    current_y += (bbox[3] - bbox[1]) + 10

                # 5. Save
                background.convert("RGB").save(output_path, "JPEG", quality=95)
                return output_path
        except Exception as e:
            print(f"Error creating Instagram story: {e}")
            import traceback
            traceback.print_exc()
            return None
