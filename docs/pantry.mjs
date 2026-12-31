import {noticeWriter} from './notice.mjs';

const STORE = 'cookbook-lxs:pantry:v1';
const MAX_NAME = 24, MAX_ITEMS = 256, MAX_STORED = 65536;
const UNSAVED = '浏览器无法保存清单。仍可添加和移除，刷新后可能不会保留本次更改。';
const clean = text => typeof text === 'string' && text.length <= MAX_STORED && !/[\u0000-\u001f\u007f]/u.test(text)
    ? text.normalize('NFKC').trim().replace(/\s+/gu, ' ') : '';

export function createPantry(catalog, host = globalThis) {
    const rows = Object.values(catalog).flat();
    const canonical = new Map();
    for (const row of rows) for (const word of row) canonical.set(word.toLowerCase(), row[0]);
    const selected = new Map();
    let warning = '', storage = null;

    function insert(raw) {
        const text = clean(raw);
        if (!text || text.length > MAX_NAME) return `请输入 1 至 ${MAX_NAME} 个字符的食材名。`;
        const name = canonical.get(text.toLowerCase()) ?? text;
        const id = name.toLowerCase();
        if (selected.has(id)) return `清单中已有${selected.get(id)}。`;
        if (selected.size >= MAX_ITEMS) return `最多可选 ${MAX_ITEMS} 种，请先移除不用的食材。`;
        selected.set(id, name);
        return '';
    }

    let raw;
    try {
        const store = host.localStorage;
        raw = store.getItem(STORE);
        storage = store;
    } catch {
        warning = UNSAVED;
    }
    if (raw != null) {
        try {
            const names = raw.length <= MAX_STORED && JSON.parse(raw);
            if (!Array.isArray(names)) throw Error();
            for (const name of names.slice(0, MAX_ITEMS)) insert(name);
        } catch {
            warning = '原有清单无法读取；下次增删时将保存新清单。';
        }
    }

    function save() {
        if (!storage) return;
        try {
            storage.setItem(STORE, JSON.stringify([...selected.values()]));
            warning = '';
        } catch {
            warning = UNSAVED;
        }
    }

    return {
        get names() {
            return [...selected.values()];
        },
        get warning() {
            return warning;
        },
        add(raw) {
            const error = insert(raw);
            if (!error) save();
            return error;
        },
        remove(name) {
            if (!selected.delete(clean(name).toLowerCase())) return false;
            save();
            return true;
        },
        search(raw) {
            const q = clean(raw).toLowerCase();
            return q ? rows.filter(row => row.some(word => word.toLowerCase().includes(q))) : [];
        }
    };
}

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = `pantry-${className}`;
    if (text !== undefined) node.textContent = text;
    return node;
}

export async function initPantry(root, onChange) {
    const status = el('p', 'status', '正在读取食材…');
    status.setAttribute('role', 'status');
    const writeStatus = noticeWriter(status);
    root.replaceChildren(status);
    let catalog = {}, model, catalogWarning = '';
    try {
        const response = await fetch(new URL('./ingredients.json', import.meta.url));
        if (!response.ok) throw Error();
        catalog = await response.json();
        model = createPantry(catalog);
    } catch {
        catalog = {};
        model = createPantry(catalog);
        catalogWarning = '常见食材未能加载，仍可输入完整名称添加。';
    }

    const form = el('form', 'form'), label = el('label', '', '食材名称');
    const input = el('input');
    input.type = 'search';
    input.maxLength = MAX_NAME;
    input.autocomplete = 'off';
    input.placeholder = '每次添加一种，例如鸡蛋';
    input.enterKeyHint = 'done';
    const submit = el('button', '', '添加');
    submit.type = 'submit';
    label.append(input);
    form.append(label, submit);

    const browser = el('details', 'browser'), summary = el('summary');
    const groups = el('div'), results = el('div', 'options');
    browser.append(summary, groups, results);
    const optionButtons = new Map();

    function option(name, title = name) {
        const b = el('button');
        b.type = 'button';
        b.dataset.name = name;
        b.textContent = title;
        return b;
    }

    for (const [category, rows] of Object.entries(catalog)) {
        const group = el('details', 'group'), options = el('div', 'options');
        for (const [name] of rows) {
            const b = option(name);
            optionButtons.set(name, b);
            options.append(b);
        }
        group.append(el('summary', '', `${category}（${rows.length}）`), options);
        groups.append(group);
    }
    const selected = el('section', 'selected'), heading = el('h3'), chips = el('ul', 'chips');
    const empty = el('p', '', '还没有食材。输入名称，或展开分类选择。');
    selected.append(heading, empty, chips);
    const warning = el('p', 'warning');
    warning.setAttribute('role', 'status');

    function filter() {
        const q = clean(input.value).toLowerCase(), matches = model.search(q);
        groups.hidden = !!q;
        results.hidden = !q;
        browser.open = !!q;
        summary.textContent = q ? `搜索结果（${matches.length}）` : '按分类选食材';
        results.replaceChildren();
        const have = new Set(model.names);
        for (const [name, ...aliases] of matches) {
            const alias = !name.toLowerCase().includes(q) && aliases.find(a => a.toLowerCase().includes(q));
            const b = option(name, alias ? `${name}（${alias}）` : name);
            if (have.has(name)) {
                b.textContent += ' · 已选';
                b.disabled = true;
            }
            results.append(b);
        }
        if (q && !matches.length) results.append(el('p', '', '没有匹配项，点「添加」可记为自定义食材。'));
        browser.hidden = !optionButtons.size;
        writeStatus(q && optionButtons.size ? `找到 ${matches.length} 种食材。` : '', false);
    }

    function render() {
        const names = model.names, have = new Set(names);
        heading.textContent = `已有食材（${names.length}）`;
        empty.hidden = !!names.length;
        chips.hidden = !names.length;
        chips.replaceChildren();
        for (const name of names) {
            const li = el('li'), b = option(name, `${name} ×`);
            b.setAttribute('aria-label', `移除${name}`);
            li.append(b);
            chips.append(li);
        }
        for (const [name, b] of optionButtons) {
            b.setAttribute('aria-disabled', String(have.has(name)));
            b.textContent = have.has(name) ? `${name} · 已选` : name;
        }
        warning.textContent = [catalogWarning, model.warning].filter(Boolean).join(' ');
        warning.hidden = !warning.textContent;
        onChange(names);
    }

    function add(name, fromField) {
        const error = model.add(name);
        if (error) {
            writeStatus(error, false);
            return;
        }
        if (fromField) {
            input.value = '';
            filter();
            input.focus();
        }
        render();
        writeStatus(`已添加${model.names.at(-1)}。`);
    }

    form.addEventListener('submit', event => {
        event.preventDefault();
        add(input.value, true);
    });
    input.addEventListener('input', filter);
    browser.addEventListener('click', event => {
        const b = event.target.closest('button[data-name]');
        if (b && b.getAttribute('aria-disabled') !== 'true') add(b.dataset.name, results.contains(b));
    });
    chips.addEventListener('click', event => {
        const b = event.target.closest('button[data-name]');
        if (!b || !model.remove(b.dataset.name)) return;
        const index = [...chips.children].indexOf(b.parentElement);
        if (input.value) filter();
        render();
        (chips.children[Math.min(index, chips.children.length - 1)]?.firstElementChild ?? input).focus();
        writeStatus(`已移除${b.dataset.name}。`);
    });
    root.replaceChildren(form, browser, status, warning, selected);
    filter();
    render();
    return {
        get warning() {
            return model.warning;
        },
        add(name) {
            const error = model.add(name);
            if (error) return error;
            filter();
            render();
            writeStatus(`已添加${model.names.at(-1)}。`);
            return '';
        }
    };
}
