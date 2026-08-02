from pathlib import Path
from typing import Any, cast

import pytest
from httpx import AsyncClient


@pytest.mark.parametrize("path", ["/", "/library", "/reading"])
async def test_html_routes(client: AsyncClient, path: str) -> None:
    response = await client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<!doctype html>" in response.text.lower()


async def test_updated_page_copy(client: AsyncClient) -> None:
    index_response = await client.get("/")
    reading_response = await client.get("/reading")

    assert "Сразу гадать</h2>" in index_response.text
    assert "Сразу гадать!</h2>" not in index_response.text
    assert "Что напоет<br>птичка?" in reading_response.text
    assert (
        "Сформулируйте вопрос и вытяните карту. Отнеситесь к ней как к подсказке, "
        "а не как к указанию к действию."
    ) in reading_response.text


async def test_healthcheck(client: AsyncClient) -> None:
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"ready": True, "status": "ok", "cards": 38}


async def test_get_all_cards(client: AsyncClient) -> None:
    response = await client.get("/api/cards")
    assert response.status_code == 200
    cards = cast(list[dict[str, Any]], response.json())
    assert len(cards) == 38
    assert all(card["image"] == f"cards/{card['slug']}.webp" for card in cards)
    assert all(card["short_description"] and card["full_description"] for card in cards)


@pytest.mark.parametrize(("category", "expected"), [("major", 22), ("court", 16)])
async def test_filter_cards(client: AsyncClient, category: str, expected: int) -> None:
    response = await client.get("/api/cards", params={"category": category})
    assert response.status_code == 200
    cards = cast(list[dict[str, Any]], response.json())
    assert len(cards) == expected
    assert {card["category"] for card in cards} == {category}


async def test_random_endpoint(client: AsyncClient) -> None:
    response = await client.get("/api/cards/random")
    assert response.status_code == 200
    card = cast(dict[str, Any], response.json())
    assert "id" in card
    assert card["category"] in {"major", "court"}


async def test_random_endpoint_excludes_id(client: AsyncClient) -> None:
    first = await client.get("/api/cards/random")
    first_card = cast(dict[str, Any], first.json())
    second = await client.get("/api/cards/random", params={"exclude_id": first_card["id"]})
    assert second.status_code == 200
    second_card = cast(dict[str, Any], second.json())
    assert second_card["id"] != first_card["id"]


async def test_static_assets_and_webp_are_served(client: AsyncClient) -> None:
    for path, content_type in (
        ("/static/css/styles.css", "text/css"),
        ("/static/js/library.js", "text/javascript"),
        ("/static/js/reading.js", "text/javascript"),
        ("/media/cards/cups-page.webp", "image/webp"),
        ("/media/ui/card-back.webp", "image/webp"),
    ):
        response = await client.get(path)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(content_type)


async def test_major_arcana_webp_are_served(client: AsyncClient) -> None:
    cards_response = await client.get("/api/cards", params={"category": "major"})
    majors = cast(list[dict[str, Any]], cards_response.json())
    assert len(majors) == 22
    for card in majors:
        response = await client.get(f"/media/{card['image']}")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("image/webp")


def test_static_html_file_count_is_three() -> None:
    static_dir = Path("app/static")
    assert sorted(path.name for path in static_dir.glob("*.html")) == [
        "index.html",
        "library.html",
        "reading.html",
    ]
