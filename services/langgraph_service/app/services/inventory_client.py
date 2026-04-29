from __future__ import annotations

from typing import Any

import httpx


class InventoryClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    async def get_user_inventory(self, user_id: int) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self.base_url}/api/inventory/{user_id}/")
            response.raise_for_status()
            return response.json()
