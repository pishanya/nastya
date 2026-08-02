from __future__ import annotations

import json
import secrets
from collections.abc import Callable, Sequence
from pathlib import Path

import aiofiles
from pydantic import ValidationError

from app.models import Card, Deck


async def load_deck(path: Path) -> list[Card]:
    try:
        async with aiofiles.open(path, encoding="utf-8") as file:
            raw = await file.read()
        payload = json.loads(raw)
        return Deck.model_validate(payload).root
    except (OSError, json.JSONDecodeError, ValidationError) as error:
        raise RuntimeError(f"Unable to load a valid tarot deck from {path}: {error}") from error


def choose_random_card(
    cards: Sequence[Card],
    exclude_id: str | None = None,
    *,
    chooser: Callable[[Sequence[Card]], Card] = secrets.choice,
) -> Card:
    candidates = [card for card in cards if card.id != exclude_id]
    if not candidates:
        raise ValueError("No cards are available after applying the exclusion")
    return chooser(candidates)
