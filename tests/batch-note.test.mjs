import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {runInNewContext} from 'node:vm';

const source=await readFile(new URL('../docs/app.mjs',import.meta.url),'utf8');
const html=await readFile(new URL('../docs/index.html',import.meta.url),'utf8');
const render=source.slice(source.indexOf('function renderSearch()'),source.indexOf('search.oninput = renderSearch;'));

function message({query='',count=374,batchCount=6,addedCount=1,eligibleCount=20,matches=[]}={}){
  const nodes=new Map();
  const get=id=>{if(!nodes.has(id))nodes.set(id,{});return nodes.get(id);};
  const recipes=Array.from({length:count},(_,i)=>({id:i}));
  runInNewContext(render+'\nrenderSearch();',{
    $:get,search:{value:query},dishes:recipes,recipes,
    batch:recipes.slice(0,batchCount),added:new Set(recipes.slice(0,addedCount).map(r=>r.id)),
    timeLimit:0,withinTime:()=>true,searchDishes:()=>matches,
    eligible:()=>recipes.slice(0,eligibleCount),listDishes:()=>{}
  });
  return get('dish-count').textContent;
}

test('换批提示并入数量行，不再渲染独立提示行',()=>{
  assert.equal(message(),'可搜 374 道菜，本批 6 道，另加 1 道。不想做这几道？点「换一批」。');
  assert.doesNotMatch(html,/id="batch-note"/);
  assert.doesNotMatch(source,/\$\('batch-note'\)/);
});

test('候选不足和无候选提示仍在数量行，搜索结果不加换批提示',()=>{
  assert.equal(message({eligibleCount:6}),'可搜 374 道菜，本批 6 道，另加 1 道。候选不足，按实际数量展示。');
  assert.equal(message({batchCount:0,eligibleCount:0}),'可搜 374 道菜，本批 0 道，另加 1 道。本批没有符合条件的菜，可取消时间筛选或恢复不喜欢的菜。');
  assert.equal(message({query:'番茄',matches:[{}]}),'找到 1 道菜，点「添加」另行追加。');
  assert.equal(message({query:'不存在'}),'当前条件下没找到这道菜，试试其他关键词或取消时间筛选。');
});
