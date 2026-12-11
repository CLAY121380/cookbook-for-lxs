import test from 'node:test';
import assert from 'node:assert/strict';
import {searchDishes} from '../docs/search.mjs';
import {noticeWriter} from '../docs/notice.mjs';

import {readFile} from 'node:fs/promises';
import {extraDishes} from '../docs/dishes.mjs';

test('扩展菜库覆盖常见菜、链接到具体做法，不和站内图文重复占抽选权重', async () => {
  const html = await readFile(new URL('../docs/index.html',import.meta.url),'utf8');
  const names = new Set([...html.matchAll(/class="recipe-name">([^<]+)</g)].map(m=>m[1]));
  const ids = new Set([...html.matchAll(/class="recipe" id="([^"]+)"/g)].map(m=>m[1]));
  const urls = new Set();
  assert.ok(extraDishes.length >= 90);
  for (const {id,name,aliases,url} of extraDishes) {
    assert.ok(id && name && !ids.has(id) && !names.has(name),name); assert.ok(Array.isArray(aliases));
    assert.equal(new URL(url).protocol,'https:'); assert.ok(!urls.has(url)); ids.add(id); names.add(name); urls.add(url);
  }
  assert.ok(searchDishes(extraDishes,'排骨').length > 1);
});

const dishes = [{name:'土豆炖排骨'},{name:'炖排骨'},{name:'番茄炒蛋',aliases:['番茄炒鸡蛋']}];
test('站内和外链菜共用搜索：完整名、部分名、别名、多个词和空状态', () => {
  assert.deepEqual(searchDishes(dishes,' 炖排骨 '), [dishes[1], dishes[0]]);
  assert.deepEqual(searchDishes(dishes,'西红柿炒鸡蛋'),[dishes[2]]);
  assert.deepEqual(searchDishes(dishes,'排骨 马铃薯'),[dishes[0]]);
  assert.deepEqual(searchDishes(dishes,'不存在'),[]); assert.deepEqual(searchDishes(dishes,'  '),[]);
});

test('操作提示 4 秒后消失，新操作重置时钟，持久警告不会被旧计时器清掉', t => {
  const calls = new Map(); let id = 0, expired = 0;
  t.mock.method(globalThis, 'setTimeout', (fn, delay) => { assert.equal(delay,4000); calls.set(++id,fn); return id; });
  t.mock.method(globalThis, 'clearTimeout', key => calls.delete(key));
  const node = {textContent:''}, write = noticeWriter(node, () => expired++);
  write('已添加胡萝卜。'); write('已恢复「可乐鸡翅」。');
  assert.equal(calls.size,1); assert.equal(node.textContent,'已恢复「可乐鸡翅」。');
  calls.get(id)(); assert.equal(node.textContent,''); assert.equal(expired,1);
  write('已删除。'); write('存储失败',false); assert.equal(calls.size,0); assert.equal(node.textContent,'存储失败');
});
