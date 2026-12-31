import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {extraDishes} from '../docs/dishes.mjs';
import * as search from '../docs/search.mjs';

test('按实际做法区分主食、菜品和荤素，蛋奶算素，肉末、鱼虾算荤', () => {
  const byName = new Map(extraDishes.map(dish => [dish.name, dish]));
  for (const [name, course, diet] of [
    ['菠菜炒鸡蛋', '菜品', '素菜'], ['干锅花菜', '菜品', '荤菜'], ['清蒸鲈鱼', '菜品', '荤菜'],
    ['牛奶燕麦', '主食', '素菜'], ['皮蛋瘦肉粥', '主食', '荤菜'], ['奶酪培根通心粉', '主食', '荤菜'],
    ['韩式拌饭', '主食', '荤菜'], ['茄子肉煎饼', '主食', '荤菜'],
  ]) {
    const dish = byName.get(name);
    assert.deepEqual([dish.course, dish.diet], [course, diet], name);
  }
});

test('原生与导入菜谱都有明确分类，饮品和馅料未定的菜只在适用筛选中出现', async () => {
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  const native = [...html.matchAll(/<details\s+class="recipe"[^>]+>/g)].map(([tag]) => ({
    name: tag.match(/\bid="([^"]+)"/)[1], course: tag.match(/data-course="([^"]+)"/)[1], diet: tag.match(/data-diet="([^"]+)"/)[1],
  }));
  const catalog = [...native, ...extraDishes];
  for (const dish of catalog) {
    assert.ok(['主食', '菜品', '其他'].includes(dish.course), dish.name);
    if (dish.course !== '其他') assert.ok(['荤菜', '素菜', '依配料'].includes(dish.diet), dish.name);
  }
  const find = name => catalog.find(dish => dish.name === name);
  assert.ok(search.matchesRecipeFilters(find('egg-fried-rice'), {category: '主食'}));
  assert.ok(search.matchesRecipeFilters(find('cola-wings'), {category: '荤菜'}));
  assert.equal(search.matchesRecipeFilters(find('奶茶'), {category: '菜品'}), false);
  assert.ok(search.matchesRecipeFilters(find('速冻水饺'), {category: '主食'}));
  assert.equal(search.matchesRecipeFilters(find('速冻水饺'), {category: '素菜'}), false);
});

test('做饭时间可搭配餐食类型或荤素，不限保留全部，未知用料不会误入素菜', () => {
  const recipes = [
    {name: '蛋炒饭', minutes: 12, course: '主食', diet: '素菜'},
    {name: '肉炒饭', minutes: 15, course: '主食', diet: '荤菜'},
    {name: '番茄炒蛋', minutes: 15, course: '菜品', diet: '素菜'},
    {name: '慢炖素粥', minutes: 45, course: '主食', diet: '素菜'},
    {name: '速冻水饺', minutes: null, course: '主食'},
    {name: '茶饮'},
  ];
  assert.equal(typeof search.matchesRecipeFilters, 'function');
  const names = filters => recipes.filter(dish => search.matchesRecipeFilters(dish, filters)).map(dish => dish.name);
  assert.deepEqual(names({minutes: 20, category: '主食'}), ['蛋炒饭', '肉炒饭']);
  assert.deepEqual(names({minutes: 20, category: '素菜'}), ['蛋炒饭', '番茄炒蛋']);
  assert.deepEqual(names({category: '荤菜'}), ['肉炒饭']);
  assert.deepEqual(names({category: '菜品'}), ['番茄炒蛋']);
  assert.deepEqual(names({category: '素菜'}), ['蛋炒饭', '番茄炒蛋', '慢炖素粥']);
  assert.equal(names({}).length, recipes.length);
});

test('餐食类型和荤素双向互斥，恢复不限或修改时间都不会带回旧条件', () => {
  const controls = {time: {value: '20'}, course: {value: '主食'}, diet: {value: ''}};
  assert.equal(typeof search.syncRecipeFilters, 'function');
  assert.deepEqual(search.syncRecipeFilters(controls), {minutes: 20, category: '主食'});
  controls.diet.value = '素菜';
  assert.deepEqual(search.syncRecipeFilters(controls, controls.diet), {minutes: 20, category: '素菜'});
  assert.equal(controls.course.value, '');
  controls.course.value = '菜品';
  assert.deepEqual(search.syncRecipeFilters(controls, controls.course), {minutes: 20, category: '菜品'});
  assert.equal(controls.diet.value, '');
  controls.time.value = '30';
  assert.deepEqual(search.syncRecipeFilters(controls, controls.time), {minutes: 30, category: '菜品'});
  controls.course.value = '';
  assert.deepEqual(search.syncRecipeFilters(controls, controls.course), {minutes: 30, category: ''});
});
