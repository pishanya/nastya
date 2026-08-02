from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

import aiofiles
import pytest
from pydantic import ValidationError

from app.models import RANKS, SUITS, Card, Deck
from app.services.cards import load_deck
from scripts.sync_descriptions import (
    DESCRIPTION_FILE,
    NAME_ALIASES,
    normalize_name,
    parse_description_blocks,
    synchronize_descriptions,
)


def test_valid_deck(deck: list[Card]) -> None:
    validated = Deck.model_validate([card.model_dump() for card in deck])
    assert validated.root == deck


def test_deck_contains_exactly_38_records(deck: list[Card]) -> None:
    assert len(deck) == 38


def test_card_ids_are_unique(deck: list[Card]) -> None:
    ids = [card.id for card in deck]
    assert len(ids) == len(set(ids))


def test_card_slugs_are_unique(deck: list[Card]) -> None:
    slugs = [card.slug for card in deck]
    assert len(slugs) == len(set(slugs))


def test_major_numbers_are_complete(deck: list[Card]) -> None:
    numbers = {card.number for card in deck if card.category == "major"}
    assert numbers == set(range(22))


def test_court_ranks_and_suits_are_complete(deck: list[Card]) -> None:
    combinations = {
        (card.rank, card.suit) for card in deck if card.category == "court"
    }
    assert combinations == {(rank, suit) for rank in RANKS for suit in SUITS}


def test_category_fields_are_consistent(deck: list[Card]) -> None:
    for card in deck:
        if card.category == "major":
            assert card.number is not None
            assert card.rank is None
            assert card.suit is None
        else:
            assert card.number is None
            assert card.rank in RANKS
            assert card.suit in SUITS
        assert card.image == f"cards/{card.slug}.webp"


def test_image_paths_are_safe_and_relative(deck: list[Card]) -> None:
    for card in deck:
        path = PurePosixPath(card.image)
        assert not path.is_absolute()
        assert ".." not in path.parts
        assert "\\" not in card.image
        assert "://" not in card.image
        assert card.image.endswith(".webp")


def test_authored_descriptions_are_complete_and_not_temporary(deck: list[Card]) -> None:
    for card in deck:
        assert card.short_description.strip()
        assert card.full_description.strip()
        assert "Временная трактовка" not in card.short_description
        assert "Временное описание" not in card.full_description
        assert "\n\n" in card.full_description
        assert "Совет карты:" in card.full_description


def test_all_description_blocks_map_one_to_one_to_cards() -> None:
    blocks = parse_description_blocks(DESCRIPTION_FILE.read_text(encoding="utf-8"))
    payload = json.loads(Path("app/data/cards.json").read_text(encoding="utf-8"))
    synchronized = synchronize_descriptions(payload, blocks)

    mapped_names = {
        NAME_ALIASES.get(normalize_name(block.name), normalize_name(block.name))
        for block in blocks
    }
    assert len(blocks) == 38
    assert len(mapped_names) == 38
    assert mapped_names == {normalize_name(card["name"]) for card in synchronized}
    assert all(card["short_description"] and card["full_description"] for card in synchronized)


@pytest.mark.parametrize(
    "unsafe_path",
    ["/cards/card.webp", "../card.webp", "cards\\card.webp", "https://site/card.webp"],
)
def test_card_model_rejects_unsafe_image_path(deck: list[Card], unsafe_path: str) -> None:
    court = next(card for card in deck if card.category == "court")
    payload = court.model_dump()
    payload["image"] = unsafe_path
    with pytest.raises(ValidationError, match="safe relative WebP path"):
        Card.model_validate(payload)


def test_card_model_requires_an_image(deck: list[Card]) -> None:
    payload = deck[0].model_dump()
    payload["image"] = None
    with pytest.raises(ValidationError):
        Card.model_validate(payload)


async def test_corrupted_json_fails_with_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "cards.json"
    async with aiofiles.open(path, "w", encoding="utf-8") as file:
        await file.write("{not json")
    with pytest.raises(RuntimeError, match="Unable to load a valid tarot deck"):
        await load_deck(path)


async def test_invalid_structure_fails_with_clear_error(tmp_path: Path) -> None:
    path = tmp_path / "cards.json"
    async with aiofiles.open(path, "w", encoding="utf-8") as file:
        await file.write("[]")
    with pytest.raises(RuntimeError, match="deck must contain exactly 38 cards"):
        await load_deck(path)
