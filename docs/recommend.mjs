const DAY = 86400000;

export function weatherFit(tag, weather) {
  if (!weather || !Number.isFinite(weather.temperature_2m) || !Number.isFinite(weather.weather_code)) return '';
  const { temperature_2m: t, weather_code: code } = weather;
  const rain = (code >= 51 && code <= 67) || (code >= 80 && code <= 82) || code >= 95;
  if (tag === 'cold' && (t <= 12 || rain)) return rain ? '雨天适合吃点热乎的' : '天冷，来份热菜';
  if (tag === 'hot' && t >= 28 && !rain) return '天气热，来点清爽的';
  return '';
}

export function currentChart(data, now = Date.now()) {
  if (!data || typeof data.source !== 'string' || !data.source.trim() || !Array.isArray(data.entries)) return null;
  try { if (new URL(data.url).protocol !== 'https:') return null; } catch { return null; }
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

export function rankRecipes(recipes, stock, disliked, weather, chart) {
  return recipes.filter(r => !disliked.has(r.id)).map(recipe => {
    const have = recipe.main.filter(x => stock.has(x));
    const missing = recipe.main.filter(x => !stock.has(x));
    const fit = weatherFit(recipe.weather, weather);
    const entry = chart?.entries.find(e => e?.id === recipe.id && Number.isInteger(e.rank) && e.rank > 0);
    return {recipe, have, missing, fit, rank: entry?.rank ?? Infinity};
  }).sort((a,b) => (stock.size && a.missing.length - b.missing.length) || Number(!!b.fit) - Number(!!a.fit) || a.rank - b.rank);
}
