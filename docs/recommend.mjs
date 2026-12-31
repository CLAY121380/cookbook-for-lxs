const DAY = 86400000;

export function weatherFit(tag, weather) {
    if (!weather || !Number.isFinite(weather.temperature_2m) || !Number.isFinite(weather.weather_code)) return '';
    const {temperature_2m: t, weather_code: code} = weather;
    const rain = (code >= 51 && code <= 67) || (code >= 80 && code <= 82) || code >= 95;
    if (tag === 'cold' && (t <= 12 || rain)) return rain ? '雨天适合吃点热乎的' : '天冷，来份热菜';
    if (tag === 'hot' && t >= 28 && !rain) return '天气热，来点清爽的';
    return '';
}

export function currentChart(data, now = Date.now()) {
    if (!data || typeof data.source !== 'string' || !data.source.trim() || !Array.isArray(data.entries)) return null;
    try {
        if (new URL(data.url).protocol !== 'https:') return null;
    } catch {
        return null;
    }
    const parse = s => {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return NaN;
        const t = Date.parse(s + 'T00:00:00Z');
        return Number.isFinite(t) && new Date(t).toISOString().startsWith(s) ? t : NaN;
    };
    const start = parse(data.start), end = parse(data.end);
    // 榜期按公历日计算：本周开始前或结束满七个完整日后不展示。
    if (!(end - start === 6 * DAY && now >= start && now < end + 8 * DAY)) return null;
    return data;
}

const mealTypes = new Set(['蔬菜蛋豆', '肉类', '鱼虾', '汤羹', '主食', '蛋类', '素菜', '荤菜']);

function comparePantryMatch(a, b) {
    if (!a.have.length || !b.have.length) return b.have.length - a.have.length;
    return a.missing.length - b.missing.length || b.have.length - a.have.length;
}

export function dailyPicks(ranked, now = new Date()) {
    if (!ranked.length) return [];
    // 用本地公历日轮换，避免夏令时让相邻两天相差不足24小时。
    const day = Math.floor(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / DAY);
    const rotate = items => {
        const start = ((day % items.length) + items.length) % items.length;
        return items.slice(start).concat(items.slice(0, start));
    };

    const groups = [];
    for (const item of ranked) {
        if (!item.have?.length) continue;
        const group = groups.at(-1);
        if (group && comparePantryMatch(group[0], item) === 0) group.push(item);
        else groups.push([item]);
    }
    if (!groups.length) groups.push(ranked);

    const best = groups[0];
    const meals = best.filter(item => mealTypes.has(item.recipe.type));
    const hero = rotate(meals.length ? meals : best)[0];
    const sides = groups.flatMap(rotate).filter(item => item !== hero).slice(0, 2);
    return [hero, ...sides];
}

export function nextMidnightDelay(now = new Date()) {
    const midnight = new Date(now);
    midnight.setHours(24, 0, 0, 0);
    return midnight.getTime() - now.getTime();
}

export function rankRecipes(recipes, stock, disliked = new Set(), weather, chart) {
    return recipes.filter(r => !disliked.has(r.id)).map(recipe => {
        const have = recipe.main.filter(x => stock.has(x));
        const missing = recipe.main.filter(x => !stock.has(x));
        const fit = weatherFit(recipe.weather, weather);
        const entry = chart?.entries.find(e => e?.id === recipe.id && Number.isInteger(e.rank) && e.rank > 0);
        return {recipe, have, missing, fit, rank: entry?.rank ?? Infinity};
    }).sort((a, b) => comparePantryMatch(a, b) || Number(!!b.fit) - Number(!!a.fit) || a.rank - b.rank);
}
