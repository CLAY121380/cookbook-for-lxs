import {rankRecipes} from './recommend.mjs';

// 先换新菜，只有新菜不足时才从上一批补位。
export function nextBatch(items, previous = [], size = 6, random = Math.random, stock) {
  const shown = new Set(previous);
  const shuffle = list => {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  };
  const prioritize = list => stock?.size ? rankRecipes(list, stock).map(item => item.recipe) : list;
  const candidates = shuffle(items.filter(r => !shown.has(r)));
  if (candidates.length < size) {
    const repeats = shuffle(items.filter(r => shown.has(r)));
    candidates.push(...prioritize(repeats).slice(0, size - candidates.length));
  }
  return prioritize(candidates).slice(0, size);
}
