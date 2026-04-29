from __future__ import annotations

from typing import Literal, TypedDict


NodeStatus = Literal["queued", "running", "completed", "failed"]


class NodeEvent(TypedDict):
    event: Literal[
        "run_started",
        "node_started",
        "node_completed",
        "route_decision",
        "run_completed",
        "run_failed",
    ]
    node: str
    status: NodeStatus
    details: str
