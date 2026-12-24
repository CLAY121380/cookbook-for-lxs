// 购物单由所选菜谱和当前库存推导，不记用量，也不自动扣减库存。
export function missingIngredients(recipes, stock) {
    const needed = new Map();
    for (const recipe of recipes) for (const name of recipe.ingredients) {
        if (stock.has(name)) continue;
        if (!needed.has(name)) needed.set(name, {name, recipes: []});
        const uses = needed.get(name).recipes;
        if (!uses.includes(recipe.name)) uses.push(recipe.name);
    }
    return [...needed.values()];
}
