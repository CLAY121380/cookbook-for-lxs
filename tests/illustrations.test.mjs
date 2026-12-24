import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const records = JSON.parse(await readFile(new URL('../docs/recipes.json',import.meta.url),'utf8'));
const targets = ['金针菇日本豆腐煲','白菜猪肉炖粉条','葱烧鸡腿','蒜苔炒肉末','白萝卜丝汤','黄瓜皮蛋汤','桂圆红枣粥'];

const coverage = JSON.parse(await readFile(new URL('../docs/howtocook-coverage.json',import.meta.url),'utf8'));
const originalAnchors = new Set(coverage.entries.filter(r=>r.mode==='existing-json').map(r=>r.anchor));
const original = records.filter(r=>originalAnchors.has(r.anchor));

test('旧112道原文及七张插图保留，原有117道摄影图片不冒充实拍', () => {
  assert.equal(original.length,112);
  assert.equal(original.filter(r=>!r.image).length,0);
  const drawn=original.filter(r=>r.imageCredit?.kind==='illustration');
  assert.deepEqual(new Set(drawn.map(r=>r.name)),new Set(targets));
  assert.equal(original.filter(r=>r.image&&r.imageCredit?.kind!=='illustration').length+12,117);
  for(const r of drawn){
    assert.match(r.image,/^images\/generated\/[\w-]+\.svg$/);
    assert.equal(r.imageCredit.author,'本站原创制图');
    assert.match(r.imageCredit.license,/非实拍/); assert.equal(r.imageCredit.licenseUrl,'./generated-images.md');
  }
});

test('原创SVG有对应菜名和明确示意说明，不引用外部图片或执行脚本', async () => {
  for(const name of targets){
    const r=records.find(r=>r.name===name),svg=await readFile(new URL('../docs/'+r.image,import.meta.url),'utf8');
    assert.match(svg,/<svg[^>]+xmlns="http:\/\/www.w3.org\/2000\/svg"/);
    assert.match(svg,/width="960" height="640"/);
    assert.ok(svg.includes(`<title>${name} · 原创成品插图，非实拍</title>`));
    assert.match(svg,/<desc>[\s\S]*不是真实照片[\s\S]*<\/desc>/);
    assert.doesNotMatch(svg,/<script|<image\b|<foreignObject|(?:href|src)="https?:/i);
    assert.ok(svg.length>4000,name);
  }
});

test('肉末菜与图示一致：纠正原文切丝笔误，并保留修正说明和出处', () => {
  const r=records.find(r=>r.name==='蒜苔炒肉末');
  const steps=r.sections.find(s=>s.title==='操作').blocks.map(b=>b.text);
  assert.ok(steps.some(s=>s==='五花肉切成细小肉末，备用。'));
  assert.ok(!steps.some(s=>s.includes('五花肉切 5mm')||s.includes('五花肉切成 5mm')));
  assert.match(r.contentNote,/丝状.*肉末/); assert.ok(r.source && r.sourceHash);
});
