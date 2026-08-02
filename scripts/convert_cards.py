from __future__ import annotations

import shutil
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ARC_DIR = ROOT / "figma-export" / "arc"
HIGH_ARC_DIR = ROOT / "figma-export" / "high_arc"
SOURCE_DIR = ROOT / "media" / "source" / "png"
CARD_DIR = ROOT / "media" / "cards"
UI_DIR = ROOT / "media" / "ui"
UI_SOURCE_DIR = ROOT / "media" / "source" / "ui"

COURT_CARD_NAMES = {
    "Паж Кубков 1.png": "cups-page",
    "Рыцарь кубков 1.png": "cups-knight",
    "Королева кубков 1.png": "cups-queen",
    "король кубков 1.png": "cups-king",
    "Паж жезлов 1.png": "wands-page",
    "рыцарь жезлов 1.png": "wands-knight",
    "королева жезлов 1.png": "wands-queen",
    "Король жезлов_ 1.png": "wands-king",
    "Паж_мечей 1.png": "swords-page",
    "рыцарьмечей 1.png": "swords-knight",
    "королевамечей 1.png": "swords-queen",
    "король мечей 1.png": "swords-king",
    "паж_монет 1.png": "pentacles-page",
    "рыцарь монет 1.png": "pentacles-knight",
    "королева монет 1.png": "pentacles-queen",
    "король монет 1.png": "pentacles-king",
}

MAJOR_CARD_NAMES = {
    "fool": "шут.png",
    "magician": "маг.png",
    "high-priestess": "жрица.png",
    "empress": "императрица.png",
    "emperor": "император.png",
    "hierophant": "иерофант.png",
    "lovers": "влюбленные.png",
    "chariot": "колесница.png",
    "strength": "сила.png",
    "hermit": "отшельник.png",
    "wheel-of-fortune": "колесо_фортуны.png",
    "justice": "справедливаость.png",
    "hanged-man": "повешенный.png",
    "death": "смерть.png",
    "temperance": "умеренность.png",
    "devil": "дьявол.png",
    "tower": "башня.png",
    "star": "звезда.png",
    "moon": "луна.png",
    "sun": "солнце.png",
    "judgement": "суд.png",
    "world": "мир.png",
}

TARGET_SIZE = (1100, 1885)
EXPECTED_CARD_RATIO = TARGET_SIZE[0] / TARGET_SIZE[1]


def prepare_cards() -> None:
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    CARD_DIR.mkdir(parents=True, exist_ok=True)

    for source_name, slug in COURT_CARD_NAMES.items():
        prepare_card(ARC_DIR, source_name, slug)
    for slug, source_name in MAJOR_CARD_NAMES.items():
        prepare_card(HIGH_ARC_DIR, source_name, slug)


def source_path(directory: Path, source_name: str) -> Path:
    """Find a source even when macOS stores a Cyrillic filename in NFD form."""
    expected = unicodedata.normalize("NFC", source_name)
    matches = [
        path
        for path in directory.iterdir()
        if path.is_file() and unicodedata.normalize("NFC", path.name) == expected
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one source named {source_name!r}, found {len(matches)}")
    return matches[0]


def validate_card_dimensions(source: Path, size: tuple[int, int]) -> None:
    width, height = size
    ratio = width / height
    if not (1640 <= width <= 1670 and 2815 <= height <= 2855):
        raise ValueError(f"Unexpected card dimensions for {source.name}: {size}")
    if abs(ratio - EXPECTED_CARD_RATIO) > 0.005:
        raise ValueError(f"Unexpected card aspect ratio for {source.name}: {ratio:.5f}")


def prepare_card(source_directory: Path, source_name: str, slug: str) -> None:
    source = source_path(source_directory, source_name)
    copied_png = SOURCE_DIR / f"{slug}.png"
    shutil.copy2(source, copied_png)
    with Image.open(source) as image:
        validate_card_dimensions(source, image.size)
        resized = ImageOps.fit(
            image.convert("RGB"),
            TARGET_SIZE,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        resized.save(CARD_DIR / f"{slug}.webp", "WEBP", quality=88, method=6)


def prepare_ui_assets() -> None:
    UI_DIR.mkdir(parents=True, exist_ok=True)
    start_export = ROOT / "figma-export" / "1.png"
    card_back_source = ROOT / "figma-export" / "попка 1.png"

    with Image.open(start_export) as image:
        if image.size != (1440, 750):
            raise ValueError(f"Unexpected start export dimensions: {image.size}")
        image.crop((575, 265, 825, 515)).convert("RGB").save(
            UI_DIR / "paper.webp", "WEBP", quality=84, method=6
        )

    with Image.open(card_back_source) as image:
        if image.size != (1654, 2835):
            raise ValueError(f"Unexpected card-back dimensions: {image.size}")
        image.convert("RGB").resize(TARGET_SIZE, Image.Resampling.LANCZOS).save(
            UI_DIR / "card-back.webp", "WEBP", quality=88, method=6
        )

    prepare_start_illustration("start-library.png", (400, 450))
    prepare_start_illustration("start-reading.png", (415, 475))


def prepare_start_illustration(filename: str, size: tuple[int, int]) -> None:
    with Image.open(UI_SOURCE_DIR / filename) as image:
        rgba = image.convert("RGBA")
        if "A" not in rgba.getbands():
            raise ValueError(f"UI source must have an alpha channel: {filename}")
        fitted = ImageOps.contain(rgba, size, Image.Resampling.LANCZOS)
        output = Image.new("RGBA", size)
        offset = ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2)
        output.alpha_composite(fitted, offset)
        output.save(UI_DIR / filename)


def main() -> None:
    prepare_cards()
    prepare_ui_assets()


if __name__ == "__main__":
    main()
