// 每个提示区独立计时；新消息替换旧消息，持久警告不会被旧计时器清掉。
export function noticeWriter(node, onExpire = () => {
}) {
    let timer;
    return (message, temporary = true) => {
        clearTimeout(timer);
        node.textContent = message;
        if (temporary) timer = setTimeout(() => {
            node.textContent = '';
            onExpire();
        }, 4000);
    };
}
