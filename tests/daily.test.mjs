import test, {after} from 'node:test';
import assert from 'node:assert/strict';
import {dailyPicks, nextMidnightDelay, rankRecipes} from '../docs/recommend.mjs';

const originalTimezone = process.env.TZ;
process.env.TZ = 'America/New_York';
after(() => { if (originalTimezone === undefined) delete process.env.TZ; else process.env.TZ = originalTimezone; });
const recipes = Array.from({length: 6}, (_, i) => ({id: `dish-${i}`, main: ['鸡蛋'], weather: 'neutral'}));
const ranked = rankRecipes(recipes,new Set(),new Set(),null,null);
const ids = picks => picks.map(item => item.recipe.id);

test('同日增删食材会更新三张推荐卡，日期轮换不能挤掉更匹配的菜', () => {
  const dishes = [
    {id: '煎蛋', type: '蛋类', main: ['鸡蛋']},
    {id: '番茄炒蛋', type: '蛋类', main: ['番茄', '鸡蛋']},
    {id: '蛋炒饭', type: '主食', main: ['鸡蛋', '米饭']},
    {id: '红烧肉', type: '肉类', main: ['五花肉']},
  ];
  const stock = new Set(['鸡蛋']);
  const picks = day => ids(dailyPicks(rankRecipes(dishes, stock, new Set(), null, null), new Date(2026, 0, day)));

  assert.equal(picks(1)[0], '煎蛋');
  stock.add('番茄');
  for (const day of [1, 2, 3, 4]) assert.deepEqual(picks(day), ['番茄炒蛋', '煎蛋', '蛋炒饭']);
  stock.delete('鸡蛋');
  assert.deepEqual(picks(1), ['番茄炒蛋']);
  stock.clear();
  const daily = picks(1);
  assert.equal(daily.length, 3);
  stock.add('香茅');
  assert.deepEqual(picks(1), daily);
});

test('部分匹配按缺料数、已用食材数分档，只有同档正餐轮换主推', () => {
  const dishes = [
    {id: '番茄蛋面', type: '主食', main: ['番茄', '鸡蛋', '面条']},
    {id: '番茄蛋饭', type: '主食', main: ['番茄', '鸡蛋', '米饭']},
    {id: '番茄蛋糕', type: '甜品', main: ['番茄', '鸡蛋', '面粉']},
    {id: '蒸蛋', type: '蛋类', main: ['鸡蛋', '牛奶']},
    {id: '蛋饼', type: '主食', main: ['番茄', '鸡蛋', '面粉', '葱']},
  ];
  const ranked = rankRecipes(dishes, new Set(['番茄', '鸡蛋']), new Set(), null, null);
  const heroes = new Set();
  for (const day of [1, 2]) {
    const picks = ids(dailyPicks(ranked, new Date(2026, 0, day)));
    assert.deepEqual(new Set(picks), new Set(['番茄蛋面', '番茄蛋饭', '番茄蛋糕']));
    heroes.add(picks[0]);
  }
  assert.deepEqual(heroes, new Set(['番茄蛋面', '番茄蛋饭']));
});

test('正餐在合格候选内逐日轮换，副推保留饮品；仅有饮品甜品也可主推', () => {
  const entries = ['饮品', '肉类', '甜品', '蛋类', '酱料'].map((type, id) => ({recipe: {id, type}}));
  const expected = new Set([1, 3]);
  const heroes = new Set(), sideTypes = new Set();
  for (let day = 1; day <= 10; day++) {
    const picks = dailyPicks(entries, new Date(2026, 0, day));
    assert.ok(expected.has(picks[0].recipe.id));
    assert.equal(new Set(ids(picks)).size, 3);
    heroes.add(picks[0].recipe.id);
    picks.slice(1).forEach(p => sideTypes.add(p.recipe.type));
  }
  assert.deepEqual(heroes, expected);
  assert.ok(sideTypes.has('饮品'));
  const treats = entries.filter(p => ['饮品', '甜品'].includes(p.recipe.type));
  assert.deepEqual(new Set(dailyPicks(treats)), new Set(treats));
});

test('同一本地日期刷新保持一致，跨UTC日期也不换菜，不修改候选顺序', () => {
  const before = ids(ranked);
  const first = dailyPicks(ranked,new Date(2026,0,31,0));
  assert.deepEqual(ids(first),ids(dailyPicks(ranked,new Date(2026,0,31,23,59,59,999))));
  assert.equal(first.length,3);
  assert.equal(new Set(ids(first)).size,3);
  assert.deepEqual(ids(ranked),before);
});

test('本地午夜、月底、年底、闰日和夏令时切换后更换主推', () => {
  for (const [year,month,day] of [[2026,0,31],[2026,11,31],[2028,1,28],[2028,1,29],[2026,2,8],[2026,10,1]]) {
    const before = new Date(year,month,day,23,59,59,999), after = new Date(year,month,day+1);
    assert.notEqual(dailyPicks(ranked,before)[0].recipe.id,dailyPicks(ranked,after)[0].recipe.id);
  }
  const cycle = Array.from({length: 6}, (_, i) => dailyPicks(ranked,new Date(2026,0,1+i))[0].recipe.id);
  assert.equal(new Set(cycle).size,6);
});

test('候选为空或不足三道时安全展示，只有一道时保持该菜', () => {
  assert.deepEqual(dailyPicks([],new Date(2026,0,1)),[]);
  assert.deepEqual(dailyPicks(ranked.slice(0,1),new Date(2026,0,1)),ranked.slice(0,1));
  assert.deepEqual(dailyPicks(ranked.slice(0,1),new Date(2026,0,2)),ranked.slice(0,1));
  assert.deepEqual(new Set(ids(dailyPicks(ranked.slice(0,2)))),new Set(ids(ranked.slice(0,2))));
});

test('每日轮换只使用已筛选候选，不重新引入不喜欢的菜', () => {
  const hidden = new Set(['dish-0','dish-2']);
  const eligible = rankRecipes(recipes.slice(0,4),new Set(['鸡蛋']),hidden,null,null);
  for (let day = 1; day <= 10; day++) {
    assert.deepEqual(new Set(ids(dailyPicks(eligible,new Date(2026,0,day)))),new Set(['dish-1','dish-3']));
  }
});

test('下一次刷新是本地午夜，夏令时当天分别等待23或25小时', () => {
  for (const [date,expected] of [
    [new Date(2026,0,31,23,59,59,999),1],
    [new Date(2026,11,31,23,59,59),1000],
    [new Date(2026,0,1),24*60*60*1000],
    [new Date(2026,2,8),23*60*60*1000],
    [new Date(2026,10,1),25*60*60*1000]
  ]) assert.equal(nextMidnightDelay(date),expected);
});
