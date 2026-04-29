from __future__ import annotations

from dataclasses import dataclass


INGREDIENT_ALIASES = {
    "яйцо": "eggs",
    "яйца": "eggs",
    "томат": "tomato",
    "помидор": "tomato",
    "помидоры": "tomato",
    "соль": "salt",
    "масло": "oil",
    "сыр": "cheese",
    "макароны": "pasta",
    "паста": "pasta",
    "рис": "rice",
    "курица": "chicken",
    "лук": "onion",
    "картофель": "potato",
    "картошка": "potato",
    "морковь": "carrot",
    "сливочное масло": "butter",
}


def _normalize_inventory(inventory: list[str]) -> set[str]:
    normalized = set()
    for item in inventory:
        value = item.strip().lower()
        if not value:
            continue
        normalized.add(INGREDIENT_ALIASES.get(value, value))
    return normalized


def _normalize_prompt(prompt: str) -> list[str]:
    tokens = [token.strip(".,!?;:()[]{}\"' ").lower() for token in prompt.split()]
    normalized: list[str] = []
    for token in tokens:
        if not token:
            continue
        normalized.append(INGREDIENT_ALIASES.get(token, token))
    return normalized


@dataclass
class RecipeTemplate:
    title: str
    ingredients: list[str]
    difficulty: str
    steps: list[str]


CATALOG: list[RecipeTemplate] = [
    RecipeTemplate(
        title="Омлет с томатами",
        ingredients=["eggs", "tomato", "salt", "oil"],
        difficulty="easy",
        steps=["Взбить яйца", "Обжарить томаты", "Добавить яйца и довести до готовности"],
    ),
    RecipeTemplate(
        title="Паста с сыром",
        ingredients=["pasta", "cheese", "salt", "butter"],
        difficulty="easy",
        steps=["Отварить пасту", "Добавить масло и сыр", "Перемешать и подать"],
    ),
    RecipeTemplate(
        title="Курица с рисом",
        ingredients=["chicken", "rice", "salt", "onion", "oil"],
        difficulty="medium",
        steps=["Подготовить курицу", "Обжарить лук и курицу", "Добавить рис и довести до готовности"],
    ),
    RecipeTemplate(
        title="Овощное рагу",
        ingredients=["potato", "carrot", "onion", "tomato", "salt", "oil"],
        difficulty="medium",
        steps=["Нарезать овощи", "Обжарить лук", "Тушить овощи до мягкости"],
    ),
]


def match_recipes(inventory: list[str], user_prompt: str = "") -> list[dict]:
    inv = _normalize_inventory(inventory)
    prompt_tokens = set(_normalize_prompt(user_prompt))
    results: list[dict] = []
    for item in CATALOG:
        missing = [ingredient for ingredient in item.ingredients if ingredient not in inv]
        matched = len(item.ingredients) - len(missing)
        score = matched / len(item.ingredients)
        prompt_score = 0
        if prompt_tokens:
            title_tokens = set(_normalize_prompt(item.title))
            ingredient_tokens = set(item.ingredients)
            prompt_score = len(prompt_tokens & (title_tokens | ingredient_tokens))
        if score >= 0.5:
            results.append(
                {
                    "title": item.title,
                    "ingredients": item.ingredients,
                    "missing_ingredients": missing,
                    "relevance_score": round(score, 2),
                    "difficulty": item.difficulty,
                    "steps": item.steps,
                    "_prompt_score": prompt_score,
                }
            )
    ordered = sorted(results, key=lambda x: (x["_prompt_score"], x["relevance_score"]), reverse=True)
    for item in ordered:
        item.pop("_prompt_score", None)
    return ordered


def suggest_with_supplements(inventory: list[str], user_prompt: str = "", limit_missing: int = 3) -> list[dict]:
    inv = _normalize_inventory(inventory)
    prompt_tokens = set(_normalize_prompt(user_prompt))
    results: list[dict] = []
    for item in CATALOG:
        missing = [ingredient for ingredient in item.ingredients if ingredient not in inv]
        if len(missing) <= limit_missing:
            matched = len(item.ingredients) - len(missing)
            score = matched / len(item.ingredients)
            prompt_score = 0
            if prompt_tokens:
                title_tokens = set(_normalize_prompt(item.title))
                ingredient_tokens = set(item.ingredients)
                prompt_score = len(prompt_tokens & (title_tokens | ingredient_tokens))
            results.append(
                {
                    "title": item.title,
                    "ingredients": item.ingredients,
                    "missing_ingredients": missing,
                    "relevance_score": round(score, 2),
                    "difficulty": item.difficulty,
                    "steps": item.steps,
                    "_prompt_score": prompt_score,
                }
            )
    ordered = sorted(
        results,
        key=lambda x: (x["_prompt_score"], -len(x["missing_ingredients"]), x["relevance_score"]),
        reverse=True,
    )
    for item in ordered:
        item.pop("_prompt_score", None)
    return ordered
