from app.services.recipe_catalog import match_recipes, suggest_with_supplements


def test_rich_inventory_has_enough_recipes():
    recipes = match_recipes(["eggs", "tomato", "salt", "oil", "pasta", "cheese", "butter", "onion"])
    assert len(recipes) >= 3


def test_poor_inventory_triggers_supplement_options():
    recipes = match_recipes(["salt"])
    supplemented = suggest_with_supplements(["salt"])
    assert len(recipes) < 3
    assert len(supplemented) > 0


def test_constraints_case_placeholder():
    # Constraints are handled at orchestration level; this keeps a dedicated test slot.
    recipes = match_recipes(["chicken", "rice", "salt", "onion", "oil"])
    assert any(recipe["title"] == "Курица с рисом" for recipe in recipes)
