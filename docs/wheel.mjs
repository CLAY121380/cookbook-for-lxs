// 中奖菜只抽一次。滚动经过的菜按目录顺序填充，不再参与抽取。
export function drawReel(choices, random = Math.random()) {
    if (!choices.length) return null;
    const n = choices.length, index = Math.floor(random * n);
    const at = i => choices[((i % n) + n) % n];
    const travel = Math.min(16, n * 2);
    return {winner: choices[index], rows: Array.from({length: travel + 2}, (_, k) => at(index - travel + k))};
}

export function setupReel(track, button, result, recipeLink, hideButton) {
    let choices = [], shown = [], animation;

    function paint(rows) {
        shown = rows;
        track.replaceChildren(...rows.map(r => {
            const row = document.createElement('span');
            row.textContent = r.name;
            return row;
        }));
    }

    function announce(dish) {
        const link = recipeLink(dish, dish.detail ? '看站内做法' : '看源站做法');
        result.replaceChildren(`这顿就吃「${dish.name}」`, link, hideButton(dish));
    }

    button.onclick = () => {
        if (button.disabled || !choices.length) return;
        const {winner, rows} = drawReel(choices);
        const stop = () => {
            paint(rows.slice(-3));
            announce(winner);
            button.disabled = false;
        };
        if (choices.length === 1 || matchMedia('(prefers-reduced-motion: reduce)').matches || !track.animate) {
            stop();
            return;
        }
        button.disabled = true;
        result.textContent = '正在选菜…';
        paint([...shown, ...rows]);
        const distance = (shown.length - 3) * track.firstElementChild.getBoundingClientRect().height;
        animation = track.animate([{transform: 'translateY(0)'}, {transform: `translateY(-${distance}px)`}], {
            duration: 1650, easing: 'cubic-bezier(.18,.55,.16,1)'
        });
        animation.onfinish = () => {
            animation = null;
            stop();
        };
    };
    return next => {
        if (animation) {
            animation.onfinish = null;
            animation.cancel();
            animation = null;
        }
        choices = next;
        button.disabled = next.length < 2;
        if (!next.length) {
            paint([]);
            const a = document.createElement('a');
            a.href = '#preferences';
            a.textContent = '管理不喜欢的菜';
            result.replaceChildren('没有可选的菜。', a);
            return;
        }
        paint(next.length === 1 ? [{name: ''}, next[0], {name: ''}] : [next.at(-1), next[0], next[1]]);
        if (next.length === 1) announce(next[0]); else result.textContent = `${next.length} 道候选，不包含你标记为不喜欢的菜。`;
    };
}
