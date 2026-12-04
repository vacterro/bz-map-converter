"""Build the application icon from the operator-supplied favicon.png.
Produces assets/icon.ico (16/32/48/256) and the PNG sources. Pillow is a
build-time-only dependency; the release ships only the .ico inside the
executable."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SOURCE = ROOT / "favicon.png"

SIZES = [16, 32, 48, 256]


def main():
    ASSETS.mkdir(exist_ok=True)
    favicon = Image.open(SOURCE).convert("RGBA")
    master = favicon.resize((256, 256), Image.LANCZOS)
    master.save(ASSETS / "icon.ico", format="ICO",
                sizes=[(size, size) for size in SIZES])
    master.save(ASSETS / "icon.png")
    for size in SIZES:
        master.resize((size, size), Image.LANCZOS).save(
            ASSETS / f"icon_{size}.png")
    print("icon written:", ASSETS / "icon.ico")


if __name__ == "__main__":
    main()
