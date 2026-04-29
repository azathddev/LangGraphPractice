import { FormEvent, useMemo, useState } from "react";
import { ChatResponse, NodeEvent, Recipe } from "./types";

const API_BASE = import.meta.env.VITE_LANGGRAPH_BASE_URL ?? "http://localhost:8080";

interface Message {
  role: "user" | "assistant";
  text: string;
}

const NODE_ORDER = [
  "StartUserPrompt",
  "StorageAnalysisAgent",
  "RecipeAnalysisAgent",
  "QualityGate",
  "SupplementProductRecipeAgent",
  "FinalResponse",
];

export function App() {
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [events, setEvents] = useState<NodeEvent[]>([]);
  const [response, setResponse] = useState<ChatResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const eventByNode = useMemo(() => {
    const map = new Map<string, NodeEvent>();
    events.forEach((event) => map.set(event.node, event));
    return map;
  }, [events]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!prompt.trim()) return;
    setLoading(true);
    setEvents([]);
    setResponse(null);
    const userMessage = { role: "user" as const, text: prompt };
    setMessages((prev) => [...prev, userMessage]);
    try {
      const url = new URL(`${API_BASE}/chat/stream`);
      url.searchParams.set("user_id", "1");
      url.searchParams.set("prompt", prompt);
      const source = new EventSource(url.toString());
      source.onmessage = (event) => {
        const parsed = JSON.parse(event.data) as NodeEvent;
        setEvents((prev) => [...prev, parsed]);
        if (parsed.event === "final_plan") {
          setMessages((prev) => [...prev, { role: "assistant", text: parsed.details }]);
          source.close();
        }
      };
      source.onerror = () => source.close();

      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: 1, prompt, diet_constraints: [] }),
      });
      const data: ChatResponse = await res.json();
      setResponse(data);
      setPrompt("");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <header className="header">
        <h1>Meal Multi-Agent Chat</h1>
        <p>Чат с мультиагентом + живой процесс выполнения узлов</p>
      </header>

      <main className="grid">
        <section className="panel chat">
          <div className="messages">
            {messages.map((msg, index) => (
              <div key={`${msg.role}-${index}`} className={`message ${msg.role}`}>
                {msg.text}
              </div>
            ))}
            {loading && <div className="message assistant skeleton">Агент готовит ответ...</div>}
          </div>
          <form onSubmit={onSubmit} className="composer">
            <input
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Что можно приготовить сегодня?"
            />
            <button type="submit" disabled={loading}>
              {loading ? "Выполняется..." : "Отправить"}
            </button>
          </form>
        </section>

        <section className="panel process">
          <h2>Процесс выполнения</h2>
          <ul>
            {NODE_ORDER.map((node) => {
              const event = eventByNode.get(node);
              const status = event?.status ?? "queued";
              return (
                <li key={node} className={`status ${status}`}>
                  <span>{node}</span>
                  <small>{event?.details ?? "Ожидание"}</small>
                </li>
              );
            })}
          </ul>
        </section>

        <section className="panel recipes">
          <h2>Рецепты сейчас</h2>
          <RecipeList recipes={response?.candidate_recipes ?? []} />
        </section>

        <section className="panel recipes">
          <h2>С докупкой 1-3 продукта</h2>
          <RecipeList recipes={response?.supplemented_recipes ?? []} />
        </section>
      </main>
    </div>
  );
}

function RecipeList({ recipes }: { recipes: Recipe[] }) {
  if (!recipes.length) return <p className="hint">Пока пусто</p>;
  return (
    <div className="recipe-grid">
      {recipes.slice(0, 3).map((recipe) => (
        <article className="recipe-card" key={recipe.title}>
          <h3>{recipe.title}</h3>
          <p>Score: {recipe.relevance_score}</p>
          <p>Сложность: {recipe.difficulty}</p>
          {recipe.missing_ingredients.length > 0 && (
            <p>Докупить: {recipe.missing_ingredients.join(", ")}</p>
          )}
        </article>
      ))}
    </div>
  );
}
