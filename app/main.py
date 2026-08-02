from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal, cast

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import Card
from app.services.cards import choose_random_card, load_deck

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
DATA_FILE = APP_DIR / "data" / "cards.json"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    cards = await load_deck(DATA_FILE)
    app.state.cards = cards
    app.state.cards_by_id = {card.id: card for card in cards}
    app.state.cards_by_slug = {card.slug: card for card in cards}
    app.state.cards_by_category = {
        category: [card for card in cards if card.category == category]
        for category in ("major", "court")
    }
    yield


app = FastAPI(title="Тарошки", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")


def app_cards(request: Request) -> list[Card]:
    return cast(list[Card], request.app.state.cards)


@app.get("/api/health")
async def health(request: Request) -> dict[str, int | bool | str]:
    cards = app_cards(request)
    return {"ready": True, "status": "ok", "cards": len(cards)}


@app.get("/api/cards/random", response_model=Card)
async def random_card(request: Request, exclude_id: str | None = None) -> Card:
    cards = app_cards(request)
    if exclude_id is not None and exclude_id not in request.app.state.cards_by_id:
        raise HTTPException(status_code=404, detail="Excluded card was not found")
    return choose_random_card(cards, exclude_id)


@app.get("/api/cards", response_model=list[Card])
async def cards(
    request: Request,
    category: Annotated[Literal["major", "court"] | None, Query()] = None,
) -> list[Card]:
    if category is None:
        return app_cards(request)
    return cast(list[Card], request.app.state.cards_by_category[category])


async def html_page(filename: str) -> FileResponse:
    return FileResponse(STATIC_DIR / filename, media_type="text/html")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return await html_page("index.html")


@app.get("/library", include_in_schema=False)
async def library() -> FileResponse:
    return await html_page("library.html")


@app.get("/reading", include_in_schema=False)
async def reading() -> FileResponse:
    return await html_page("reading.html")
