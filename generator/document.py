import markdown
from weasyprint import HTML
import os

class DocumentGenerator:
    def __init__(self):
        self.css = """
        body { font-family: 'Comic Sans MS', cursive, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: auto; padding: 20px; background-color: #f9f9f9; }
        h1 { text-align: center; color: #2c3e50; font-size: 3em; margin-bottom: 0.5em; }
        .page { page-break-after: always; text-align: center; background: white; padding: 40px; border-radius: 15px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); margin-bottom: 40px; }
        .page img { max-width: 100%; border-radius: 10px; margin-bottom: 20px; border: 5px solid #eee; }
        .page p { font-size: 1.5em; color: #555; }
        .cover { text-align: center; page-break-after: always; display: flex; flex-direction: column; justify-content: center; height: 90vh; }
        .cover img { max-width: 100%; border-radius: 20px; box-shadow: 0 10px 20px rgba(0,0,0,0.2); }
        """

    def generate_html(self, story_data, images_dir):
        html_content = f"<html><head><style>{self.css}</style></head><body>"
        html_content += f"<div class='cover'><h1>{story_data['title']}</h1><img src='images/cover.jpg'></div>"
        
        for page in story_data['pages']:
            html_content += f"<div class='page'><img src='images/page_{page['page_number']}.jpg'><p>{page['text']}</p></div>"
        
        html_content += "</body></html>"
        return html_content

    def generate_markdown(self, story_data, images_dir):
        md_content = f"# {story_data['title']}\n\n"
        md_content += f"![Cover](images/cover.jpg)\n\n"
        for page in story_data['pages']:
            md_content += f"## Page {page['page_number']}\n\n"
            md_content += f"![Page {page['page_number']}](images/page_{page['page_number']}.jpg)\n\n"
            md_content += f"{page['text']}\n\n"
        return md_content

    def save_documents(self, story_data, output_dir):
        images_dir = os.path.join(output_dir, "images")
        
        # Markdown
        md_content = self.generate_markdown(story_data, images_dir)
        with open(os.path.join(output_dir, "story.md"), "w") as f:
            f.write(md_content)
        
        # HTML
        html_content = self.generate_html(story_data, images_dir)
        with open(os.path.join(output_dir, "story.html"), "w") as f:
            f.write(html_content)
        
        # PDF
        print("Generating PDF...")
        # We need to provide the base_url so WeasyPrint can find the images
        HTML(string=html_content, base_url=output_dir).write_pdf(os.path.join(output_dir, "ebook.pdf"))
        
        print(f"Documents saved in {output_dir}")
