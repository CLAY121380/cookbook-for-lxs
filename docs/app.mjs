import {initPantry} from './pantry.mjs';
import {currentChart, dailyPicks, nextMidnightDelay, rankRecipes} from './recommend.mjs';
import {setupReel} from './wheel.mjs';
import {extraDishes} from './dishes.mjs';
import {matchesRecipeFilters, searchDishes, syncRecipeFilters} from './search.mjs';
import {noticeWriter} from './notice.mjs';
import {nextBatch} from './batch.mjs';
import {missingIngredients} from './shopping.mjs';
import {initCooking} from './cooking.mjs';
import {makeRecipe} from './recipe-view.mjs';

const $ = id => document.getElementById(id);
const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
};

function icon(name) {
    const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'),
        use = document.createElementNS(ns, 'use');
    svg.setAttribute('aria-hidden', 'true');
    use.setAttribute('href', `#i-${name}`);
    svg.append(use);
    return svg;
}

function button(label, cls, action) {
    const b = el('button', cls, label);
    b.type = 'button';
    b.onclick = action;
    return b;
}

const prefix = 'cookbook-lxs:';

function read(key) {
    try {
        return JSON.parse(localStorage.getItem(prefix + key));
    } catch {
        return null;
    }
}

function save(key, value) {
    try {
        localStorage.setItem(prefix + key, JSON.stringify(value));
        return true;
    } catch {
        return false;
    }
}

const recipes = Array.from(document.querySelectorAll('.recipe'), detail => {
    const ingredients = Array.from(detail.querySelectorAll('.ingredient-list [data-ingredient]'), li => li.dataset.ingredient);
    return {
        id: detail.id,
        detail,
        name: detail.querySelector('.recipe-name').textContent.trim(),
        image: detail.querySelector('summary img'),
        main: detail.dataset.main.split(',').map(s => s.trim()).filter(n => ingredients.includes(n)),
        ingredients,
        weather: detail.dataset.weather,
        minutes: Number(detail.dataset.minutes),
        type: detail.dataset.type,
        course: detail.dataset.course,
        diet: detail.dataset.diet,
        aliases: (detail.dataset.aliases || '').split(',').filter(Boolean),
        sourceId: detail.dataset.sourceId
    };
});
try {
    const response = await fetch(new URL('./recipes.json', import.meta.url));
    if (!response.ok) throw Error();
    const data = await response.json();
    const index = new Map(extraDishes.map(d => [d.id, d]));
    if (!Array.isArray(data) || data.length !== index.size || data.some(r => !index.has(r.id) || !Array.isArray(r.sections) || !Array.isArray(r.ingredients))) throw Error();
    recipes.push(...data.map(r => {
        const {aliases, course, diet} = index.get(r.id);
        return makeRecipe({...r, course, diet}, aliases);
    }));
    const missing = recipes.filter(r => !r.image).length;
    const illustrations = recipes.filter(r => r.image && r.imageCredit?.kind === 'illustration').length;
    if (missing || illustrations) {
        $('catalog-warning').hidden = false;
        $('catalog-warning').className = missing ? 'feature-warning' : 'search-note';
    }
} catch {
    $('catalog-warning').hidden = false;
    $('catalog-warning').textContent = '完整菜谱暂时未能加载，保留默认图文和原文链接；刷新可重试。';
}
const dishes = [...recipes, ...extraDishes.filter(d => !recipes.some(r => r.id === d.id))];
const saved = read('disliked'),
    disliked = new Set(Array.isArray(saved) ? saved.map(id => recipes.find(r => r.sourceId === id)?.id || id).filter(id => dishes.some(r => r.id === id)) : []);

function savedIds(key) {
    const ids = read(key);
    return new Set(Array.isArray(ids) ? ids.filter(id => recipes.some(r => r.id === id)) : []);
}

const added = savedIds('added:v1'), shopping = savedIds('shopping:v1');
let stock = new Set(), weather = null, weekly = null, lastHidden = null, pantryApi;
const filterControls = {time: $('time-limit'), course: $('course-filter'), diet: $('diet-filter')};
let filters = syncRecipeFilters(filterControls);
const fitsFilters = recipe => matchesRecipeFilters(recipe, filters);
const search = $('dish-search'), warningKeys = new Set();
const writeFeatureNotice = noticeWriter($('feature-notice'), () => {
    $('feature-notice').hidden = true;
});
const writeShoppingNotice = noticeWriter($('shopping-notice'));

function featureNotice(text) {
    $('feature-notice').hidden = false;
    writeFeatureNotice(text);
}

function persistIds(key, ids) {
    if (save(key, [...ids])) warningKeys.delete(key); else warningKeys.add(key);
    $('feature-warning').hidden = !warningKeys.size;
    $('feature-warning').textContent = warningKeys.size ? '浏览器暂时无法保存添加的菜或购物单，本次仍可操作，刷新后可能丢失。' : '';
}

const eligible = () => recipes.filter(r => r.image && !disliked.has(r.id) && !added.has(r.id) && fitsFilters(r));
let batch = [], preview = null;

function renderBatch() {
    const available = eligible(), visible = new Set(batch);
    const additions = recipes.filter(r => added.has(r.id) && fitsFilters(r));
    for (const r of recipes) {
        r.detail.hidden = r !== preview && !visible.has(r) && !additions.includes(r);
        if (r.detail.hidden) r.detail.open = false;
        r.detail.dataset.displayGroup = r === preview ? 'preview' : added.has(r.id) ? 'added' : 'batch';
        r.previewAdd.hidden = r !== preview || added.has(r.id) || visible.has(r);
    }
    $('recipes').append(...batch.filter(r => r !== preview).map(r => r.detail));
    $('added-recipes').append(...additions.filter(r => r !== preview).map(r => r.detail));
    const holder = $('recipe-preview');
    holder.hidden = !preview;
    if (holder.firstElementChild !== (preview?.detail ?? null)) {
        holder.replaceChildren(...(preview ? [preview.detail] : []));
    }
    $('added-count').textContent = `（展示 ${additions.length} / 已添加 ${added.size}）`;
    $('change-batch').disabled = available.length <= 6;
    for (const r of recipes) r.removeAddedButton.hidden = !added.has(r.id);
    renderSearch();
}

function addRecipe(r) {
    if (batch.includes(r) || added.has(r.id)) return;
    added.add(r.id);
    persistIds('added:v1', added);
    preview = fitsFilters(r) ? null : r;
    search.value = '';
    renderBatch();
    featureNotice(`已添加「${r.name}」，原来六道不变。`);
    r.detail.scrollIntoView({block: 'start'});
    r.detail.querySelector('summary').focus({preventScroll: true});
}

function revealRecipe(r) {
    const inList = fitsFilters(r) && (batch.includes(r) || added.has(r.id));
    preview = inList && !search.value.trim() ? null : r;
    renderBatch();
    r.detail.open = true;
    r.detail.scrollIntoView({block: 'start'});
    r.detail.querySelector('summary').focus({preventScroll: true});
}

function dismissPreview() {
    if (preview && location.hash.slice(1) === preview.detail.id) history.replaceState(null, '', '#book');
    preview = null;
}

function changeBatch(previous = batch) {
    batch = nextBatch(eligible(), previous, 6, Math.random, stock);
    renderBatch();
}

$('change-batch').onclick = () => {
    dismissPreview();
    search.value = '';
    changeBatch();
    if (recipes.some(r => `#${r.detail.id}` === location.hash && r.detail.hidden)) history.replaceState(null, '', '#book');
};
const jump = r => {
    if (location.hash.slice(1) !== r.detail.id) history.pushState(null, '', '#' + r.detail.id);
    revealRecipe(r);
};

function recipeLink(r, label) {
    const a = el('a', 'text-button', label);
    a.href = r.detail ? `#${r.detail.id}` : r.url;
    if (r.detail) a.onclick = e => {
        if (!e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) {
            e.preventDefault();
            jump(r);
        }
    };
    return a;
}

function listDishes(node, items) {
    node.replaceChildren(...items.map(r => {
        const li = el('li'), link = recipeLink(r, r.name);
        link.append(el('small', '', r.detail ? (r.imageCredit?.kind === 'illustration' ? '原创插图 · 非实拍' : r.image ? '站内图文' : '站内做法 · 照片待补') : '源站做法 ↗'));
        li.append(link);
        if (r.detail) {
            const exists = batch.includes(r) || added.has(r.id);
            const add = button(added.has(r.id) ? '已添加' : batch.includes(r) ? '已在本批' : '添加', 'add-dish', () => addRecipe(r));
            add.disabled = exists;
            add.setAttribute('aria-label', `${exists ? '已展示' : '添加'}${r.name}${exists ? '' : '到页面'}`);
            li.append(add);
        }
        return li;
    }));
}

function renderSearch() {
    const q = search.value.trim(), pool = dishes.filter(fitsFilters);
    $('recipes').hidden = !!q;
    $('all-more').hidden = !!q;
    $('clear-search').hidden = !q;
    $('added-section').hidden = !!q || !recipes.some(r => added.has(r.id) && fitsFilters(r));
    const matches = searchDishes(pool, q),
        displayedAdded = recipes.filter(r => added.has(r.id) && fitsFilters(r)).length;
    const batchHint = !batch.length ? '本批没有符合条件的菜，可放宽筛选或恢复不喜欢的菜。' : eligible().length <= 6 ? '候选不足，按实际数量展示。' : '不想做这几道？点「换一批」。';
    $('dish-count').textContent = !q ? `可搜 ${pool.length} 道菜，本批 ${batch.length} 道，另加 ${displayedAdded} 道。${batchHint}` : matches.length ? `找到 ${matches.length} 道菜，点「添加」另行追加。` : '当前条件下没找到这道菜，试试其他关键词或放宽筛选。';
    listDishes($('dish-matches'), matches);
    $('dish-matches').hidden = !matches.length;
    if ($('all-more').open) listDishes($('more-dishes'), pool);
}

search.oninput = () => {
    if (preview) { dismissPreview(); renderBatch(); }
    else renderSearch();
};
$('clear-search').onclick = () => {
    search.value = '';
    search.oninput();
    search.focus();
};
$('all-more').ontoggle = () => {
    if ($('all-more').open) listDishes($('more-dishes'), dishes.filter(fitsFilters));
};
function applyFilters(event) {
    dismissPreview();
    filters = syncRecipeFilters(filterControls, event.currentTarget);
    changeBatch([]);
    render();
    renderChoices();
    const unknown = recipes.filter(r => !Number.isFinite(r.minutes) || r.minutes <= 0).length;
    $('time-note').textContent = filters.minutes ? `已筛选约 ${filters.minutes} 分钟内的菜，${unknown} 道未提供总耗时的菜不进入限时结果。放宽筛选可恢复显示已添加的菜。` : '总耗时未知的菜不进入限时结果。';
}
for (const control of Object.values(filterControls)) control.onchange = applyFilters;

function renderShopping() {
    const selected = recipes.filter(r => shopping.has(r.id)), needed = missingIngredients(selected, stock);
    $('shopping-dishes').replaceChildren(...selected.map(r => {
        const li = el('li');
        li.append(recipeLink(r, r.name), button(`移除${r.name}`, 'text-button', () => toggleShopping(r)));
        return li;
    }));
    $('shopping-empty').textContent = !selected.length ? '还没选菜。展开菜谱，点「加入购物单」。' : needed.length ? `缺少 ${needed.length} 种必备食材，重量以各道菜的用量为准。` : '所选菜的必备食材都已记入库存，仍请核对用量和可选配料。';
    $('shopping-items').replaceChildren(...needed.map(item => {
        const li = el('li'), copy = el('div');
        copy.append(el('strong', '', item.name), el('small', '', `用于：${item.recipes.join('、')}`));
        const bought = button('已买', '', () => {
            const error = pantryApi.add(item.name);
            $('shopping-warning').hidden = !error && !pantryApi.warning;
            $('shopping-warning').textContent = error || pantryApi.warning;
            if (!error) {
                renderShopping();
                writeShoppingNotice(`已买${item.name}，已加入现有食材。`);
                ($('shopping-items').querySelector('button') || $('shopping')).focus({preventScroll: true});
            }
        });
        bought.disabled = !pantryApi;
        bought.setAttribute('aria-label', `已买${item.name}，加入现有食材`);
        li.append(copy, bought);
        return li;
    }));
    for (const r of recipes) {
        r.shoppingButton.textContent = shopping.has(r.id) ? '移出购物单' : '加入购物单';
        r.shoppingButton.setAttribute('aria-label', `${r.shoppingButton.textContent}：${r.name}`);
    }
}

function toggleShopping(r) {
    if (shopping.has(r.id)) shopping.delete(r.id); else shopping.add(r.id);
    persistIds('shopping:v1', shopping);
    renderShopping();
    featureNotice(shopping.has(r.id) ? `「${r.name}」已加入购物单。` : `「${r.name}」已移出购物单。`);
    writeShoppingNotice(shopping.has(r.id) ? `已选择${r.name}。` : `已移除${r.name}。`);
}

for (const r of recipes) {
    const jumpToSteps = initCooking(r, read, save);
    const actions = el('div', 'recipe-actions');
    r.previewAdd = button('添加', '', () => addRecipe(r));
    r.previewAdd.hidden = true;
    r.previewAdd.setAttribute('aria-label', '添加' + r.name + '到菜谱本');
    r.shoppingButton = button('加入购物单', '', () => toggleShopping(r));
    const seeShopping = el('a', 'text-button', '查看购物单');
    seeShopping.href = '#shopping';
    r.removeAddedButton = button('移除添加', '', () => {
        added.delete(r.id);
        persistIds('added:v1', added);
        renderBatch();
        featureNotice(`已移除添加的「${r.name}」。`);
        $('change-batch').focus({preventScroll: true});
    });
    r.removeAddedButton.setAttribute('aria-label', `移除添加的${r.name}`);
    r.removeAddedButton.hidden = !added.has(r.id);
    if (jumpToSteps) actions.append(jumpToSteps);
    actions.append(r.previewAdd, r.shoppingButton, seeShopping, r.removeAddedButton);
    r.detail.querySelector('summary').after(actions);
}
const resetReel = setupReel($('reel-track'), $('spin'), $('result'), recipeLink, hideButton);
const preferenceNotice = noticeWriter($('notice'), () => {
    if (document.activeElement === $('undo')) ($('picks').querySelector('button,a') || $('spin')).focus({preventScroll: true});
    $('undo-row').hidden = true;
    lastHidden = null;
});

function meta(r) {
    const n = el('div', 'meta');
    n.append(icon('time'), r.minutes ? `约 ${r.minutes} 分钟` : '总耗时未知', el('span', 'sep'), r.type);
    if (r.imageCredit?.kind === 'illustration') {
        n.append(el('span', '', '原创插图 · 非实拍'));
        n.style.flexWrap = 'wrap';
    }
    return n;
}

function reasons(item, chart) {
    const box = el('div'), {have, missing, fit, rank} = item;
    const text = stock.size ? (missing.length ? `还缺：${missing.join('、')}` : `主料齐了：${have.join('、')}`) : (fit || `主料：${item.recipe.main.join('、')}`);
    box.append(el('p', 'reason', text));
    if (stock.size && have.length && missing.length) box.append(el('p', 'matches', `已有：${have.join('、')}`));
    if (stock.size && fit) box.append(el('p', 'matches', fit));
    if (Number.isFinite(rank)) {
        const link = el('a', 'matches', `${chart.source}周榜第 ${rank} 名（${chart.start} 至 ${chart.end}）`);
        link.href = chart.url;
        box.append(link);
    }
    return box;
}

function mark(item, hide) {
    if (hide) disliked.add(item.id); else disliked.delete(item.id);
    const persisted = save('disliked', [...disliked]);
    lastHidden = hide ? item : null;
    $('undo-row').hidden = false;
    $('undo').hidden = !hide;
    preferenceNotice(hide ? `不再推荐「${item.name}」。` : `已恢复「${item.name}」。`);
    $('pref-warning').hidden = persisted;
    const fromReel = $('result').contains(document.activeElement), available = eligible();
    const kept = batch.filter(r => available.includes(r));
    batch = [...kept, ...available.filter(r => !kept.includes(r))].slice(0, 6);
    renderBatch();
    render();
    renderChoices();
    if (hide) (fromReel ? ($('spin').disabled ? $('result').querySelector('a') : $('spin')) : $('picks').querySelector('button,a'))?.focus({preventScroll: true});
}

$('undo').onclick = () => {
    if (lastHidden) {
        mark(lastHidden, false);
        $('picks').querySelector('button')?.focus({preventScroll: true});
    }
};

function hideButton(r) {
    const b = button('', 'hide-dish', () => mark(r, true));
    b.setAttribute('aria-label', `我不喜欢${r.name}`);
    b.title = '我不喜欢';
    b.append(icon('ban'), el('span', '', '我不喜欢'));
    return b;
}

function render() {
    const today = new Date();
    $('today-date').dateTime = today.toLocaleDateString('sv-SE');
    $('today-date').textContent = new Intl.DateTimeFormat('zh-CN', {
        month: 'long',
        day: 'numeric',
        weekday: 'long'
    }).format(today);
    const chart = currentChart(weekly, today.getTime());
    const ranked = rankRecipes(recipes.filter(r => r.image && fitsFilters(r)), stock, disliked, weather, chart);
    const selected = dailyPicks(ranked, today);
    const picks = $('picks'), note = $('pick-note');
    if (!stock.size) note.textContent = '添加手边的食材可更新推荐。空库存时每天 00:00 轮换。';
    else if (selected.length && !selected[0].have.length) note.textContent = '当前没有符合筛选条件的菜用到这些主料，先看看每日推荐。';
    else note.textContent = '按已有食材推荐，主料齐全的菜优先。';
    picks.replaceChildren();
    if (!selected.length) {
        const empty = el('div', 'empty', '暂时没有符合条件的有图菜谱，可放宽筛选或恢复不喜欢的菜。');
        const a = el('a', '', '管理不喜欢的菜');
        a.href = '#preferences';
        empty.append(a);
        picks.append(empty);
        return;
    }
    const sides = el('div', 'picks-sub');
    for (const [i, item] of selected.entries()) {
        const r = item.recipe, card = el('article', i ? 'side-pick' : 'hero');
        const img = r.image.cloneNode(false);
        img.loading = i ? 'lazy' : 'eager';
        img.alt = r.name;
        if (!i) {
            const visual = el('div', 'hero-visual');
            visual.append(img, el('span', 'hero-stamp', '今日主推'));
            const copy = el('div', 'hero-copy'), actions = el('div', 'hero-actions');
            const go = button('看做法', 'primary', () => jump(r));
            go.append(icon('next'));
            actions.append(go, hideButton(r));
            copy.append(meta(r), el('h3', '', r.name), reasons(item, chart), actions);
            card.append(visual, copy);
            picks.append(card);
        } else {
            const copy = el('div');
            copy.append(button(r.name, 'see-recipe', () => jump(r)), meta(r), reasons(item, chart));
            card.append(img, copy, hideButton(r));
            sides.append(card);
        }
    }
    if (sides.childElementCount) picks.append(sides);
}

function renderChoices() {
    resetReel(dishes.filter(r => !disliked.has(r.id) && fitsFilters(r)));
    const list = $('excluded');
    list.replaceChildren();
    $('hidden-count').textContent = `（${disliked.size}）`;
    if (!disliked.size) list.textContent = '还没有不喜欢的菜。';
    for (const r of dishes.filter(r => disliked.has(r.id))) list.append(button(`恢复：${r.name}`, '', () => {
        mark(r, false);
        ($('excluded').querySelector('button') || $('preferences').querySelector('summary')).focus({preventScroll: true});
    }));
}

let dailyRefreshTimer;

function refreshDailyPicks() {
    clearTimeout(dailyRefreshTimer);
    render();
    dailyRefreshTimer = setTimeout(refreshDailyPicks, nextMidnightDelay());
}

document.addEventListener('visibilitychange', () => {
    if (!document.hidden) refreshDailyPicks();
});
window.addEventListener('focus', refreshDailyPicks);

function openHash() {
    const hash = location.hash.slice(1), recipe = recipes.find(r => r.detail.id === hash);
    if (recipe) {
        revealRecipe(recipe);
    } else {
        if (preview) { dismissPreview(); renderBatch(); }
        const target = document.getElementById(hash);
        if (target instanceof HTMLDetailsElement) target.open = true;
    }
}

pantryApi = await initPantry($('pantry-ui'), items => {
    stock = new Set(items);
    changeBatch([]);
    refreshDailyPicks();
    renderShopping();
});
for (const id of ['today', 'pantry', 'shopping', 'wheel', 'preferences', 'dish-search-ui']) $(id).hidden = false;
$('interactive-help').hidden = true;
window.addEventListener('hashchange', openHash);
openHash();
renderChoices();
renderShopping();
fetch(new URL('./weekly.json', import.meta.url)).then(r => r.ok ? r.json() : null).then(data => {
    weekly = data;
    render();
}).catch(() => {
});

const cities = {
    '北京': [39.90, 116.41],
    '上海': [31.23, 121.47],
    '广州': [23.13, 113.26],
    '深圳': [22.54, 114.06],
    '杭州': [30.27, 120.16],
    '南京': [32.06, 118.80],
    '苏州': [31.30, 120.59],
    '成都': [30.57, 104.07],
    '重庆': [29.56, 106.55],
    '武汉': [30.59, 114.31],
    '长沙': [28.23, 112.94],
    '西安': [34.34, 108.94],
    '天津': [39.13, 117.20],
    '郑州': [34.75, 113.63],
    '青岛': [36.07, 120.38],
    '沈阳': [41.80, 123.43],
    '哈尔滨': [45.76, 126.64],
    '厦门': [24.48, 118.09],
    '福州': [26.08, 119.30],
    '昆明': [25.04, 102.72],
    '香港': [22.32, 114.17],
    '台北': [25.03, 121.57]
};
for (const name of Object.keys(cities)) $('city').add(new Option(name, name));
let weatherRequest;

async function changeCity(city) {
    weatherRequest?.abort();
    weather = null;
    render();
    const note = $('weather-note');
    note.hidden = !city;
    note.replaceChildren();
    if (!Object.hasOwn(cities, city)) return;
    const ui = data => {
        weather = data;
        const credit = el('a', '', 'Open-Meteo');
        credit.href = 'https://open-meteo.com/';
        note.replaceChildren(`${city} ${Math.round(data.temperature_2m)}°C · 天气来源：`, credit);
        render();
    };
    const valid = data => data && Number.isFinite(data.temperature_2m) && Number.isInteger(data.weather_code);
    const cache = read('weather');
    if (cache?.city === city && Date.now() >= cache.at && Date.now() - cache.at < 30 * 60000 && valid(cache.data)) {
        ui(cache.data);
        return;
    }
    const controller = new AbortController();
    weatherRequest = controller;
    const timer = setTimeout(() => controller.abort(), 6000);
    note.textContent = '正在查询城市天气…';
    try {
        const [lat, lon] = cities[city];
        const response = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,weather_code`, {
            signal: controller.signal,
            referrerPolicy: 'no-referrer'
        });
        if (!response.ok) throw Error('天气请求失败');
        const {current} = await response.json();
        if (!valid(current)) throw Error('天气数据缺失');
        if ($('city').value === city && weatherRequest === controller) {
            save('weather', {city, at: Date.now(), data: current});
            ui(current);
        }
    } catch {
        if ($('city').value === city && weatherRequest === controller) note.textContent = '暂时查不到天气，已按其他条件推荐。';
    } finally {
        clearTimeout(timer);
    }
}

$('city').onchange = () => {
    save('city', $('city').value);
    changeCity($('city').value);
};
const city = read('city');
if (typeof city === 'string' && Object.hasOwn(cities, city)) {
    $('city').value = city;
    changeCity(city);
}
const links = [...document.querySelectorAll('nav a')];

function activeNav() {
    const current = links.filter(a => document.querySelector(a.hash).getBoundingClientRect().top <= innerHeight * .38).at(-1) || links[0];
    for (const a of links) {
        if (a === current) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current');
    }
}

addEventListener('scroll', activeNav, {passive: true});
activeNav();
