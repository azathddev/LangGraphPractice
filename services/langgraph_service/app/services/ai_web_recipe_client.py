from __future__ import annotations

import json
import re
from typing import Any

import httpx


class AIWebRecipeClient:
    def __init__(self, *, base_url: str, api_key: str, model: str, timeout_seconds: float = 45.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _difficulty(ingredient_count: int) -> str:
        if ingredient_count <= 5:
            return "easy"
        if ingredient_count <= 9:
            return "medium"
        return "hard"

    @staticmethod
    def _extract_json(text: str) -> list[dict[str, Any]]:
        stripped = text.strip()
        if stripped.startswith("```"):
            stripped = stripped.strip("`")
            if "\n" in stripped:
                stripped = stripped.split("\n", 1)[1]
            if stripped.endswith("```"):
                stripped = stripped[:-3].strip()
        try:
            data = json.loads(stripped)
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and isinstance(data.get("recipes"), list):
                return data["recipes"]
        except json.JSONDecodeError:
            pass

        # Fallback: try to extract first JSON array from free-form text.
        match = re.search(r"\[[\s\S]*\]", stripped)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []

    @staticmethod
    def _normalize_item(item: dict[str, Any], inventory: set[str]) -> dict[str, Any] | None:
        title = str(item.get("title", "")).strip()
        ingredients = [str(v).strip().lower() for v in item.get("ingredients", []) if str(v).strip()]
        steps = [str(v).strip() for v in item.get("steps", []) if str(v).strip()]
        if not title or not ingredients:
            return None
        missing = [ing for ing in ingredients if ing not in inventory]
        matched = len(ingredients) - len(missing)
        score = round(matched / max(1, len(ingredients)), 2)
        return {
            "title": title,
            "ingredients": ingredients,
            "missing_ingredients": missing,
            "relevance_score": score,
            "difficulty": str(item.get("difficulty") or AIWebRecipeClient._difficulty(len(ingredients))),
            "steps": steps or ["Откройте источник рецепта для детальной инструкции."],
        }

    async def _complete(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a recipe search assistant. Use internet search/browsing capability if your model provider supports it. "
                        "Return strict JSON only."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if content.strip().startswith("{"):
            obj = json.loads(content)
            recipes = obj.get("recipes", [])
            return json.dumps(recipes, ensure_ascii=False)
        return content

    async def search_by_inventory(self, inventory: list[str], user_prompt: str, limit: int = 8) -> list[dict]:
        inv = {item.strip().lower() for item in inventory if item.strip()}
        if not inv:
            return []
        prompt = (
            f"Find {limit} realistic recipes from internet sources for this request: {user_prompt}. "
            f"Available ingredients: {', '.join(sorted(inv))}. "
            "Return JSON object with key 'recipes'. Each recipe: "
            "title (string), ingredients (string[]), steps (string[]), difficulty (easy|medium|hard)."
        )
        raw = await self._complete(prompt)
        items = self._extract_json(raw)
        normalized = [self._normalize_item(item, inv) for item in items]
        recipes = [item for item in normalized if item]
        recipes.sort(key=lambda item: item["relevance_score"], reverse=True)
        return recipes[:limit]

    async def suggest_with_supplements(
        self, inventory: list[str], user_prompt: str, limit_missing: int = 3, limit: int = 8
    ) -> list[dict]:
        recipes = await self.search_by_inventory(inventory, user_prompt=user_prompt, limit=limit * 2)
        filtered = [item for item in recipes if len(item["missing_ingredients"]) <= limit_missing]
        filtered.sort(key=lambda item: (len(item["missing_ingredients"]), -item["relevance_score"]))
        return filtered[:limit]
