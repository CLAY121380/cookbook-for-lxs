import test from 'node:test';
import assert from 'node:assert/strict';
import {rankRecipes, currentChart, weatherFit} from '../docs/recommend.mjs';
import {drawReel} from '../docs/wheel.mjs';
const hot={temperature_2m:30,weather_code:0}, rainy={temperature_2m:20,weather_code:61};
const recipes=[{id:'eggs',main:['番茄','鸡蛋'],weather:'neutral'},{id:'salad',main:['黄瓜'],weather:'hot'},{id:'soup',main:['土豆'],weather:'cold'}];
const weekly={start:'2025-03-03',end:'2025-03-09',url:'https://example.org/week',source:'测试',entries:[{id:'soup',rank:1}]};
const order=(stock=[],hidden=[],weather=null,chart=null)=>rankRecipes(recipes,new Set(stock),new Set(hidden),weather,chart).map(x=>x.recipe.id);
test('主料齐优先于天气和榜单；未建库存时不误计缺料',()=>{
  assert.deepEqual(order(),['eggs','salad','soup']);
  assert.equal(order(['番茄','鸡蛋'],[],hot,weekly)[0],'eggs');
  const [picked]=rankRecipes(recipes.slice(0,1),new Set(['番茄']),new Set(),null,null);assert.deepEqual(picked.missing,['鸡蛋']);
});
test('排除优先，天气其次，同档采用周榜或稳定顺序',()=>{
  assert.equal(order([],[],hot,weekly)[0],'salad');assert.equal(order([],[],rainy)[0],'soup');assert.equal(order([],[],null,weekly)[0],'soup');
  assert.deepEqual(order(['番茄','鸡蛋'],['eggs','soup'],rainy,weekly),['salad']);assert.deepEqual(order([],recipes.map(r=>r.id)),[]);
  assert.equal(weatherFit('hot',null),'');assert.ok(weatherFit('cold',{temperature_2m:12,weather_code:2}));
});
test('只使用有效 HTTPS 来源和准确周区间，过期或未来不算热门',()=>{
  const use=(data,date)=>currentChart(data,Date.parse(date));assert.equal(use(weekly,'2025-03-07'),weekly);assert.equal(use(weekly,'2025-03-16T23:59:59Z'),weekly);
  for(const date of ['2025-03-02','2025-03-17'])assert.equal(use(weekly,date),null);
  for(const chart of [null,{}, {...weekly,url:'javascript:0'}, {...weekly,url:'https://'}, {...weekly,source:'  '}, {...weekly,start:'2025-02-31'}, {...weekly,start:'2025-03-08'}])assert.equal(use(chart,'2025-03-09'),null);
});
test('滚轮覆盖每道候选，最后三行的正中就是那次抽中的菜',()=>{
  assert.equal(drawReel([],0),null);
  for (const n of [1,2,6,137]) {
    const pool = Array.from({length:n},(_,i)=>({name:`菜${i}`}));
    for (const x of [0, ...pool.map((_,i)=>(i+.5)/n), 1-Number.EPSILON]) {
      const {winner,rows} = drawReel(pool,x); assert.equal(winner,pool[Math.floor(x*n)]);
      assert.equal(rows.at(-2),winner); assert.ok(rows.length<=18); assert.ok(rows.every(r=>pool.includes(r)));
    }
  }
});
