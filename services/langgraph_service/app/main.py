from __future__ import annotations

import json
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.graph import build_graph
from app.schemas import ChatRequest, ChatResponse

settings = get_settings()
graph = build_graph(settings)

app = FastAPI(title="LangGraph Meal Planner", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    result = await graph.ainvoke(
        {
            "user_id": payload.user_id,
            "user_prompt": payload.prompt,
            "diet_constraints": payload.diet_constraints,
            "events": [],
        }
    )
    return ChatResponse(
        final_plan=result.get("final_plan", ""),
        route_reason=result.get("route_reason", "enoughOptions"),
        is_sparse=result.get("is_sparse", False),
        candidate_recipes=result.get("candidate_recipes", []),
        supplemented_recipes=result.get("supplemented_recipes", []),
        quality_metrics=result.get("quality_metrics", {"count": 0, "average_relevance": 0, "diversity_score": 0, "inventory_error": False}),
        events=result.get("events", []),
    )


async def _sse_from_events(events: list[dict]) -> AsyncGenerator[bytes, None]:
    for event in events:
        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n".encode("utf-8")
    yield b"event: end\ndata: {}\n\n"


@app.post("/chat/stream")
async def chat_stream(payload: ChatRequest) -> StreamingResponse:
    result = await graph.ainvoke(
        {
            "user_id": payload.user_id,
            "user_prompt": payload.prompt,
            "diet_constraints": payload.diet_constraints,
            "events": [],
        }
    )
    response = {"event": "final_plan", "node": "FinalResponse", "status": "completed", "details": result.get("final_plan", "")}
    events = [*result.get("events", []), response]
    return StreamingResponse(_sse_from_events(events), media_type="text/event-stream")


@app.get("/chat/stream")
async def chat_stream_get(
    user_id: int = Query(...),
    prompt: str = Query(...),
    diet_constraints: str = Query(default=""),
) -> StreamingResponse:
    constraints = [item.strip() for item in diet_constraints.split(",") if item.strip()]
    result = await graph.ainvoke(
        {
            "user_id": user_id,
            "user_prompt": prompt,
            "diet_constraints": constraints,
            "events": [],
        }
    )
    response = {"event": "final_plan", "node": "FinalResponse", "status": "completed", "details": result.get("final_plan", "")}
    events = [*result.get("events", []), response]
    return StreamingResponse(_sse_from_events(events), media_type="text/event-stream")
