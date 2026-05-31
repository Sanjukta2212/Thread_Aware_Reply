from PIL import Image, ImageDraw, ImageFont
import os

def make_icon(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Blue rounded square background
    pad = size // 8
    draw.rounded_rectangle([pad, pad, size - pad, size - pad],
                            radius=size // 5,
                            fill=(26, 115, 232, 255))

    # White "T" letter
    font_size = int(size * 0.55)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
    except Exception:
        font = ImageFont.load_default()

    text = "T"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1]
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)

    out = os.path.join(os.path.dirname(__file__), f"icon{size}.png")
    img.save(out)
    print(f"Saved {out}")

for s in [16, 48, 128]:
    make_icon(s)
