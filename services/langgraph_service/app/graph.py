from __future__ import annotations

from statistics import mean
from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.config import Settings
from app.services.ai_web_recipe_client import AIWebRecipeClient
from app.services.inventory_client import InventoryClient
from app.services.recipe_catalog import match_recipes, suggest_with_supplements
from app.state import GraphState


def _event(state: GraphState, event: str, node: str, status: str, details: str) -> list[dict]:
    events = list(state.get("events", []))
    events.append({"event": event, "node": node, "status": status, "details": details})
    return events


async def start_user_prompt(state: GraphState) -> GraphState:
    return {
        **state,
        "events": _event(state, "run_started", "StartUserPrompt", "running", "Run initialized"),
    }


def make_storage_agent(settings: Settings):
    client = InventoryClient(settings.django_base_url)

    async def storage_analysis_agent(state: GraphState) -> GraphState:
        events = _event(state, "node_started", "StorageAnalysisAgent", "running", "Fetching inventory")
        try:
            payload = await client.get_user_inventory(state["user_id"])
            inventory = [value.lower().strip() for value in payload.get("inventory", [])]
            return {
                **state,
                "user_inventory": inventory,
                "events": _event(
                    {**state, "events": events},
                    "node_completed",
                    "StorageAnalysisAgent",
                    "completed",
                    f"Loaded {len(inventory)} ingredients",
                ),
            }
        except Exception:
            return {
                **state,
                "user_inventory": [],
                "quality_metrics": {
                    "count": 0,
                    "average_relevance": 0.0,
                    "diversity_score": 0.0,
                    "inventory_error": True,
                },
                "events": _event(
                    {**state, "events": events},
                    "node_completed",
                    "StorageAnalysisAgent",
                    "failed",
                    "Could not load inventory from Django API",
                ),
            }

    return storage_analysis_agent


def make_recipe_agent(settings: Settings):
    ai_client = AIWebRecipeClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model_recipes,
        timeout_seconds=settings.llm_request_timeout_seconds,
    )

    async def recipe_analysis_agent(state: GraphState) -> GraphState:
        events = _event(state, "node_started", "RecipeAnalysisAgent", "running", "Searching recipes via AI web model")
        used_fallback = False
        fallback_reason = ""
        try:
            recipes = await ai_client.search_by_inventory(
                state.get("user_inventory", []), user_prompt=state.get("user_prompt", ""), limit=8
            )
            metadata = dict(state.get("metadata", {}))
            metadata["ai_candidate_recipes"] = recipes
            if not recipes:
                recipes = match_recipes(
                    state.get("user_inventory", []),
                    user_prompt=state.get("user_prompt", ""),
                )
                used_fallback = True
                fallback_reason = "AI returned no parsable recipes"
                metadata["ai_recipe_error"] = fallback_reason
        except Exception as exc:
            recipes = match_recipes(
                state.get("user_inventory", []),
                user_prompt=state.get("user_prompt", ""),
            )
            used_fallback = True
            fallback_reason = f"AI request failed: {exc.__class__.__name__}"
            metadata = dict(state.get("metadata", {}))
            metadata["ai_recipe_error"] = fallback_reason

        avg = round(mean([r["relevance_score"] for r in recipes]), 2) if recipes else 0.0
        diversity = len({recipe["difficulty"] for recipe in recipes}) / 3 if recipes else 0.0
        metrics = {
            "count": len(recipes),
            "average_relevance": avg,
            "diversity_score": round(diversity, 2),
            "inventory_error": state.get("quality_metrics", {}).get("inventory_error", False),
        }
        source = "fallback catalog" if used_fallback else "internet API"
        details = f"Found {len(recipes)} candidate recipes from {source}"
        if fallback_reason:
            details += f" ({fallback_reason})"
        return {
            **state,
            "candidate_recipes": recipes,
            "quality_metrics": metrics,
            "metadata": metadata,
            "events": _event(
                {**state, "events": events},
                "node_completed",
                "RecipeAnalysisAgent",
                "completed",
                details,
            ),
        }

    return recipe_analysis_agent


def make_quality_gate(settings: Settings):
    async def quality_gate(state: GraphState) -> GraphState:
        metrics = state["quality_metrics"]
        sparse = (
            metrics["count"] < settings.sparse_min_recipes
            or metrics["average_relevance"] < settings.sparse_relevance_threshold
            or metrics["diversity_score"] < 0.34
        )
        route_reason = "sparseResult" if sparse else "enoughOptions"
        return {
            **state,
            "is_sparse": sparse,
            "route_reason": route_reason,
            "events": _event(
                state,
                "route_decision",
                "QualityGate",
                "completed",
                f"Route selected: {route_reason}",
            ),
        }

    return quality_gate


def make_supplement_agent(settings: Settings):
    ai_client = AIWebRecipeClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model_supplement,
        timeout_seconds=settings.llm_request_timeout_seconds,
    )

    async def supplement_product_recipe_agent(state: GraphState) -> GraphState:
        events = _event(
            state,
            "node_started",
            "SupplementProductRecipeAgent",
            "running",
            "Searching supplemented recipes via AI web model",
        )
        used_fallback = False
        fallback_reason = ""
        metadata = dict(state.get("metadata", {}))
        ai_recipe_error = metadata.get("ai_recipe_error")
        ai_candidates = metadata.get("ai_candidate_recipes", [])
        if ai_recipe_error and not ai_candidates:
            supplemented = suggest_with_supplements(
                state.get("user_inventory", []),
                user_prompt=state.get("user_prompt", ""),
                limit_missing=3,
            )
            used_fallback = True
            fallback_reason = f"Skipped second AI call ({ai_recipe_error})"
        else:
            try:
                supplemented = await ai_client.suggest_with_supplements(
                    state.get("user_inventory", []),
                    user_prompt=state.get("user_prompt", ""),
                    limit_missing=3,
                )
                if not supplemented:
                    supplemented = suggest_with_supplements(
                        state.get("user_inventory", []),
                        user_prompt=state.get("user_prompt", ""),
                        limit_missing=3,
                    )
                    used_fallback = True
                    fallback_reason = "AI returned no parsable recipes"
            except Exception as exc:
                supplemented = suggest_with_supplements(
                    state.get("user_inventory", []),
                    user_prompt=state.get("user_prompt", ""),
                    limit_missing=3,
                )
                used_fallback = True
                fallback_reason = f"AI request failed: {exc.__class__.__name__}"
        existing_titles = {item["title"] for item in state.get("candidate_recipes", [])}
        supplemented = [item for item in supplemented if item["title"] not in existing_titles]
        source = "fallback catalog" if used_fallback else "internet API"
        details = f"Prepared {len(supplemented)} supplemented recipes from {source}"
        if fallback_reason:
            details += f" ({fallback_reason})"
        return {
            **state,
            "supplemented_recipes": supplemented,
            "events": _event(
                {**state, "events": events},
                "node_completed",
                "SupplementProductRecipeAgent",
                "completed",
                details,
            ),
        }

    return supplement_product_recipe_agent


async def final_response(state: GraphState) -> GraphState:
    now_recipes = state.get("candidate_recipes", [])[:3]
    now_titles = {recipe["title"] for recipe in now_recipes}
    supplement = [recipe for recipe in state.get("supplemented_recipes", []) if recipe["title"] not in now_titles][:3]
    now_lines = [f"- {recipe['title']}" for recipe in now_recipes] or ["- Нет подходящих блюд без докупки."]
    supplement_lines = [f"- {recipe['title']}: докупить {', '.join(recipe['missing_ingredients'])}" for recipe in supplement]
    if not supplement_lines:
        supplement_lines = ["- Дополнительные рецепты с докупкой не требуются."]
    text = "Можно приготовить сейчас:\n" + "\n".join(now_lines)
    if state.get("is_sparse"):
        text += "\n\nЕсли докупить 1-3 продукта:\n" + "\n".join(supplement_lines)
    return {
        **state,
        "final_plan": text,
        "events": _event(
            state,
            "run_completed",
            "FinalResponse",
            "completed",
            "Final response generated",
        ),
    }


def route_after_quality_gate(state: GraphState) -> Literal["supplement", "final"]:
    return "supplement" if state.get("is_sparse") else "final"


def build_graph(settings: Settings):
    graph = StateGraph(GraphState)
    graph.add_node("start", start_user_prompt)
    graph.add_node("storage", make_storage_agent(settings))
    graph.add_node("recipes", make_recipe_agent(settings))
    graph.add_node("quality", make_quality_gate(settings))
    graph.add_node("supplement", make_supplement_agent(settings))
    graph.add_node("final", final_response)

    graph.add_edge(START, "start")
    graph.add_edge("start", "storage")
    graph.add_edge("storage", "recipes")
    graph.add_edge("recipes", "quality")
    graph.add_conditional_edges(
        "quality",
        route_after_quality_gate,
        {"supplement": "supplement", "final": "final"},
    )
    graph.add_edge("supplement", "final")
    graph.add_edge("final", END)
    return graph.compile()
