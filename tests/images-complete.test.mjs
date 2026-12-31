import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile, stat} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {makeRecipe} from '../docs/recipe-view.mjs';
import {searchDishes} from '../docs/search.mjs';
const records = JSON.parse(await readFile(new URL('../docs/recipes.json', import.meta.url),'utf8'));

test('全部374道有站内来源与本地配图，插图不是外链占位图', async () => {
  const manifest = JSON.parse(await readFile(new URL('../docs/howtocook-coverage.json', import.meta.url),'utf8'));
  assert.equal(records.length+12,374); assert.equal(manifest.entries.length,374);
  assert.equal(records.filter(r=>!r.image || !r.imageCredit).length,0);
  const drawn=records.filter(r=>r.imageCredit.kind==='illustration');
  assert.equal(drawn.length,70);
  const photos=records.filter(r=>r.imageCredit.kind!=='illustration');
  assert.equal(photos.length+12,304);
  const docs=await readFile(new URL('../docs/generated-images.md',import.meta.url),'utf8');
  for(const r of records){
    assert.match(r.image,/^images\/[\w/-]+\.(?:jpg|jpeg|png|webp|svg)$/);
    assert.ok((await stat(new URL('../docs/'+r.image,import.meta.url))).size>1000);
    assert.match(r.source,/^https:\/\/github\.com\/Anduin2017\/HowToCook\/blob\/master\/dishes\//);
    if(r.imageCredit.kind==='illustration'){
      assert.match(r.imageCredit.license,/非实拍/);
      assert.equal(r.imageCredit.url,'./'+r.image);
      assert.ok(docs.includes(`[查看插图](${r.image})`),r.name);
      const svg=await readFile(new URL('../docs/'+r.image,import.meta.url),'utf8');
      assert.ok(svg.includes(`<title>${r.name} · 原创成品插图，非实拍</title>`),r.name);
      assert.match(svg,/<desc>[\s\S]*不是真实照片[\s\S]*<\/desc>/);
      assert.doesNotMatch(svg,/<script|<image\b|<foreignObject|(?:href|src)="https?:/i);
    }
  }
  for(const name of ['利提巧卡','鸡蛋花']){
    const r=records.find(r=>r.name===name);
    assert.equal(r.imageCredit.kind,undefined);
    assert.match(r.imageCredit.licenseUrl,/^https:\/\/creativecommons\.org\//);
  }
});

test('63张新插图可重复生成，关键食材形态有对应绘制，不覆盖旧图', () => {
  const script=fileURLToPath(new URL('../.claude/research/generate-missing-illustrations.py',import.meta.url));
  const code=`
import importlib.util,json
from pathlib import Path
s=importlib.util.spec_from_file_location('g',${JSON.stringify(script)});g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
rows=json.loads((g.ROOT/'docs/recipes.json').read_text());n=0
for r in rows:
 if r['name'] not in g.PLANS or r['imageCredit'].get('kind')!='illustration':continue
 svg,desc=g.draw(r);assert (g.ROOT/'docs'/r['image']).read_text()==svg,r['name'];n+=1
 if r['name']=='凉拌油麦菜':assert 'M-72 1Q-38-34' in svg
 if r['name']=='肉蛋盖饭':assert 'cx="552.0" cy="312.0" rx="89.0"' in svg
 if r['name']=='空气炸锅脆皮现腌炸鸡':assert g.PLANS[r['name']][0]=='wing' and g.PLANS[r['name']][1]=='fried'
assert n==63,n
print('63 illustrations deterministic and valid')
`;
  assert.match(execFileSync('python3',['-I','-c',code],{encoding:'utf8'}),/63 illustrations deterministic and valid/);
});

class Element {
  constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.textContent='';this.style={};this.dataset={};}
  append(...children){this.children.push(...children);}
}
const allText=n=>typeof n==='string'?n:n.textContent+' '+n.children.map(allText).join(' ');
const descendants=n=>[n,...n.children.filter(c=>typeof c!=='string').flatMap(descendants)];

test('鱼的备料份量只展示一次，原文可展开，分组后的十个动作保留旧进度序号', t => {
  const old=globalThis.document;
  globalThis.document={createElement:tag=>new Element(tag)};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const recipe=records.find(r=>r.name==='清蒸鳜鱼');
  const nodes=descendants(makeRecipe(recipe).detail);
  const notes=nodes.find(n=>n.className==='recipe-notes');
  assert.ok(allText(notes).includes('必备原料和工具'));
  assert.equal(nodes.filter(n=>n.textContent==='鳜鱼 500g').length,1);
  assert.ok(nodes.some(n=>n.tagName==='H4'&&n.textContent==='食材处理：'));
  assert.deepEqual(nodes.filter(n=>n.dataset.stepIndex!==undefined).map(n=>Number(n.dataset.stepIndex)),[1,2,3,4,5,6,8,9,10,11]);
});

test('生成图在详情、alt和卡片明确标非实拍，检索说明安全渲染', t => {
  const old=globalThis.document;
  globalThis.document={createElement:tag=>new Element(tag)};
  t.after(()=>{if(old===undefined)delete globalThis.document;else globalThis.document=old;});
  const recipe=records.find(r=>r.name==='肉蟹煲');
  const data={...recipe,imageCredit:{...recipe.imageCredit,searchNote:'<script>不是照片</script>'}};
  const view=makeRecipe(data);
  assert.match(view.image.alt,/原创成品插图，非实拍/);
  assert.equal(view.image.style.objectFit,'contain');
  const nodes=descendants(view.detail);
  assert.ok(nodes.some(n=>n.className==='recipe-meta'&&n.textContent.includes('非实拍')));
  assert.ok(allText(view.detail).includes('图源检索说明：<script>不是照片</script>'));
  assert.ok(!nodes.some(n=>n.tagName==='SCRIPT'));
  assert.ok(nodes.some(n=>n.tagName==='A'&&n.href===data.source));
  assert.deepEqual(searchDishes([recipe],'肉蟹煲'),[recipe]);
});
