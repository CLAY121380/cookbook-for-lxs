const node = (tag, text) => { const n = document.createElement(tag); if (text) n.textContent = text; return n; };

export function makeRecipe(data, aliases = []) {
  const detail = node('details'); detail.className = 'recipe'; detail.id = data.anchor; detail.hidden = true;
  const summary = node('summary'); let image = null;
  if (data.image) {
    image = node('img'); image.src = data.image; image.alt = data.imageCredit?.kind === 'illustration' ? `${data.name}原创成品插图，非实拍` : `${data.name}成品`; image.loading = 'lazy';
    if (data.imageCredit?.license?.includes('ND') || data.imageCredit?.kind === 'illustration') image.style.objectFit = 'contain';
    summary.append(image);
  } else {
    const missing = node('span', '成品照片待补齐'); missing.className = 'photo-missing'; summary.append(missing);
  }
  const copy = node('span'); copy.className = 'recipe-copy';
  const name = node('span', data.name); name.className = 'recipe-name';
  const meta = node('span', `${data.minutes ? `约 ${data.minutes} 分钟` : '总耗时未提供'} · ${data.type} · 份量按原文${data.imageCredit?.kind === 'illustration' ? ' · 原创插图，非实拍' : ''}`); meta.className = 'recipe-meta';
  copy.append(name, meta); summary.append(copy); detail.append(summary);
  const body = node('div');
  for (const section of data.sections) {
    body.append(node('h3', section.title === '计算' ? '用量 · 按原文份量' : section.title === '操作' ? '做法' : section.title));
    let list = null, currentKind = null;
    for (const block of section.blocks) {
      if (block.kind === 'step' || block.kind === 'item') {
        if (currentKind !== block.kind) { list = node(block.kind === 'step' ? 'ol' : 'ul'); body.append(list); }
        list.append(node('li', block.text));
      } else { body.append(node(block.kind === 'heading' ? 'h4' : 'p', block.text)); list = null; }
      currentKind = block.kind;
    }
  }
  if (data.contentNote) body.append(node('p', `站内纠错：${data.contentNote}`));
  const source = node('p', data.contentNote ? '做法与用量整理自 ' : '做法与用量转载自 '), link = node('a', `HowToCook · ${data.name}`); link.href = data.source;
  const license = node('a', 'Unlicense'); license.href = './howtocook-LICENSE.txt'; source.append(link, '，', license, '。总耗时按原文估计，泡发、腌制等等待时间仍以步骤为准。'); body.append(source);
  if (data.imageCredit?.kind === 'illustration') {
    const p = node('p', '配图：本站原创成品插图，非实拍。'), picture = node('a', '查看插图'), note = node('a', '绘制说明');
    picture.href = data.imageCredit.url; note.href = data.imageCredit.licenseUrl;
    p.append(picture, ' · ', note, '。仅作外观示意，份量和成熟度以文字做法为准。'); body.append(p);
    if (data.imageCredit.searchNote) body.append(node('p', `图源检索说明：${data.imageCredit.searchNote}`));
  } else if (data.imageCredit) {
    const credit = data.imageCredit, p = node('p', `照片：${credit.author}，`), original = node('a', '原图'), terms = node('a', credit.license);
    original.href = credit.url; if (credit.title) original.textContent = `原图《${credit.title}》`;
    terms.href = credit.licenseUrl; p.append(original, '，', terms, `。${credit.changes || '转载原图'}。成品照供外观参考，配料和用量以本页做法为准。`); body.append(p);
  } else body.append(node('p', '尚未取得可核验的真实成品照，暂不使用示意图或无关照片。'));
  detail.append(body);
  return {...data, aliases, detail, image};
}
