import asyncio

from app.graph import make_quality_gate, route_after_quality_gate


class DummySettings:
    sparse_min_recipes = 3
    sparse_relevance_threshold = 0.65


def test_quality_gate_sparse():
    gate = make_quality_gate(DummySettings())
    state = asyncio.run(
        gate(
            {
                "quality_metrics": {
                    "count": 1,
                    "average_relevance": 0.55,
                    "diversity_score": 0.2,
                    "inventory_error": False,
                }
            }
        )
    )
    assert state["is_sparse"] is True
    assert route_after_quality_gate(state) == "supplement"


def test_quality_gate_enough():
    gate = make_quality_gate(DummySettings())
    state = asyncio.run(
        gate(
            {
                "quality_metrics": {
                    "count": 4,
                    "average_relevance": 0.8,
                    "diversity_score": 0.7,
                    "inventory_error": False,
                }
            }
        )
    )
    assert state["is_sparse"] is False
    assert route_after_quality_gate(state) == "final"
