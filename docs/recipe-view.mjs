const node = (tag, text) => { const n = document.createElement(tag); if (text) n.textContent = text; return n; };

function appendBlocks(parent, blocks) {
  let list, listKind, sourceIndex = 0, actionCount = 0;
  for (const [index, block] of blocks.entries()) {
    const step = block.kind === 'step';
    const numbered = step ? sourceIndex++ : null;
    // 短分组名称可能也用了原文的列表标记。含动作指示的引导句仍可勾选。
    const stage = step && index < blocks.length - 1 &&
      /^[\p{Script=Han}]{1,9}(?:（[^（）]{1,4}）)?[:：]$/u.test(block.text) &&
      !/^(放入|依次|先把|请|根据|加入|倒入)/.test(block.text);
    if (stage || (block.kind !== 'item' && !step)) {
      parent.append(node(stage || block.kind === 'heading' ? 'h4' : 'p', block.text));
      listKind = null;
      continue;
    }
    if (listKind !== block.kind) {
      list = node(step ? 'ol' : 'ul');
      if (step) list.start = actionCount + 1;
      parent.append(list);
      listKind = block.kind;
    }
    const item = node('li', block.optional ? block.text + '（可选）' : block.text);
    if (step) {
      item.dataset.stepIndex = String(numbered);
      actionCount++;
    }
    list.append(item);
  }
}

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
  const notes = node('details'); notes.className = 'recipe-notes';
  notes.append(node('summary', '备料原文、工具与说明'));
  for (const title of ['计算', '操作']) {
    const section = data.sections.find(s => s.title === title);
    if (!section) continue;
    body.append(node('h3', title === '计算' ? '用料与份量' : '做法'));
    appendBlocks(body, section.blocks);
    if (title === '计算' && data.unquantified?.length) {
      body.append(node('p', '另备（原文未单列用量）：' + data.unquantified.join('、')));
    }
  }
  for (const section of data.sections.filter(s => s.title !== '计算' && s.title !== '操作')) {
    notes.append(node('h4', section.title));
    appendBlocks(notes, section.blocks);
  }
  body.append(notes);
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
