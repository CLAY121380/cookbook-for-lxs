// 先抽本批没出现的菜；不足一批时才用上一批补齐，不重复凑数。
export function nextBatch(items, previous = [], size = 6, random = Math.random) {
  const shown = new Set(previous);
  const shuffle = list => {
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  };
  return [...shuffle(items.filter(r => !shown.has(r))), ...shuffle(items.filter(r => shown.has(r)))].slice(0,size);
}
