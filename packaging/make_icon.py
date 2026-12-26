"""ساخت assets/icon.icns از icon.PNG (گوشه‌های گرد و سایزهای استاندارد مک)."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "icon.PNG"
ASSETS = ROOT / "assets"
OUT_ICNS = ASSETS / "icon.icns"
OUT_PNG = ASSETS / "icon.png"

SIZES = [
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
]


def _squircle_mask(size: int, radius_ratio: float = 0.2237) -> Image.Image:
    """ماسک گوشه‌های گرد شبیه آیکون‌های macOS با anti-alias."""
    scale = 4
    big = size * scale
    mask = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask)
    radius = int(round(big * radius_ratio))
    draw.rounded_rectangle((0, 0, big - 1, big - 1), radius=radius, fill=255)
    return mask.resize((size, size), Image.Resampling.LANCZOS)


def main():
    if not SRC.exists():
        raise SystemExit(f"فایل آیکون پیدا نشد: {SRC}")
    ASSETS.mkdir(parents=True, exist_ok=True)

    img = Image.open(SRC).convert("RGBA")
    # برش مربعی از مرکز (برای هر تصویر غیرمربعی هم امن است)
    w, h = img.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    img = img.crop((left, top, left + side, top + side))

    master = img.resize((1024, 1024), Image.Resampling.LANCZOS)
    mask = _squircle_mask(1024)
    master.putalpha(ImageChops.multiply(master.getchannel("A"), mask))

    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "icon.iconset"
        iconset.mkdir()
        for filename, size in SIZES:
            resized = master.resize((size, size), Image.Resampling.LANCZOS)
            resized.save(iconset / filename)
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(OUT_ICNS)],
            check=True,
        )

    master.resize((512, 512), Image.Resampling.LANCZOS).save(OUT_PNG)
    print(f"ساخته شد: {OUT_ICNS} ({OUT_ICNS.stat().st_size} bytes)")
    print(f"ساخته شد: {OUT_PNG}")


if __name__ == "__main__":
    main()
