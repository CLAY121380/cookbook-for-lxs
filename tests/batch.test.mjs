import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createContext, runInContext} from 'node:vm';
import {nextBatch} from '../docs/batch.mjs';

const pool = Array.from({length:12}, (_,i) => ({id:`dish-${i}`}));
test('图文库支持完整六道换批，升级外链菜保留偏好映射，总目录不增加重复权重', async () => {
  const {extraDishes} = await import('../docs/dishes.mjs');
  const html = await readFile(new URL('../docs/index.html',import.meta.url),'utf8');
  const native = [...html.matchAll(/<details\b([^>]*\bclass="recipe"[^>]*)>/g)].map(m=>m[1]);
  assert.ok(native.length >= 12);
  assert.equal(native.filter(attrs => !/\bhidden\b/.test(attrs)).length,6,'不运行脚本时也只显示默认六道');
  assert.match(html,/<button id="change-batch" class="primary batch-button"[^>]*>\s*换一批\s*<\/button>/);
  const promoted = native.filter(attrs => attrs.includes('data-source-id'));
  assert.equal(promoted.length,6);
  for (const attrs of promoted) {
    assert.match(attrs,/data-source-id="htc:/);
    const oldId = attrs.match(/data-source-id="([^"]+)"/)[1];
    assert.ok(!extraDishes.some(r => r.id === oldId));
  }
  assert.equal(native.length + extraDishes.length,374);
});

test('批外查看不保存，明确添加只写一次，已有记录和做饭时间继续生效', async () => {
  const source = await readFile(new URL('../docs/app.mjs', import.meta.url), 'utf8');
  const functions = ['addRecipe', 'revealRecipe'].map(name =>
    source.match(new RegExp('^function ' + name + '\\(r\\) \\{[\\s\\S]*?^\\}', 'm'))[0]);
  const card = id => ({id, detail: {scrollIntoView() {}, querySelector: () => ({focus() {}})}});
  const saved = new Set(['existing']);
  const writes = [];
  const context = createContext({
    batch: Array.from({length: 6}, (_, i) => card(i)), added: saved,
    first: card('first'), second: card('second'), search: {value: '菜名'},
    filters: {minutes: 20}, preview: null, fitsFilters: () => true,
    persistIds: (key, ids) => writes.push([key, [...ids]]), renderBatch() {}, featureNotice() {}
  });
  runInContext(functions.join('\n') + '\nrevealRecipe(first); revealRecipe(second);', context);
  assert.equal(context.preview, context.second);
  assert.equal(context.search.value, '菜名');
  assert.equal(context.filters.minutes, 20);
  assert.deepEqual([...saved], ['existing']);
  assert.deepEqual(writes, []);
  runInContext('addRecipe(second); addRecipe(second);', context);
  assert.equal(context.preview, null);
  assert.equal(context.batch.length, 6);
  assert.deepEqual(writes, [['added:v1', ['existing', 'second']]]);
});
test('换一批确实换菜，足够时六道全部不同，且不修改目录', () => {
  const previous = pool.slice(0,6), snapshot = [...pool];
  for (const random of [() => 0, () => .5, () => 1-Number.EPSILON]) {
    const next = nextBatch(pool, previous, 6, random);
    assert.equal(next.length,6);
    assert.equal(new Set(next).size,6);
    assert.ok(next.every(r => !previous.includes(r)));
    assert.deepEqual(pool,snapshot);
    assert.deepEqual(new Set(nextBatch(pool,next,6,random)),new Set(previous));
  }
});
test('候选不足优先换新菜，不重复凑数；支持空列表和过滤不喜欢', () => {
  const available = pool.slice(0,8), previous = available.slice(0,6);
  const next = nextBatch(available,previous,6,()=>.5);
  assert.equal(next.length,6); assert.equal(new Set(next).size,6);
  assert.ok(next.includes(available[6]) && next.includes(available[7]));
  assert.deepEqual(nextBatch([],previous),[]);
  assert.deepEqual(new Set(nextBatch(pool.slice(0,2),previous)),new Set(pool.slice(0,2)));
  const eligible = pool.filter(r => r.id !== 'dish-7');
  assert.ok(nextBatch(eligible,previous).every(r => r.id !== 'dish-7'));
});

test('换批按当前食材选菜，先看缺几种主料，再看能用上几种', () => {
  const dishes = [
    {id: '萝卜汤', main: ['萝卜']},
    {id: '鸡蛋饼', main: ['鸡蛋', '面粉', '葱']},
    {id: '蛋炒饭', main: ['鸡蛋', '米饭']},
    {id: '番茄蛋面', main: ['番茄', '鸡蛋', '面条']},
    {id: '蒸蛋', main: ['鸡蛋']},
    {id: '番茄炒蛋', main: ['番茄', '鸡蛋']},
  ];
  const stock = new Set(['鸡蛋', '番茄']);
  for (const random of [() => 0, () => 1 - Number.EPSILON]) {
    const next = nextBatch(dishes, [], 4, random, stock);
    assert.deepEqual(next.map(dish => dish.id), ['番茄炒蛋', '蒸蛋', '番茄蛋面', '蛋炒饭']);
  }
  stock.clear();
  stock.add('萝卜');
  assert.deepEqual(nextBatch(dishes, [], 1, () => 0, stock), [dishes[0]]);
  stock.clear();
  stock.add('海葡萄');
  assert.deepEqual(nextBatch(dishes, [], 4, () => 0, stock), nextBatch(dishes, [], 4, () => 0));
});

test('够换时只选新菜，不够时用最匹配的旧菜补齐，并把更匹配的菜排在前面', () => {
  const previous = [
    {id: '蒸蛋', main: ['鸡蛋']},
    {id: '红烧肉', main: ['五花肉']},
    {id: '番茄炒蛋', main: ['番茄', '鸡蛋']},
  ];
  const fresh = [{id: '蛋炒饭', main: ['鸡蛋', '米饭']}, {id: '土豆丝', main: ['土豆']}];
  const dishes = [...previous, ...fresh], stock = new Set(['番茄', '鸡蛋']);
  const draw = size => nextBatch(dishes, previous, size, () => 0, stock);
  assert.deepEqual(draw(2), fresh);
  assert.deepEqual(draw(3), [previous[2], ...fresh]);
});

test('页面恢复库存时从整个目录选首批，包括原本就在默认六道中的匹配菜', async () => {
  const source = await readFile(new URL('../docs/app.mjs', import.meta.url), 'utf8');
  const choose = source.match(/^function changeBatch\([\s\S]*?^\}/m)[0];
  const restore = source.match(/^pantryApi = await initPantry\([\s\S]*?^\}\);/m)[0];
  const eggs = pool.slice(0, 6).map(dish => ({...dish, main: ['鸡蛋']}));
  const other = pool.slice(6).map(dish => ({...dish, main: ['土豆']}));
  const defaults = [eggs[0], ...other.slice(0, 5)];
  let update;
  const context = createContext({
    batch: defaults, eligible: () => [...eggs, ...other], nextBatch, stock: new Set(), pantryApi: null,
    $: () => ({}), initPantry: async (_, onChange) => { update = onChange; onChange(['鸡蛋']); },
    renderBatch() {}, refreshDailyPicks() {}, renderShopping() {},
  });
  await runInContext(`(async () => { ${choose}\n${restore} })()`, context);
  assert.deepEqual(new Set(context.batch), new Set(eggs));
  update(['土豆']);
  assert.deepEqual(new Set(context.batch), new Set(other));
});
