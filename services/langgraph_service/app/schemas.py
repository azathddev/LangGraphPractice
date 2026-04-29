from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: int
    prompt: str
    diet_constraints: list[str] = Field(default_factory=list)


class Recipe(BaseModel):
    title: str
    ingredients: list[str]
    missing_ingredients: list[str]
    relevance_score: float
    difficulty: str
    steps: list[str]


class QualityMetricsOut(BaseModel):
    count: int
    average_relevance: float
    diversity_score: float
    inventory_error: bool


class EventOut(BaseModel):
    event: str
    node: str
    status: str
    details: str


class ChatResponse(BaseModel):
    final_plan: str
    route_reason: str
    is_sparse: bool
    candidate_recipes: list[Recipe]
    supplemented_recipes: list[Recipe]
    quality_metrics: QualityMetricsOut
    events: list[EventOut]
