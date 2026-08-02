from __future__ import annotations

from pathlib import PurePosixPath
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, RootModel, model_validator

Category = Literal["major", "court"]
Rank = Literal["page", "knight", "queen", "king"]
Suit = Literal["cups", "wands", "swords", "pentacles"]

RANKS: frozenset[str] = frozenset({"page", "knight", "queen", "king"})
SUITS: frozenset[str] = frozenset({"cups", "wands", "swords", "pentacles"})


class Card(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    slug: str
    name: str
    category: Category
    number: int | None
    rank: Rank | None
    suit: Suit | None
    short_description: str
    full_description: str
    image: str
    alt: str

    @model_validator(mode="after")
    def validate_category_fields(self) -> Self:
        if self.category == "major":
            if self.number is None or not 0 <= self.number <= 21:
                raise ValueError("major card number must be between 0 and 21")
            if self.rank is not None or self.suit is not None:
                raise ValueError("major card rank and suit must be null")
        else:
            if self.number is not None:
                raise ValueError("court card number must be null")
            if self.rank is None or self.suit is None:
                raise ValueError("court card rank and suit are required")

        path = PurePosixPath(self.image)
        unsafe = (
            path.is_absolute()
            or ".." in path.parts
            or "\\" in self.image
            or "://" in self.image
            or not self.image.endswith(".webp")
        )
        if unsafe:
            raise ValueError("image must be a safe relative WebP path")
        return self


class Deck(RootModel[list[Card]]):
    @model_validator(mode="after")
    def validate_complete_deck(self) -> Self:
        cards = self.root
        if len(cards) != 38:
            raise ValueError("deck must contain exactly 38 cards")

        ids = [card.id for card in cards]
        slugs = [card.slug for card in cards]
        if len(ids) != len(set(ids)):
            raise ValueError("card ids must be unique")
        if len(slugs) != len(set(slugs)):
            raise ValueError("card slugs must be unique")

        major_numbers = {card.number for card in cards if card.category == "major"}
        if major_numbers != set(range(22)):
            raise ValueError("major cards must contain every number from 0 to 21")

        court_combinations = {
            (card.rank, card.suit) for card in cards if card.category == "court"
        }
        expected = {(rank, suit) for rank in RANKS for suit in SUITS}
        if court_combinations != expected:
            raise ValueError("court cards must contain every rank and suit combination")
        return self
