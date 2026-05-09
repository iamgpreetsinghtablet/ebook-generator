from PIL import Image, ImageDraw, ImageFont
import os
import textwrap

class PosterGenerator:
    def __init__(self):
        self.base_font_dir = "/home/gps/.fonts"
        self.fonts = {
            "Classic": os.path.join(self.base_font_dir, "Roboto-Medium.ttf"),
            "Modern": os.path.join(self.base_font_dir, "JetBrainsMono/JetBrainsMonoNerdFont-Medium.ttf")
        }

    def _get_font_for_theme(self, theme_text):
        theme_text = theme_text.lower()
        if any(x in theme_text for x in ["tech", "future", "time", "robot", "space", "mystery", "digital", "clock", "galaxy", "fantasy", "magic"]):
            return self.fonts["Modern"]
        return self.fonts["Classic"]

    def create_instagram_poster(self, input_image_path, output_path, title="", theme="General"):
        """
        Creates an Instagram-optimized version of the image (4:5) with title.
        Ensures title fits in the white box.
        """
        print(f"Creating Instagram poster from {input_image_path}...")
        try:
            with Image.open(input_image_path) as img:
                width, height = img.size
                
                # 1. Standardize Aspect Ratio 4:5
                target_ratio = 4 / 5
                current_ratio = width / height
                
                if current_ratio > target_ratio:
                    new_width = int(height * target_ratio)
                    left = (width - new_width) / 2
                    img = img.crop((left, 0, left + new_width, height))
                elif current_ratio < target_ratio:
                    new_height = int(width / target_ratio)
                    top = (height - new_height) / 2
                    img = img.crop((0, top, width, top + new_height))
                
                img = img.resize((1080, 1350), Image.Resampling.LANCZOS)
                
                if title:
                    draw = ImageDraw.Draw(img)
                    font_path = self._get_font_for_theme(theme)
                    
                    max_box_width = 800
                    max_box_height = 500
                    max_font_size = 75
                    min_font_size = 40
                    
                    font_size = max_font_size
                    wrapped_lines = []
                    
                    while font_size >= min_font_size:
                        font = ImageFont.truetype(font_path, font_size) if font_path and os.path.exists(font_path) else ImageFont.load_default()
                        
                        chars_per_line = int(max_box_width / (font_size * 0.6))
                        wrapper = textwrap.TextWrapper(width=chars_per_line)
                        wrapped_lines = wrapper.wrap(text=title)
                        
                        line_heights = [draw.textbbox((0, 0), line, font=font)[3] - draw.textbbox((0, 0), line, font=font)[1] for line in wrapped_lines]
                        total_height = sum(line_heights) + (len(wrapped_lines) - 1) * 20
                        
                        if total_height <= max_box_height - 60:
                            break
                        font_size -= 5
                        
                    # Calculate actual box dimensions
                    max_line_w = 0
                    for line in wrapped_lines:
                        bbox = draw.textbbox((0, 0), line, font=font)
                        max_line_w = max(max_line_w, bbox[2] - bbox[0])
                        
                    actual_box_w = min(max_box_width, max_line_w + 100)
                    actual_box_h = total_height + 100
                    
                    box_x = (1080 - actual_box_w) // 2
                    box_y = 1350 - actual_box_h - 150 # 150px from bottom
                    
                    # Draw White Box
                    draw.rectangle([box_x, box_y, box_x + actual_box_w, box_y + actual_box_h], fill=(255, 255, 255, 255))
                    
                    # Draw Text
                    curr_y = box_y + 50
                    for line in wrapped_lines:
                        bbox = draw.textbbox((0, 0), line, font=font)
                        w = bbox[2] - bbox[0]
                        draw.text((box_x + (actual_box_w - w) // 2, curr_y), line, font=font, fill=(40, 30, 20))
                        curr_y += (bbox[3] - bbox[1]) + 20

                img.convert("RGB").save(output_path, "JPEG", quality=95)
                return output_path
        except Exception as e:
            print(f"Error creating Instagram poster: {e}")
            return None
