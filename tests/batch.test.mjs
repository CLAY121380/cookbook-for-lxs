import test from 'node:test';
import assert from 'node:assert/strict';
import {nextBatch} from '../docs/batch.mjs';

const pool = Array.from({length:12}, (_,i) => ({id:`dish-${i}`}));
test('图文库支持完整六道换批，升级外链菜保留偏好映射，总目录不增加重复权重', async () => {
  const {readFile} = await import('node:fs/promises');
  const {extraDishes} = await import('../docs/dishes.mjs');
  const html = await readFile(new URL('../docs/index.html',import.meta.url),'utf8');
  const native = [...html.matchAll(/<details\b([^>]*\bclass="recipe"[^>]*)>/g)].map(m=>m[1]);
  assert.ok(native.length >= 12);
  assert.equal(native.filter(attrs => !/\bhidden\b/.test(attrs)).length,6,'不运行脚本时也只显示默认六道');
  assert.match(html,/<button id="change-batch" class="primary batch-button"[^>]*>换一批<\/button>/);
  const promoted = native.filter(attrs => attrs.includes('data-source-id'));
  assert.equal(promoted.length,6);
  for (const attrs of promoted) {
    assert.match(attrs,/data-source-id="htc:/);
    const oldId = attrs.match(/data-source-id="([^"]+)"/)[1];
    assert.ok(!extraDishes.some(r => r.id === oldId));
  }
  assert.equal(native.length + extraDishes.length,124);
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
