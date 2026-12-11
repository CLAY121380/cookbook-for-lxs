import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createPantry } from '../docs/pantry.mjs';

const catalog = JSON.parse(await readFile(new URL('../docs/ingredients.json', import.meta.url), 'utf8'));
const rows = Object.values(catalog).flat();
const key = 'cookbook-lxs:pantry:v1';
function memory() {
  const data = new Map();
  return { localStorage: { getItem: k => data.get(k) ?? null, setItem: (k, v) => data.set(k, v) } };
}

test('词表至少含 120 种分类食材，规范名与别名没有冲突', () => {
  assert.ok(Object.keys(catalog).length > 1 && rows.length >= 120);
  const seen = new Set();
  for (const row of rows) {
    assert.ok(Array.isArray(row) && row.length);
    for (const word of row) {
      assert.equal(word, word.trim());
      assert.ok(word.length >= 1 && word.length <= 24);
      assert.ok(!seen.has(word), `重复词条：${word}`);
      seen.add(word);
    }
  }
  for (const name of ['番茄', '鸡蛋', '黄瓜', '土豆', '米饭']) assert.ok(rows.some(row => row[0] === name));
});

test('部分别名可搜索；添加规范名与别名只记一次', () => {
  const p = createPantry(catalog, memory());
  assert.deepEqual(p.search('西红').map(([name]) => name), ['番茄']);
  assert.equal(p.add(' 西红柿 '), '');
  assert.ok(p.add('番茄'));
  assert.equal(p.add('马铃薯'), '');
  assert.deepEqual(p.names, ['番茄', '土豆']);
});

test('自定义食材去重，持久化增删，返回的数组不会修改组件内部状态', () => {
  const host = memory();
  const p = createPantry(catalog, host);
  assert.equal(p.add('Ａ菜'), '');
  assert.ok(p.add('a菜'));
  assert.equal(p.add('<b>香草</b>'), '');
  p.names.pop();
  const restored = createPantry(catalog, host);
  assert.deepEqual(restored.names, ['A菜', '<b>香草</b>']);
  assert.ok(restored.remove('Ａ菜'));
  assert.equal(restored.remove('A菜'), false);
  assert.deepEqual(createPantry(catalog, host).names, ['<b>香草</b>']);
});

test('限制名称长度、清单大小，跳过异常已保存条目', () => {
  const host = memory();
  host.localStorage.setItem(key, JSON.stringify([1, null, '西红柿', '番茄', '']));
  const p = createPantry(catalog, host);
  assert.deepEqual(p.names, ['番茄']);
  for (const bad of [' ', '叶'.repeat(25), {}, '菜\u0000叶']) assert.ok(p.add(bad));
  assert.equal(p.add('叶'.repeat(24)), '');
  for (let i = p.names.length; i < 256; i++) assert.equal(p.add(`自定义${i}`), '');
  assert.ok(p.add('超出上限'));
  assert.equal(p.names.length, 256);
  assert.ok(host.localStorage.getItem(key).length < 65536);
});

test('存储访问受限或空间已满时仍能增删，并保留提示', () => {
  for (const host of [
    { get localStorage() { throw Error('disabled'); } },
    { localStorage: { getItem: () => null, setItem: () => { throw Error('quota'); } } }
  ]) {
    const p = createPantry(catalog, host);
    assert.equal(p.add('白米饭'), '');
    assert.match(p.warning, /刷新/);
    assert.deepEqual(p.names, ['米饭']);
    assert.ok(p.remove('米饭'));
    assert.deepEqual(p.names, []);
  }
});

test('损坏或过大的存档不阻塞初始化，也不会在加载时被覆写', () => {
  for (const raw of ['bad json', '{}', ' '.repeat(65537)]) {
    const host = memory();
    host.localStorage.setItem(key, raw);
    const p = createPantry(catalog, host);
    assert.deepEqual(p.names, []);
    assert.ok(p.warning);
    assert.equal(host.localStorage.getItem(key), raw);
    assert.equal(p.add('鸡蛋'), '');
  }
});
