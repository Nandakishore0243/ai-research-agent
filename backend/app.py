from flask import Flask, request, jsonify, send_file
import requests, os, re
from docx import Document
from pptx import Presentation
from pptx.util import Inches, Pt
from io import BytesIO
from PIL import Image
from flask_cors import CORS
from urllib.parse import quote  # Required for safe download URLs

app = Flask(__name__)
CORS(app)

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

N8N_WEBHOOK = "https://nandakishore0243.app.n8n.cloud/webhook/ai-research-agent"

# --- HELPERS ---
MAX_BULLETS_PER_SLIDE = 4
MAX_CHARS_PER_BULLET = 90

def clean_lines(text):
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"\*\*", "", line).strip()
        if len(line) > 10:
            lines.append(line)
    return lines

def split_bullets(lines):
    bullets = []
    for l in lines:
        if len(l) > MAX_CHARS_PER_BULLET:
            parts = re.split(r'[.;]', l)
            bullets.extend([p.strip() for p in parts if len(p.strip()) > 10])
        else:
            bullets.append(l)
    return bullets

def chunk_list(lst, size):
    return [lst[i:i + size] for i in range(0, len(lst), size)]

def extract_image_url(img):
    if isinstance(img, dict):
        return img.get("original") or img.get("thumbnail")
    if isinstance(img, str):
        return img
    return None

def download_image(url):
    try:
        res = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        res.raise_for_status()
        if "image" not in res.headers.get("Content-Type", ""):
            return None
        img = Image.open(BytesIO(res.content)).convert("RGB")
        out = BytesIO()
        img.save(out, format="JPEG")
        out.seek(0)
        return out
    except Exception as e:
        print("⚠️ Image skipped:", e)
        return None

def add_text_image_slide(prs, title, bullets, image_url=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    tf_title = title_box.text_frame
    tf_title.text = title
    tf_title.paragraphs[0].font.size = Pt(28)
    tf_title.paragraphs[0].font.bold = True
    text_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.3), Inches(4.5), Inches(4.5))
    tf = text_box.text_frame
    tf.word_wrap = True
    tf.clear()
    for i, bullet in enumerate(bullets):
        p = tf.add_paragraph() if i else tf.paragraphs[0]
        p.text = bullet
        p.font.size = Pt(16)
    if image_url:
        img_stream = download_image(image_url)
        if img_stream:
            slide.shapes.add_picture(img_stream, Inches(5.2), Inches(1.4), width=Inches(4), height=Inches(4.5))

# --- API ROUTES ---
@app.route("/research", methods=["POST"])
def research():
    topic = request.json.get("topic")
    if not topic:
        return jsonify({"error": "Topic missing"}), 400

    ai_res = requests.post(N8N_WEBHOOK, json={"topic": topic}, timeout=60)
    ai = ai_res.json()
    content = ai.get("research", "")
    images = [extract_image_url(i) for i in ai.get("images", []) if extract_image_url(i)][:10]

    docx_path = os.path.join(OUTPUT_DIR, f"{topic}.docx")
    doc = Document()
    doc.add_heading(topic, 0)
    for line in clean_lines(content):
        doc.add_paragraph(line)
    doc.save(docx_path)

    ppt_path = os.path.join(OUTPUT_DIR, f"{topic}.pptx")
    prs = Presentation()
    title_slide = prs.slides.add_slide(prs.slide_layouts[0])
    title_slide.shapes.title.text = topic
    title_slide.placeholders[1].text = "AI Research Agent"

    sections = {"Introduction": [], "Key Concepts": [], "Conclusion": []}
    current = None
    for line in clean_lines(content):
        for key in sections:
            if key.lower() in line.lower():
                current = key
                break
        else:
            if current: sections[current].append(line)

    img_index = 0
    for section, lines in sections.items():
        bullets = split_bullets(lines)
        for chunk in chunk_list(bullets, MAX_BULLETS_PER_SLIDE):
            img_url = images[img_index] if img_index < len(images) else None
            add_text_image_slide(prs, section, chunk, img_url)
            img_index += 1
    prs.save(ppt_path)

    # Encoded URLs to handle spaces
    safe_topic = quote(topic)
    return jsonify({
        "docx": f"http://127.0.0.1:5000/download/{safe_topic}.docx",
        "ppt": f"http://127.0.0.1:5000/download/{safe_topic}.pptx"
    })

@app.route("/download/<path:filename>")
def download(filename):
    return send_file(os.path.join(OUTPUT_DIR, filename), as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True, port=5000)