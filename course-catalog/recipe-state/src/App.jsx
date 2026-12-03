import { useState } from "react";

function RecipeDetails() {
  const [recipe, setRecipe] = useState({
    name: "Spaghetti Bolognese",
    servings: 2,
  });

  function handleServingsChange(event) {
    const newServings = Number(event.target.value);

    // copy-then-change
    setRecipe({
      ...recipe,
      servings: newServings,
    });
  }

  return (
    <div>
      <h2>Recipe details</h2>
      <p>
        <strong>Name:</strong> {recipe.name}
      </p>
      <p>
        <strong>Servings:</strong>{" "}
        <input
          type="number"
          value={recipe.servings}
          onChange={handleServingsChange}
        />
      </p>
    </div>
  );
}

function IngredientsList() {
  const [ingredients, setIngredients] = useState([
    "Tomato",
    "Onion",
    "Garlic",
  ]);
  const [newIngredient, setNewIngredient] = useState("");

  function handleAdd() {
    if (!newIngredient.trim()) return;

    // copy-then-add
    setIngredients([
      ...ingredients,
      newIngredient.trim(),
    ]);

    setNewIngredient("");
  }

  function handleRemove(ingredientToRemove) {
    // copy-then-remove
    setIngredients(
      ingredients.filter(
        (ingredient) => ingredient !== ingredientToRemove
      )
    );
  }

  return (
    <div>
      <h2>Ingredients</h2>

      <div>
        <input
          type="text"
          placeholder="Add ingredient"
          value={newIngredient}
          onChange={(e) => setNewIngredient(e.target.value)}
        />
        <button onClick={handleAdd}>Add</button>
      </div>

      <ul>
        {ingredients.map((ingredient) => (
          <li key={ingredient}>
            {ingredient}{" "}
            <button onClick={() => handleRemove(ingredient)}>
              Remove
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function App() {
  return (
    <div>
      <h1>My Recipe App</h1>
      <RecipeDetails />
      <hr />
      <IngredientsList />
    </div>
  );
}

export default App;