const normalize = word => word.normalize('NFKC').toLowerCase().replaceAll('西红柿', '番茄').replaceAll('马铃薯', '土豆').trim();

export function withinTime(recipe, limit = 0) {
    if (!limit) return true;
    const minutes = Number(recipe.minutes);
    return Number.isFinite(minutes) && minutes > 0 && minutes <= limit;
}

export function syncRecipeFilters({time, course, diet}, changed) {
    if (course.value && diet.value) {
        if (changed === diet) course.value = '';
        else diet.value = '';
    }
    return {minutes: Number(time.value), category: course.value || diet.value};
}

export function matchesRecipeFilters(recipe, {minutes, category}) {
    return withinTime(recipe, minutes) && (!category || recipe.course === category || recipe.diet === category);
}

export function searchDishes(dishes, query) {
    const words = normalize(query).split(/\s+/u), joined = words.join('');
    if (!joined) return [];
    const matches = [];
    for (const dish of dishes) {
        let score = Infinity;
        for (const label of [dish.name, ...(dish.aliases ?? [])]) {
            const name = normalize(label);
            if (words.every(word => name.includes(word))) score = Math.min(score, name === joined ? 0 : name.startsWith(joined) ? 1 : 2);
        }
        if (Number.isFinite(score)) matches.push({dish, score});
    }
    return matches.sort((a, b) => a.score - b.score).map(m => m.dish);
}
