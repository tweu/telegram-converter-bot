import os
from pathlib import Path
from typing import List
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import docx

# Регистрируем шрифт с поддержкой кириллицы
FONT_NAME = "Helvetica"
possible_fonts = [
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]
for font_path in possible_fonts:
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont("CustomFont", font_path))
            FONT_NAME = "CustomFont"
            break
        except Exception:
            pass

def photos_to_pdf(image_paths: List[str | Path], output_pdf_path: str | Path) -> str:
    """Объединяет список изображений в один PDF файл."""
    if not image_paths:
        raise ValueError("Список изображений пуст.")

    images = []
    for path in image_paths:
        img = Image.open(path)
        # Преобразуем в RGB если RGBA или другие форматы
        if img.mode in ("RGBA", "P", "LA"):
            rgb_img = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            rgb_img.paste(img, mask=img.split()[3] if "A" in img.mode else None)
            images.append(rgb_img)
        else:
            images.append(img.convert("RGB"))

    first_image = images[0]
    first_image.save(
        output_pdf_path,
        "PDF",
        resolution=100.0,
        save_all=True,
        append_images=images[1:]
    )
    return str(output_pdf_path)

def text_to_pdf(text: str, output_pdf_path: str | Path) -> str:
    """Конвертирует простой текст в PDF с разбивкой по строкам и страницам."""
    c = canvas.Canvas(str(output_pdf_path), pagesize=A4)
    width, height = A4
    margin = 40
    y = height - margin
    line_height = 16

    c.setFont(FONT_NAME, 11)

    lines = text.split("\n")
    for line in lines:
        # Простой перенос строк по длине символов
        max_chars = int((width - 2 * margin) / 6.5)
        wrapped_lines = [line[i:i + max_chars] for i in range(0, max(len(line), 1), max_chars)] if line else [""]
        for sub_line in wrapped_lines:
            if y <= margin + line_height:
                c.showPage()
                c.setFont(FONT_NAME, 11)
                y = height - margin
            c.drawString(margin, y, sub_line)
            y -= line_height

    c.save()
    return str(output_pdf_path)

def docx_to_pdf(docx_path: str | Path, output_pdf_path: str | Path) -> str:
    """Извлекает текст из DOCX и сохраняет в PDF."""
    doc = docx.Document(docx_path)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    return text_to_pdf("\n".join(full_text), output_pdf_path)

