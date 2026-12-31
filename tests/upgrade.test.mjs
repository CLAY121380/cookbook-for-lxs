import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile, stat} from 'node:fs/promises';
import {missingIngredients} from '../docs/shopping.mjs';
import {checkedSteps} from '../docs/cooking.mjs';
import {withinTime} from '../docs/search.mjs';
import {nextBatch} from '../docs/batch.mjs';
import {extraDishes} from '../docs/dishes.mjs';

const records = JSON.parse(await readFile(new URL('../docs/recipes.json',import.meta.url),'utf8'));
test('362道JSON原文有完整用料、做法和可追溯来源，照片缺口明确而不伪造', async () => {
  assert.equal(records.length,362); assert.equal(new Set(records.map(r=>r.id)).size,362);
  assert.equal(new Set(records.map(r=>r.anchor)).size,362);
  for (const r of records) {
    assert.ok(extraDishes.some(d=>d.id===r.id)); assert.match(r.anchor,/^[\w-]+$/);
    assert.ok(r.ingredients.length && r.main.length); assert.equal(new Set(r.ingredients).size,r.ingredients.length);
    assert.ok(!r.ingredients.some(n=>/筷子|冰箱|燃气灶|菜刀|擀面杖|刷子|量杯|擦丝器|蒸笼垫/.test(n)),r.name);
    assert.ok(r.sections.some(s=>s.title==='计算' && s.blocks.length));
    assert.ok(r.sections.some(s=>s.title==='操作' && s.blocks.some(b=>b.kind==='step' && b.text.length)),r.name);
    assert.ok(!r.sections.some(s=>s.blocks.some(b=>b.kind==='step' && !b.text)),r.name);
    assert.match(r.source,/^https:\/\/github.com\/Anduin2017\/HowToCook\/blob\/master\/dishes\//);
    assert.match(r.sourceHash,/^[a-f\d]{64}$/);
    assert.ok(r.minutes===null || Number.isFinite(r.minutes) && r.minutes>0);
    if (r.image) {
      assert.ok((await stat(new URL('../docs/'+r.image,import.meta.url))).size>1000);
      assert.ok(r.imageCredit.author && r.imageCredit.license);
      if (r.imageCredit.kind === 'illustration') {
        assert.match(r.image,/^images\/generated\/[\w-]+\.svg$/);
        assert.equal(r.imageCredit.url,'./'+r.image); assert.equal(r.imageCredit.licenseUrl,'./generated-images.md');
        assert.match(r.imageCredit.license,/非实拍/);
      } else {
        assert.match(r.imageCredit.url,/^https:\/\//); assert.match(r.imageCredit.licenseUrl,/^https:\/\//);
      }
    } else assert.equal(r.imageCredit,null);
  }
});
test('购物单跨菜去重，已买自动从缺料列表移除，不修改库存', () => {
  const a={name:'番茄炒蛋',ingredients:['番茄','鸡蛋','食用油']},b={name:'鸡蛋羹',ingredients:['鸡蛋','生抽']};
  const stock=new Set(['食用油']);
  assert.deepEqual(missingIngredients([a,b],stock),[{name:'番茄',recipes:['番茄炒蛋']},{name:'鸡蛋',recipes:['番茄炒蛋','鸡蛋羹']},{name:'生抽',recipes:['鸡蛋羹']}]);
  assert.deepEqual([...stock],['食用油']); stock.add('鸡蛋');
  assert.deepEqual(missingIngredients([a,b],stock).map(r=>r.name),['番茄','生抽']);
  assert.deepEqual(missingIngredients([],stock),[]);
});

test('购物单和推荐主料采用规范食材，排除清单标题、工具和明确可选的配料', () => {
  const avocado = records.find(r => r.name === '牛油果拉西');
  const missing = stock => missingIngredients([avocado], stock).map(r => r.name);
  assert.deepEqual(new Set(missing(new Set())), new Set(['牛油果', '原味酸奶', '蜂蜜', '冷牛奶']));
  assert.ok(avocado.main.includes('牛油果'));
  assert.ok(!missing(new Set(['牛油果'])).includes('牛油果'));
  for (const r of records) {
    assert.ok(r.main.every(n => r.ingredients.includes(n)), r.name);
    assert.ok(!r.ingredients.some(n => /^(原料|材料|食材|工具|配料|直径|微波炉|厨房用夹|密封袋|炭火)$/.test(n)), r.name);
  }
  const noodles = records.find(r => r.name === '麻辣减脂荞麦面');
  assert.ok(noodles.ingredients.some(n => n.includes('荞麦面')));
  assert.ok(noodles.ingredients.includes('火锅底料'));
});
test('步骤进度恢复过滤损坏数据、越界与重复索引', () => {
  assert.deepEqual([...checkedSteps(3,[0,0,2,3,-1,'1',null,1.5])],[0,2]);
  assert.deepEqual([...checkedSteps(3,{done:[0]})],[]); assert.deepEqual([...checkedSteps(0,[0])],[]);
});

test('清蒸鳜鱼原第9步对应当前第7步，勾选过的分组标题不计入完成数', () => {
  const sourceIndices = [1, 2, 3, 4, 5, 6, 8, 9, 10, 11];
  assert.deepEqual([...checkedSteps(10, [0, 7, 8], sourceIndices)], [6]);
  assert.equal(sourceIndices[6], 8);
});
test('时间筛选包括上界，排除未知及非正耗时，不限时间保留全部', () => {
  for(const minutes of [null,undefined,NaN,0,-5,'']) assert.equal(withinTime({minutes},20),false);
  assert.equal(withinTime({minutes:20},20),true); assert.equal(withinTime({minutes:21},20),false);
  assert.equal(withinTime({minutes:'15'},20),true); assert.equal(withinTime({minutes:null},0),true);
});
test('独立追加不参与换批候选，六道换批不重叠且不删除添加记录', () => {
  const pool=Array.from({length:20},(_,i)=>({id:i,minutes:i<15?15:90}));
  const added=new Set([6,7]),previous=pool.slice(0,6),eligible=pool.filter(r=>!added.has(r.id)&&withinTime(r,20));
  const batch=nextBatch(eligible,previous,6,()=>.5);
  assert.equal(batch.length,6); assert.ok(batch.every(r=>!added.has(r.id)&&!previous.includes(r)));
  assert.deepEqual([...added],[6,7]); assert.equal(batch.length+added.size,8);
});
