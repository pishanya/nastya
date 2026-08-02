"""Synchronize the authored card descriptions into ``app/data/cards.json``.

This is a development-only helper. It deliberately fails rather than guessing when
the source text and the deck no longer describe the same set of cards.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION_FILE = ROOT / "description.txt"
CARDS_FILE = ROOT / "app" / "data" / "cards.json"
EXPECTED_CARD_COUNT = 38

PREDICTION_HEADER = re.compile(r"^\s*Для предсказания:\s*$", re.MULTILINE)
GALLERY_HEADER = re.compile(r"^\s*Для галереи:\s*$", re.MULTILINE)
ADVICE_HEADER = re.compile(r"^\s*Совет карты:\s*(.*)$", re.MULTILINE)
BLOCK_HEADER = re.compile(
    r"^\s*(?P<name>.+?)\s*\n\s*Для предсказания:\s*$", re.MULTILINE
)


@dataclass(frozen=True)
class DescriptionBlock:
    """One authored description block, normalized only for whitespace."""

    name: str
    short_description: str
    full_description: str


def normalize_name(name: str) -> str:
    """Make only the documented name variations equivalent."""
    normalized = unicodedata.normalize("NFC", name).casefold().replace("ё", "е")
    return " ".join(normalized.split())


NAME_ALIASES = {
    normalize_name("Жрица"): normalize_name("Верховная Жрица"),
    normalize_name("Справедливость"): normalize_name("Правосудие"),
}


def normalized_paragraphs(value: str) -> list[str]:
    paragraphs = re.split(r"\n\s*\n", value.strip())
    return [" ".join(paragraph.split()) for paragraph in paragraphs if paragraph.strip()]


def normalized_text(value: str) -> str:
    paragraphs = normalized_paragraphs(value)
    if not paragraphs:
        raise ValueError("A description section must not be empty")
    return "\n\n".join(paragraphs)


def parse_description_blocks(text: str) -> list[DescriptionBlock]:
    """Parse and validate all 38 blocks in the author-provided text file."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    headers = list(BLOCK_HEADER.finditer(text))
    if len(headers) != EXPECTED_CARD_COUNT:
        raise ValueError(f"Expected {EXPECTED_CARD_COUNT} description blocks, found {len(headers)}")

    for label, pattern in (
        ("prediction", PREDICTION_HEADER),
        ("gallery", GALLERY_HEADER),
        ("advice", ADVICE_HEADER),
    ):
        count = len(pattern.findall(text))
        if count != EXPECTED_CARD_COUNT:
            raise ValueError(f"Expected {EXPECTED_CARD_COUNT} {label} sections, found {count}")

    blocks: list[DescriptionBlock] = []
    for index, header in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(text)
        contents = text[header.end() : end]
        gallery = GALLERY_HEADER.search(contents)
        advice = ADVICE_HEADER.search(contents)
        if gallery is None or advice is None or gallery.start() > advice.start():
            raise ValueError(f"Malformed description block for {header.group('name').strip()!r}")

        short_description = normalized_text(contents[: gallery.start()])
        gallery_and_bird = normalized_paragraphs(contents[gallery.end() : advice.start()])
        if len(gallery_and_bird) == 1:
            # A few source blocks omit the blank separator, but retain the two
            # authored paragraphs on separate lines.
            gallery_text = contents[gallery.end() : advice.start()]
            lines = [" ".join(line.split()) for line in gallery_text.splitlines()]
            gallery_and_bird = [line for line in lines if line]
        if len(gallery_and_bird) != 2:
            raise ValueError(
                f"Expected gallery text and one bird paragraph for {header.group('name').strip()!r}"
            )
        advice_text = normalized_text(f"{advice.group(1)}\n{contents[advice.end() :]}")
        full_description = "\n\n".join(
            [*gallery_and_bird, f"Совет карты: {advice_text}"]
        )
        blocks.append(
            DescriptionBlock(
                name=" ".join(header.group("name").split()),
                short_description=short_description,
                full_description=full_description,
            )
        )
    return blocks


def synchronize_descriptions(
    cards: list[dict[str, Any]], blocks: list[DescriptionBlock]
) -> list[dict[str, Any]]:
    """Return the deck with one and only one authored text assigned to each card."""
    if len(cards) != EXPECTED_CARD_COUNT:
        raise ValueError(f"Expected {EXPECTED_CARD_COUNT} cards, found {len(cards)}")
    if len(blocks) != EXPECTED_CARD_COUNT:
        raise ValueError(f"Expected {EXPECTED_CARD_COUNT} description blocks, found {len(blocks)}")

    cards_by_name: dict[str, dict[str, Any]] = {}
    for deck_card in cards:
        card_name = normalize_name(str(deck_card["name"]))
        if card_name in cards_by_name:
            raise ValueError(f"Duplicate card name in deck: {deck_card['name']!r}")
        cards_by_name[card_name] = deck_card

    used_cards: set[str] = set()
    for block in blocks:
        source_name = normalize_name(block.name)
        card_name = NAME_ALIASES.get(source_name, source_name)
        card = cards_by_name.get(card_name)
        if card is None:
            raise ValueError(f"Unknown card in description.txt: {block.name!r}")
        card_id = str(card["id"])
        if card_id in used_cards:
            raise ValueError(f"Duplicate description for card: {card['name']!r}")
        card["short_description"] = block.short_description
        card["full_description"] = block.full_description
        used_cards.add(card_id)

    missing = [card["name"] for card in cards if str(card["id"]) not in used_cards]
    if missing:
        raise ValueError(f"Cards without a description block: {', '.join(missing)}")
    return cards


def main() -> None:
    blocks = parse_description_blocks(DESCRIPTION_FILE.read_text(encoding="utf-8"))
    payload = json.loads(CARDS_FILE.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or not all(isinstance(card, dict) for card in payload):
        raise ValueError("cards.json must contain a list of card objects")
    synchronized = synchronize_descriptions(payload, blocks)
    CARDS_FILE.write_text(
        json.dumps(synchronized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Synchronized {len(synchronized)} authored card descriptions.")


if __name__ == "__main__":
    main()
