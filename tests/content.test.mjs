import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,stat} from 'node:fs/promises';
const asset = name => new URL('../docs/' + name, import.meta.url);

test('每道菜有唯一入口、可选主料、图片、步骤和出处，无需运行 JS', async () => {
  const html = await readFile(asset('index.html'),'utf8');
  const catalog = JSON.parse(await readFile(asset('ingredients.json'),'utf8'));
  const available = new Set(Object.values(catalog).flat().map(row => row[0]));
  const details = [...html.matchAll(/<details\b([^>]*\bclass="recipe"[^>]*)>([\s\S]*?)<\/details>/g)];
  assert.ok(details.length >= 6); const ids = new Set();
  for(const [,attrs,body] of details) {
    const attr = key => attrs.match(new RegExp(`\\b${key}="([^"]+)"`))?.[1];
    const id = attr('id'); assert.match(id,/^[\w-]+$/); assert.ok(!ids.has(id)); ids.add(id);
    const required = [...body.matchAll(/<li data-ingredient="([^"]+)">[^<]+<\/li>/g)].map(m => m[1]);
    assert.ok(required.length > 0 && new Set(required).size === required.length, id);
    for(const main of attr('data-main').split(',')) {
      assert.ok(available.has(main),`${id}：食材库里缺 ${main}`);
      assert.ok(required.includes(main), `${id}：主料 ${main} 没有用量行`);
    }
    assert.ok(Number(attr('data-minutes'))>0);assert.ok(['neutral','hot','cold'].includes(attr('data-weather')));
    const image = body.match(/<img\b[^>]*\bsrc="(images\/[^"]+)"/)?.[1];assert.ok(image);assert.ok((await stat(asset(image))).size>1000);
    assert.match(body,/class="recipe-name"/);assert.match(body,/<ol\b/);assert.match(body,/href="https:\/\//);
  }
});
