from __future__ import annotations

from typing import Any, TypedDict

from app.types import NodeEvent


class RecipeCandidate(TypedDict):
    title: str
    ingredients: list[str]
    missing_ingredients: list[str]
    relevance_score: float
    difficulty: str
    steps: list[str]


class QualityMetrics(TypedDict):
    count: int
    average_relevance: float
    diversity_score: float
    inventory_error: bool


class GraphState(TypedDict, total=False):
    user_id: int
    user_prompt: str
    diet_constraints: list[str]
    user_inventory: list[str]
    candidate_recipes: list[RecipeCandidate]
    supplemented_recipes: list[RecipeCandidate]
    quality_metrics: QualityMetrics
    is_sparse: bool
    route_reason: str
    final_plan: str
    events: list[NodeEvent]
    error: str
    metadata: dict[str, Any]
