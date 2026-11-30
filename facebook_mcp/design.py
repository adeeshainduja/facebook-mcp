"""Reusable square advertisement templates powered by Pillow."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DEFAULT_BRAND = {"primary_color": "#7A1F5D", "secondary_color": "#F4C95D", "text_color": "#FFFFFF", "business_name": "Mali Creation"}


def load_brand(path: Path) -> dict[str, str]:
    brand = dict(DEFAULT_BRAND)
    if not path.exists():
        return brand
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^[-*]\s*([a-z_]+)\s*:\s*(.+?)\s*$", line.strip(), re.I)
        if match:
            brand[match.group(1).lower()] = match.group(2).strip().strip("`\"")
    return brand


def _font(size: int, bold: bool = False):
    candidates = [Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
                  Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def _fit(draw: ImageDraw.ImageDraw, text: str, max_width: int, start: int, bold: bool = False):
    size = start
    while size >= 24:
        font = _font(size, bold)
        if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
            return font
        size -= 2
    return _font(24, bold)


def generate_advertisement(headline: str, offer: str, output_path: Path, brand_path: Path,
                           template: str = "modern", product_image: str | None = None) -> Path:
    if template not in {"modern", "minimal", "bold"}:
        raise ValueError("template must be modern, minimal, or bold")
    brand = load_brand(brand_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    primary, secondary, text_color = brand["primary_color"], brand["secondary_color"], brand["text_color"]
    canvas = Image.new("RGB", (1080, 1080), primary)
    draw = ImageDraw.Draw(canvas)
    if template == "modern":
        draw.ellipse((650, -150, 1200, 400), fill=secondary)
        draw.rounded_rectangle((70, 650, 1010, 980), radius=45, fill="#FFFFFF")
        offer_color = primary
    elif template == "minimal":
        canvas.paste("#FAFAF7", (0, 0, 1080, 1080))
        draw.rectangle((0, 0, 35, 1080), fill=primary)
        draw.rectangle((35, 0, 55, 1080), fill=secondary)
        text_color, offer_color = primary, primary
    else:
        draw.polygon([(0, 800), (1080, 500), (1080, 1080), (0, 1080)], fill=secondary)
        offer_color = primary
    if product_image:
        photo = Image.open(product_image).convert("RGB")
        photo.thumbnail((430, 430))
        canvas.paste(photo, (580, 180), photo if photo.mode == "RGBA" else None)
    draw.text((75, 70), brand.get("business_name", "Mali Creation"), font=_font(42, True), fill=text_color)
    draw.text((75, 240), headline, font=_fit(draw, headline, 900, 78, True), fill=text_color)
    draw.multiline_text((110, 720), offer, font=_fit(draw, offer, 830, 60, True), fill=offer_color, spacing=16)
    draw.text((110, 915), brand.get("call_to_action", "Order today"), font=_font(34, True), fill=offer_color)
    canvas.save(output_path, "PNG", optimize=True)
    return output_path
