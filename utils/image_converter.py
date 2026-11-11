from pathlib import Path
from PIL import Image

SUPPORTED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "BMP": ".bmp",
    "TIFF": ".tiff"
}

def convert_image(input_path: str | Path, target_format: str, output_path: str | Path = None) -> str:
    """
    Конвертирует изображение в указанный формат.
    target_format: 'JPEG', 'PNG', 'WEBP', 'BMP' и т.д.
    """
    target_format = target_format.upper()
    if target_format not in SUPPORTED_FORMATS:
        raise ValueError(f"Неподдерживаемый формат: {target_format}")

    input_path = Path(input_path)
    if not output_path:
        ext = SUPPORTED_FORMATS[target_format]
        output_path = input_path.with_suffix(ext)
    else:
        output_path = Path(output_path)

    with Image.open(input_path) as img:
        # Для JPEG требуется режим RGB (не RGBA)
        if target_format == "JPEG" and img.mode in ("RGBA", "P", "LA"):
            rgb_img = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            rgb_img.paste(img, mask=img.split()[3] if "A" in img.mode else None)
            rgb_img.save(output_path, "JPEG", quality=95)
        else:
            img.save(output_path, target_format)

    return str(output_path)

