import {initPantry} from './pantry.mjs';
import {rankRecipes, currentChart} from './recommend.mjs';
import {setupReel} from './wheel.mjs';
import {extraDishes} from './dishes.mjs';
import {searchDishes} from './search.mjs';
import {noticeWriter} from './notice.mjs';
import {nextBatch} from './batch.mjs';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text) n.textContent = text;
  return n;
};
function icon(name) {
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), use = document.createElementNS(ns, 'use');
  svg.setAttribute('aria-hidden', 'true'); use.setAttribute('href', `#i-${name}`); svg.append(use); return svg;
}
function button(label, cls, action) {
  const b = el('button', cls, label); b.type = 'button'; b.onclick = action; return b;
}
const prefix = 'cookbook-lxs:';
function read(key) { try { return JSON.parse(localStorage.getItem(prefix + key)); } catch { return null; } }
function save(key, value) { try { localStorage.setItem(prefix + key, JSON.stringify(value)); return true; } catch { return false; } }
const recipes = Array.from(document.querySelectorAll('.recipe'), detail => ({
  id: detail.id, detail, name: detail.querySelector('.recipe-name').textContent.trim(),
  image: detail.querySelector('summary img'), main: detail.dataset.main.split(',').map(s => s.trim()),
  weather: detail.dataset.weather, minutes: detail.dataset.minutes, type: detail.dataset.type,
  aliases: (detail.dataset.aliases || '').split(',').filter(Boolean), sourceId: detail.dataset.sourceId
}));
const dishes = [...recipes, ...extraDishes];
const saved = read('disliked'), disliked = new Set(Array.isArray(saved) ? saved.map(id => recipes.find(r => r.sourceId === id)?.id || id).filter(id => dishes.some(r => r.id === id)) : []);
let stock = new Set(), weather = null, weekly = null, lastHidden = null;
let batch = recipes.filter(r => !disliked.has(r.id)).slice(0,6);
const search = $('dish-search');
function renderBatch() {
  const visible = new Set(batch), available = recipes.filter(r => !disliked.has(r.id));
  for (const r of recipes) {
    r.detail.hidden = !visible.has(r);
    if (r.detail.hidden) r.detail.open = false;
  }
  $('recipes').append(...batch.map(r => r.detail));
  $('change-batch').disabled = available.length <= 6;
  $('batch-note').textContent = !batch.length ? '没有可展示的菜，可到「管理不喜欢的菜」恢复。' : `本批 ${batch.length} 道图文。${available.length <= 6 ? '可换的菜不足，仍可搜索全部菜谱。' : '不想做这几道？点「换一批」。'}`;
  renderSearch();
}
function revealRecipe(r) {
  if (!batch.includes(r)) { batch = [...batch.slice(0,5), r]; renderBatch(); }
}
$('change-batch').onclick = () => {
  search.value = ''; renderSearch();
  batch = nextBatch(recipes.filter(r => !disliked.has(r.id)),batch);
  renderBatch();
  if (recipes.some(r => `#${r.id}` === location.hash && r.detail.hidden)) history.replaceState(null,'','#book');
};
const jump = r => {
  if (search.value) { search.value = ''; renderSearch(); }
  revealRecipe(r);
  r.detail.open = true; location.hash = r.id; r.detail.scrollIntoView({block:'start'});
  r.detail.querySelector('summary').focus({preventScroll:true});
};
function recipeLink(r, label) {
  const a = el('a','text-button',label); a.href = r.detail ? `#${r.id}` : r.url;
  if (r.detail) a.onclick = e => { if (!e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) { e.preventDefault(); jump(r); } };
  return a;
}
function listDishes(node, items) {
  node.replaceChildren(...items.map(r => {
    const li = el('li'), link = recipeLink(r,r.name);
    link.append(el('small','',r.detail ? '站内图文' : '源站做法 ↗')); li.append(link); return li;
  }));
}
function renderSearch() {
  const q = search.value.trim();
  $('recipes').hidden = !!q; $('all-more').hidden = !!q; $('batch-note').hidden = !!q; $('clear-search').hidden = !q;
  const matches = searchDishes(dishes,q);
  $('dish-count').textContent = !q ? `可搜 ${dishes.length} 道菜，当前展示 ${batch.length} 道图文。` : matches.length ? `找到 ${matches.length} 道菜。` : '没找到这道菜，试试简称或换个关键词。';
  listDishes($('dish-matches'),matches); $('dish-matches').hidden = !matches.length;
}
search.oninput = renderSearch;
$('clear-search').onclick = () => {search.value = ''; renderSearch(); search.focus();};
$('all-more').ontoggle = () => {if ($('all-more').open && !$('more-dishes').childElementCount) listDishes($('more-dishes'), extraDishes);};
const resetReel = setupReel($('reel-track'), $('spin'), $('result'), recipeLink, hideButton);
const preferenceNotice = noticeWriter($('notice'), () => {
  if (document.activeElement === $('undo')) ($('picks').querySelector('button,a') || $('spin')).focus({preventScroll:true});
  $('undo-row').hidden = true; lastHidden = null;
});
function meta(r) {
  const n = el('div', 'meta'); n.append(icon('time'), `${r.minutes} 分钟`, el('span','sep'), r.type); return n;
}
function reasons(item, chart) {
  const box = el('div');
  const {have, missing, fit, rank} = item;
  const text = stock.size ? (missing.length ? `还缺：${missing.join('、')}` : `主料齐了：${have.join('、')}`) : (fit || `主料：${item.recipe.main.join('、')}`);
  box.append(el('p','reason',text));
  if (stock.size && have.length && missing.length) box.append(el('p','matches',`已有：${have.join('、')}`));
  if (stock.size && fit) box.append(el('p','matches',fit));
  if (Number.isFinite(rank)) {
    const link = el('a','matches',`${chart.source}周榜第 ${rank} 名（${chart.start} 至 ${chart.end}）`);
    link.href = chart.url; box.append(link);
  }
  return box;
}
function mark(item, hide) {
  if (hide) disliked.add(item.id); else disliked.delete(item.id);
  const persisted = save('disliked', [...disliked]);
  lastHidden = hide ? item : null; $('undo-row').hidden = false; $('undo').hidden = !hide;
  preferenceNotice(hide ? `不再推荐「${item.name}」。` : `已恢复「${item.name}」。`);
  $('pref-warning').hidden = persisted;
  const fromReel = $('result').contains(document.activeElement);
  const kept = batch.filter(r => !disliked.has(r.id));
  batch = [...kept, ...recipes.filter(r => !kept.includes(r) && !disliked.has(r.id))].slice(0,6);
  renderBatch(); render(); renderChoices();
  if (hide) (fromReel ? ($('spin').disabled ? $('result').querySelector('a') : $('spin')) : $('picks').querySelector('button,a'))?.focus({preventScroll:true});
}
$('undo').onclick = () => { if (lastHidden) { mark(lastHidden, false); $('picks').querySelector('button')?.focus({preventScroll:true}); } };
function hideButton(r) {
  const b = button('', 'hide-dish', () => mark(r, true)); b.setAttribute('aria-label', `我不喜欢${r.name}`); b.title = '我不喜欢';
  b.append(icon('ban'), el('span','','我不喜欢')); return b;
}
function render() {
  const chart = currentChart(weekly), ranked = rankRecipes(recipes, stock, disliked, weather, chart).slice(0,3), picks = $('picks');
  picks.replaceChildren();
  if (!ranked.length) {
    const empty = el('div','empty','暂时没有可推荐的站内菜谱。'); const a = el('a','','管理不喜欢的菜'); a.href='#preferences'; empty.append(a); picks.append(empty); return;
  }
  const sides = el('div','picks-sub');
  for (const [i,item] of ranked.entries()) {
    const r = item.recipe, card = el('article',i ? 'side-pick' : 'hero');
    const img = r.image.cloneNode(false); img.loading = i ? 'lazy' : 'eager'; img.alt = r.name;
    if (!i) {
      const visual = el('div','hero-visual'); visual.append(img,el('span','hero-stamp','今日主推'));
      const copy = el('div','hero-copy'), actions = el('div','hero-actions');
      const go = button('看做法','primary',() => jump(r)); go.append(icon('next'));
      actions.append(go,hideButton(r)); copy.append(meta(r),el('h3','',r.name),reasons(item,chart),actions);
      card.append(visual,copy); picks.append(card);
    } else {
      const copy = el('div'); copy.append(button(r.name,'see-recipe',() => jump(r)),meta(r),reasons(item,chart));
      card.append(img,copy,hideButton(r)); sides.append(card);
    }
  }
  if (sides.childElementCount) picks.append(sides);
}
function renderChoices() {
  resetReel(dishes.filter(r => !disliked.has(r.id)));
  const list = $('excluded'); list.replaceChildren(); $('hidden-count').textContent = `（${disliked.size}）`;
  if (!disliked.size) list.textContent = '还没有不喜欢的菜。';
  for (const r of dishes.filter(r => disliked.has(r.id))) list.append(button(`恢复：${r.name}`, '', () => {
    mark(r,false); ($('excluded').querySelector('button') || $('preferences').querySelector('summary')).focus({preventScroll:true});
  }));
}
for (const id of ['today','pantry','wheel','preferences','dish-search-ui']) $(id).hidden = false;
$('interactive-help').hidden = true;
renderSearch(); renderBatch();
const today = new Date(); $('today-date').dateTime = today.toLocaleDateString('sv-SE');
$('today-date').textContent = new Intl.DateTimeFormat('zh-CN',{month:'long',day:'numeric',weekday:'long'}).format(today);
function openHash() {
  const target = document.getElementById(location.hash.slice(1));
  if (target instanceof HTMLDetailsElement) {
    if (target.classList.contains('recipe')) {
      if (search.value) {search.value = ''; renderSearch();}
      revealRecipe(recipes.find(r => r.detail === target));
    }
    target.open = true;
  }
}
window.addEventListener('hashchange', openHash); openHash();
render(); renderChoices();
initPantry($('pantry-ui'), items => {stock = new Set(items); render();});
fetch(new URL('./weekly.json',import.meta.url)).then(r => r.ok ? r.json() : null).then(data => {weekly = data; render();}).catch(() => {});

const cities = {'北京':[39.90,116.41],'上海':[31.23,121.47],'广州':[23.13,113.26],'深圳':[22.54,114.06],'杭州':[30.27,120.16],'南京':[32.06,118.80],'苏州':[31.30,120.59],'成都':[30.57,104.07],'重庆':[29.56,106.55],'武汉':[30.59,114.31],'长沙':[28.23,112.94],'西安':[34.34,108.94],'天津':[39.13,117.20],'郑州':[34.75,113.63],'青岛':[36.07,120.38],'沈阳':[41.80,123.43],'哈尔滨':[45.76,126.64],'厦门':[24.48,118.09],'福州':[26.08,119.30],'昆明':[25.04,102.72],'香港':[22.32,114.17],'台北':[25.03,121.57]};
for (const name of Object.keys(cities)) $('city').add(new Option(name,name));
let weatherRequest;
async function changeCity(city) {
  weatherRequest?.abort(); weather = null; render();
  const note = $('weather-note'); note.hidden = !city; note.replaceChildren(); if (!Object.hasOwn(cities,city)) return;
  const ui = data => {
    weather = data; const credit = el('a','','Open-Meteo'); credit.href='https://open-meteo.com/';
    note.replaceChildren(`${city} ${Math.round(data.temperature_2m)}°C · 天气来源：`,credit); render();
  };
  const valid = data => data && Number.isFinite(data.temperature_2m) && Number.isInteger(data.weather_code);
  const cache = read('weather'); if (cache?.city === city && Date.now() >= cache.at && Date.now()-cache.at < 30*60000 && valid(cache.data)) { ui(cache.data); return; }
  const controller = new AbortController(); weatherRequest = controller;
  const timer = setTimeout(() => controller.abort(),6000); note.textContent = '正在查询城市天气…';
  try {
    const [lat,lon] = cities[city];
    const response = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,weather_code`,{signal:controller.signal,referrerPolicy:'no-referrer'});
    if (!response.ok) throw Error('天气请求失败'); const {current} = await response.json();
    if (!valid(current)) throw Error('天气数据缺失');
    if ($('city').value === city && weatherRequest === controller) {save('weather',{city,at:Date.now(),data:current}); ui(current);}
  } catch {if ($('city').value === city && weatherRequest === controller) note.textContent = '暂时查不到天气，已按其他条件推荐。';}
  finally {clearTimeout(timer);}
}
$('city').onchange = () => {save('city',$('city').value); changeCity($('city').value);};
const city = read('city'); if (typeof city === 'string' && Object.hasOwn(cities,city)) { $('city').value = city; changeCity(city); }
const links = [...document.querySelectorAll('nav a')];
function activeNav() {
  const current = links.filter(a => document.querySelector(a.hash).getBoundingClientRect().top <= innerHeight*.38).at(-1) || links[0];
  for (const a of links) { if(a === current) a.setAttribute('aria-current','location'); else a.removeAttribute('aria-current'); }
}
addEventListener('scroll', activeNav, {passive:true}); activeNav();
