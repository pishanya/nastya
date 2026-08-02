from collections.abc import Sequence

from app.models import Card
from app.services.cards import choose_random_card


def first_card(cards: Sequence[Card]) -> Card:
    return cards[0]


def test_random_choice_returns_a_card_from_deck(deck: list[Card]) -> None:
    selected = choose_random_card(deck, chooser=first_card)
    assert selected == deck[0]


def test_random_choice_excludes_previous_card(deck: list[Card]) -> None:
    selected = choose_random_card(deck, exclude_id=deck[0].id, chooser=first_card)
    assert selected != deck[0]
    assert selected == deck[1]
