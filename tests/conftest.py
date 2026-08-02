from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import DATA_FILE, app
from app.models import Card
from app.services.cards import load_deck


@pytest.fixture(scope="session")
def deck() -> list[Card]:
    import asyncio

    return asyncio.run(load_deck(DATA_FILE))


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as test_client:
            yield test_client
