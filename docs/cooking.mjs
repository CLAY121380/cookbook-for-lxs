export function checkedSteps(count, saved, sourceIndices) {
    const stored = new Set(Array.isArray(saved) ? saved : []);
    const checked = new Set();
    for (let i = 0; i < count; i++) {
        if (stored.has(sourceIndices?.[i] ?? i)) checked.add(i);
    }
    return checked;
}

export function initCooking(recipe, read, save) {
    const steps = [...recipe.detail.querySelectorAll('ol > li')].filter(step => !step.closest('.source-version'));
    if (!steps.length) return;
    // 存档始终使用原文序号，分组标题不占展示序号。
    const sourceIndices = steps.map((step, i) => Number(step.dataset.stepIndex ?? i));
    const key = `steps:${recipe.id}`, checked = checkedSteps(steps.length, read(key), sourceIndices);
    const panel = document.createElement('div');
    panel.className = 'cooking-progress';
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    const warning = document.createElement('p');
    warning.className = 'feature-warning';
    warning.hidden = true;
    warning.setAttribute('role', 'status');
    const reset = document.createElement('button');
    reset.type = 'button';
    reset.textContent = '重新做这道菜';
    panel.append(status, reset, warning);
    steps[0].parentElement.before(panel);

    function render() {
        const next = steps.findIndex((_, i) => !checked.has(i));
        status.textContent = `${checked.size}/${steps.length} 步完成${next < 0 ? '，可以开饭了。' : `，下一步：第 ${next + 1} 步。`}`;
        reset.disabled = !checked.size;
        steps.forEach((step, i) => {
            step.querySelector('input').checked = checked.has(i);
            step.classList.toggle('step-done', checked.has(i));
            step.classList.toggle('step-current', i === next);
        });
    }

    function persist() {
        warning.hidden = save(key, [...checked].map(i => sourceIndices[i]));
        warning.textContent = warning.hidden ? '' : '步骤进度暂时无法保存，刷新后可能丢失。';
        render();
    }

    steps.forEach((step, i) => {
        const text = document.createElement('span');
        text.append(...step.childNodes);
        const input = document.createElement('input');
        input.type = 'checkbox';
        input.setAttribute('aria-label', `${recipe.name}第 ${i + 1} 步完成`);
        input.onchange = () => {
            if (input.checked) checked.add(i); else checked.delete(i);
            persist();
        };
        const label = document.createElement('label');
        label.append(input, text);
        step.append(label);
    });
    reset.onclick = () => {
        checked.clear();
        persist();
    };
    render();
    const jump = document.createElement('button');
    jump.type = 'button';
    jump.className = 'jump-to-steps';
    jump.textContent = '跳到做法';
    jump.onclick = () => {
        const step = steps.find((_, i) => !checked.has(i)) || steps[0];
        step.scrollIntoView({block: 'start'});
        step.querySelector('input').focus({preventScroll: true});
    };
    return jump;
}
