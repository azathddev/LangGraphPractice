import asyncio

from app.graph import build_graph
from app.services.ai_web_recipe_client import AIWebRecipeClient
from app.services.inventory_client import InventoryClient


class DummySettings:
    django_base_url = "http://django:8000"
    llm_base_url = "https://llm.example/v1"
    llm_api_key = "test-key"
    llm_model_recipes = "model-a"
    llm_model_supplement = "model-b"
    sparse_min_recipes = 3
    sparse_relevance_threshold = 0.65


def test_e2e_user_gets_final_plan_with_events(monkeypatch):
    async def fake_inventory(self, user_id):
        return {"user_id": user_id, "inventory": ["eggs", "tomato", "salt", "oil", "pasta", "cheese"]}

    async def fake_search(self, inventory, user_prompt="", limit=10, limit_missing=3):
        return [
            {
                "title": "Internet Omelette",
                "ingredients": ["eggs", "tomato", "salt", "oil"],
                "missing_ingredients": [],
                "relevance_score": 1.0,
                "difficulty": "easy",
                "steps": ["Mix", "Cook"],
            }
        ]

    monkeypatch.setattr(InventoryClient, "get_user_inventory", fake_inventory)
    monkeypatch.setattr(AIWebRecipeClient, "search_by_inventory", fake_search)
    monkeypatch.setattr(AIWebRecipeClient, "suggest_with_supplements", fake_search)

    graph = build_graph(DummySettings())
    result = asyncio.run(
        graph.ainvoke(
            {
                "user_id": 1,
                "user_prompt": "хочу ужин",
                "diet_constraints": [],
                "events": [],
            }
        )
    )
    assert result["final_plan"]
    assert len(result["events"]) > 0
    assert "Можно приготовить сейчас" in result["final_plan"]
