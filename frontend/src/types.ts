export type NodeStatus = "queued" | "running" | "completed" | "failed";

export interface NodeEvent {
  event: string;
  node: string;
  status: NodeStatus;
  details: string;
}

export interface Recipe {
  title: string;
  ingredients: string[];
  missing_ingredients: string[];
  relevance_score: number;
  difficulty: string;
  steps: string[];
}

export interface ChatResponse {
  final_plan: string;
  route_reason: string;
  is_sparse: boolean;
  candidate_recipes: Recipe[];
  supplemented_recipes: Recipe[];
  quality_metrics: {
    count: number;
    average_relevance: number;
    diversity_score: number;
    inventory_error: boolean;
  };
  events: NodeEvent[];
}
