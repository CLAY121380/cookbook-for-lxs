"""离线补齐 HowToCook 快照；保留已有正文、配图和偏好 ID，不执行上游代码。"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://github.com/Anduin2017/HowToCook/blob/'
NATIVE_VERSIONS = {
    'vegetable_dish/西红柿炒鸡蛋.md': 'tomato-eggs',
    'meat_dish/麻婆豆腐/麻婆豆腐.md': 'mapo-tofu',
}
# 这些原文混有过程图，明确选取成品，不以文件顺序猜测。
UNSUITABLE_IMAGES = {'泰国手标红茶':'上游仅有茶粉包装照，非冲泡成品', '扬州炒饭':'上游仅有混合蔬菜包装照，非炒饭成品'}
FINISHED_IMAGES = {
    '冬瓜酿肉': '冬瓜酿肉成品.jpg', '卤菜': '卤牛肉.jpeg',
    '桂林十八酿': '苦瓜酿.png', '湘祁米夫鸭': '湘祁米夫鸭.jpg',
    '田螺酿': '成品.jpeg', '香辣鸡爪煲': 'result2.jpg',
    '意式肉酱面': 'final.jpg', '茄子肉煎饼': '茄子肉煎饼.jpg',
    '芹菜拌茶树菇': '芹菜拌茶树菇.jpg', '酒酿醪糟': '酒酿醪糟.jpeg',
    '阳朔啤酒鱼': '阳朔啤酒鱼.png', '草莓酱': '做好的草莓酱.png',
    '戚风蛋糕': 'DSC08716.jpg', '油泼辣子': '油泼辣子.jpg',
}
ALIASES = {'食用盐':'盐','油':'食用油','菜籽油':'食用油','白豆腐':'豆腐','姜末':'姜','蒜末':'蒜','蒜蓉':'蒜','糖':'白糖','干木耳':'木耳','葱段':'葱','小葱花':'葱','生姜片':'姜','生姜末':'姜','葱末':'葱','小香葱':'葱','白熟芝麻':'白芝麻','芝麻香油':'香油','熟松子仁':'松子','熟花生米':'花生','罐头菠萝片':'菠萝','带皮五花肉':'五花肉','五花肉薄片':'五花肉','大鸡腿':'鸡腿','黑椒':'黑胡椒','蒜苔':'蒜薹','土豆干粉条':'粉条','半只鸡':'鸡肉','活虾':'虾','海虾':'虾','黑虎虾':'虾','胡箩卜':'胡萝卜','去壳核桃':'核桃','糯玉米':'玉米','凉白开水':'水','饮用水':'水','热水':'水','冷水':'水','鸡蛋清':'鸡蛋','蛋清':'鸡蛋','一个鸡蛋的鸡蛋清':'鸡蛋','两片姜片':'姜','香菜一颗':'香菜','炒河粉':'河粉','年糕/白粿':'年糕','肉丁/肉末':'猪肉末','猪肉/牛肉':'猪肉','香芹/芹菜':'芹菜','料/黄酒':'料酒'}
ALIASES.update({'青蟹':'螃蟹', '肉蟹':'螃蟹', '冷冻花卷':'花卷', '冷饭':'米饭', 'espresso':'意式浓缩咖啡'})
ALIASES.update({'带皮猪五花肉':'五花肉', '羊排肉':'羊排', '鸡':'鸡肉'})


def image_links(text):
    """Markdown 图片路径允许括号；只解析数据，不运行 HTML。"""
    result = []
    for match in re.finditer(r'!\[([^\]]*)\]\(', text):
        start = match.end(); depth = 1; end = start
        while end < len(text) and depth:
            if text[end] == '(' and (end == 0 or text[end - 1] != '\\'): depth += 1
            if text[end] == ')' and (end == 0 or text[end - 1] != '\\'): depth -= 1
            end += 1
        if not depth:
            result.append((match.start(), end, match.group(1), text[start:end - 1].strip().strip('<>')))
    return result


def plain(text):
    for start, end, _, _ in reversed(image_links(text)):
        text = text[:start] + text[end:]
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    return text.replace('**', '').replace('`', '').strip()


GROUP = re.compile(r'^(工具|厨具|器材|设备|可选(?:食材|配料|原料)?|必备原料|原料|材料|食材|主料|辅料|调味料|调料|配料)(?:\s*[：:]\s*(.*))?$')
OPTIONAL = re.compile(r'可选(?!用|择)|可省略|非必[需须]|可无|(?:^|[（(，,])\s*可(?:以)?不[加放用]')
EQUIPMENT_WORDS = (
    '工具', '锅', '铲', '刀', '砧板', '温度计', '纸', '膜', '电饭', '碗', '盘', '碟', '蒸架', '筷',
    '冰箱', '燃气灶', '刷', '杯', '盆', '擀面杖', '电饼铛', '蒸笼', '草垫', '粽叶', '烤箱', '模具',
    '吸管', '锡箔', '筛', '炉', '器', '勺', '滤', '纱布', '机', '搅拌棒', '秤', '克称', '克数称',
    '手套', '烤网', '塑料', '玻璃瓶', '密封玻璃', '密封袋', '厨房用夹', '炭火',
)


def food_parts(line):
    start = depth = 0
    continuation = False
    for index, char in enumerate(line):
        if char in '（(': depth += 1
        elif char in '）)': depth = max(0, depth - 1)
        elif depth == 0 and char in '、，,；;':
            yield line[start:index], continuation
            start = index + 1
            continuation = continuation or char != '、'
    yield line[start:], continuation


def foods(text, words, quantities=False, *, optional=False):
    result = []
    group = ''
    known = dict(words)
    for raw in text.splitlines():
        bullet = re.match(r'^\s*[-*+]\s+', raw)
        heading = re.match(r'^\s*#+\s*', raw)
        line = plain(raw[(bullet or heading).end():] if bullet or heading else raw)
        label = GROUP.fullmatch(line)
        if label:
            group, line = label.groups()
            if not line: continue
        elif heading:
            group = line
            continue
        elif not bullet:
            continue
        if re.search(r'工具|厨具|器材|设备', group): continue
        if quantities:
            line = re.split(r'[，,；;]', line)[0]
            if not re.search(r'\d[^，,]*?(?:ml|mL|kg|g|L|克|毫升|升|个|根|颗|粒|片|块|瓣|包|袋|只|勺|斤|碗)|[=＝]', line): continue
        else:
            line = re.sub(r'\s+\+\s+', '、', line)
        for token, continuation in food_parts(line.replace('葱姜蒜', '葱、姜、蒜')):
            if bool(OPTIONAL.search(token) or OPTIONAL.search(group)) != optional: continue
            while re.search(r'[（(][^（）()]*[）)]', token):
                token = re.sub(r'[（(][^（）()]*[）)]', '', token)
            # 二选一时取原文首选，完整替代方案仍在用料说明中。
            token = token.strip().replace('高筋或中筋面粉', '高筋面粉或中筋面粉')
            token = re.split(r'或者|或', token)[0]
            token = re.sub(r'^\d+(?:\.\d+)?\s*(?:ml|mL|kg|cm|g|克|毫升|个|袋|只|根|颗|片|瓣|瓶)?\s*', '', token)
            token = re.sub(r'^(?:NFC\s+|[一二两三四五六七八九十]+段)', '', token)
            name = re.split(r'[（(=＝：:\d\s—]', token)[0].strip()
            name = re.sub(r'^(?:熟透的|新鲜的?|适量的|少许的|未过期的一袋|半干(?=荞麦面)|带皮(?=羊排))', '', name)
            name = re.sub(r'(?:用量(?:通常来说)?为|数量|大约|约|大半个|半只|各|共|量)$', '', name)
            if name.startswith(('用于','根据','例如','其中','如','带骨','带脚','爪','作为','按照','每','总','一份','等','然后','切','选择','预估','约','直径','参考','推荐','加入','可用','不要','也可','可根据','方法','其他')): continue
            if name in ('带皮','不锈钢','茶匙','汤匙','菜码','配方','材料') or any(w in name for w in ('总共','可按','各类规格','准备','食量','调味料')): continue
            if not re.fullmatch(r'[\u4e00-\u9fffA-Za-z·/]+', name) or any(w in name for w in ('的','参见','建议','可以','能够','应该','需要','足够','体积','时间','状态','剂量','比例','品牌','依据','任何')): continue
            if name not in known and not name.endswith('火锅底料') and any(w in name for w in EQUIPMENT_WORDS): continue
            name = ALIASES.get(name, name)
            # 逗号后可能是烹饪建议，只接收能对上词库的食材。
            if continuation and name not in known and name not in ('香果','味精','花椒粉'): continue
            name = known.get(name, name)
            for word, canonical in words:
                if name.startswith(word) and re.fullmatch(r'[一二三四五六七八九十两]+[小大]?[个只根颗片瓣朵]*', name[len(word):]):
                    name = canonical; break
            if name not in ('水','清水','开水','温水','沸水') and 0 < len(name) <= 24 and name not in result: result.append(name)
    return result


def refresh_foods(record, words, condiments):
    sections = {s['title']: s['blocks'] for s in record['sections']}
    def listed_text(title):
        return '\n'.join({'item': '- ', 'heading': '### '}.get(b['kind'], '') + b['text']
                         for b in sections.get(title, []))

    required = listed_text('必备原料和工具')
    calculation = listed_text('计算')
    named = foods(required, words)
    optional = set(foods(required, words, optional=True))
    measured = foods(calculation, words, quantities=True)
    ingredients = named + [n for n in measured if n not in named and n not in optional]
    if not ingredients:
        raise ValueError('原料未成功解析：' + record['name'])
    record['ingredients'] = ingredients
    record['main'] = [n for n in ingredients if n not in condiments] or ingredients[:1]
    for block in sections.get('计算', []):
        names = foods('- ' + block['text'], words, quantities=True) if block['kind'] == 'item' else []
        if names and not OPTIONAL.search(block['text']) and all(n in optional and n not in ingredients for n in names):
            block['optional'] = True
        else:
            block.pop('optional', None)

    # 原文计算可能是公式或整段说明，保留全文，只补没有在用量段提及的必备食材。
    mentioned = set(measured)
    for word, canonical in [*words, *ALIASES.items()]:
        if word in calculation:
            mentioned.add(canonical)
    extra = [n for n in named if n not in mentioned and n not in calculation]
    if extra:
        record['unquantified'] = extra
    else:
        record.pop('unquantified', None)


def blocks(text, steps=False):
    rows = []
    for line in text.splitlines():
        line = plain(line)
        if not line or 'Issue 或 Pull request' in line or line.startswith('```') or re.fullmatch(r'[-| :]+', line): continue
        numbered = re.match(r'^\d+[.、)]\s*(.*)', line)
        bullet = re.match(r'^[-*+]\s+(.*)', line)
        heading = re.match(r'^#+\s+(.+)', line)
        if numbered or bullet:
            value = (numbered or bullet).group(1)
            if value: rows.append({'kind': 'step' if steps else 'item', 'text': value})
        elif heading: rows.append({'kind': 'heading', 'text': heading.group(1)})
        elif rows and rows[-1]['kind'] in ('step', 'item') and not line.startswith('>'):
            rows[-1]['text'] += ' ' + line
        else: rows.append({'kind': 'paragraph', 'text': line.lstrip('> ').strip()})
    return rows


def duration(text):
    pattern = r'(\d+(?:\.\d+)?)\s*(?:[-—~～至]\s*(\d+(?:\.\d+)?))?\s*小时(?:\s*(\d+)\s*分钟)?|(\d+)\s*(?:[-—~～至]\s*(\d+))?\s*分钟|半小时'
    matches = list(re.finditer(pattern, text))
    if len(matches) > 1:
        # 多个分段时长不可相加或任取一个，必须有明确的总时间声明。
        matches = [m for m in matches if re.search(r'总共|总耗时|总计|共(?:需|需要)?|全程|合计', text[max(0, m.start()-18):m.start()])]
    if not matches: return None, None
    match = matches[-1]
    value = (float(match.group(2) or match.group(1))*60 + int(match.group(3) or 0)) if match.group(1) else int(match.group(5) or match.group(4)) if match.group(4) else 30
    return value, match.group(0)


def parse_recipe(path, upstream, words, condiments):
    text = path.read_text(); relative = path.relative_to(upstream / 'dishes').as_posix()
    title = re.search(r'^#\s+(.+)', text, re.M)
    name = re.sub(r'的做法$', '', title.group(1).strip()) if title else path.stem
    chunks = re.split(r'^##\s+(.+)\n', text, flags=re.M)
    sections = [{'title': chunks[j].strip(), 'blocks': blocks(chunks[j + 1], chunks[j].strip() == '操作')}
                for j in range(1, len(chunks) - 1, 2)]
    intro = re.sub(r'^\s*#\s+[^\n]+\n?', '', chunks[0], count=1)
    if blocks(intro): sections.insert(0, {'title': '原文说明', 'blocks': blocks(intro)})
    minutes, minutes_source = duration(chunks[0])
    category = relative.split('/')[0]
    kind = {'vegetable_dish':'蔬菜蛋豆','meat_dish':'肉类','aquatic':'鱼虾','soup':'汤羹','breakfast':'早餐','staple':'主食','condiment':'酱料','dessert':'甜品','drink':'饮品','semi-finished':'半成品'}.get(category, '家常菜')
    record = {'id':'htc:' + name, 'anchor':'htc-' + hashlib.sha1(name.encode()).hexdigest()[:10], 'name':name,
              'minutes':minutes, 'minutesSource':minutes_source,
              'type':kind, 'weather':'cold' if category == 'soup' else 'neutral', 'sections':sections,
              'source':SOURCE + 'master/dishes/' + urllib.parse.quote(relative), 'sourceHash':hashlib.sha256(text.encode()).hexdigest(),
              'image':None, 'imageCredit':None}
    refresh_foods(record, words, condiments)
    assert any(s['title'] == '操作' and any(b['kind'] == 'step' for b in s['blocks']) for s in sections), '步骤未成功解析：' + relative
    return record


def install_image(record, path, upstream, commit, root):
    if record['name'] in UNSUITABLE_IMAGES:
        record['imageNote'] = UNSUITABLE_IMAGES[record['name']]; return
    candidates = []
    for _, _, alt, url in image_links(path.read_text()):
        if urllib.parse.urlsplit(url).scheme or url.startswith('//'): continue
        image = (path.parent / urllib.parse.unquote(url)).resolve()
        if not image.is_relative_to(upstream.resolve()) or not image.is_file(): continue
        if image.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'): continue
        candidates.append((alt, image))
    if not candidates: return
    wanted = FINISHED_IMAGES.get(record['name'])
    selected = next((p for p in candidates if p[1].name == wanted), None)
    if not selected:
        selected = next((p for p in candidates if '成品' in p[0] or p[1].stem in (record['name'], 'final', 'result')), candidates[-1])
    alt, image = selected
    dest = root / 'docs/images/catalog' / (record['anchor'] + '.jpg'); dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['sips','-Z','1280','-s','format','jpeg','-s','formatOptions','82',str(image),'-o',str(dest)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    data = dest.read_bytes()
    assert data.startswith(b'\xff\xd8') and data.rstrip().endswith(b'\xff\xd9') and len(data) > 1000, '图片转换失败：' + str(image)
    record['image'] = 'images/catalog/' + dest.name
    record['imageCredit'] = {'author':'HowToCook 贡献者（上游未单列摄影作者）', 'license':'Unlicense',
        'licenseUrl':SOURCE + commit + '/LICENSE', 'url':SOURCE + commit + '/' + urllib.parse.quote(image.relative_to(upstream).as_posix()),
        'title':alt, 'changes':'按上游仓库 Unlicense 声明转载，等比例缩放、转换为 JPEG；未裁剪'}


def version_html(record, anchor):
    out = ['\n<!-- howtocook-version:' + anchor + ' -->', '<details class="source-version"><summary>HowToCook 原文版本 · 用量独立，请勿与上方混合</summary><div>']
    for section in record['sections']:
        out.append('<h4>' + html.escape(section['title']) + '</h4>')
        current = None
        for block in section['blocks']:
            kind = 'ol' if block['kind'] == 'step' else 'ul' if block['kind'] == 'item' else None
            if kind != current:
                if current: out.append('</' + current + '>')
                if kind: out.append('<' + kind + '>')
            tag = 'li' if kind else 'h5' if block['kind'] == 'heading' else 'p'
            out.append('<' + tag + '>' + html.escape(block['text']) + '</' + tag + '>'); current = kind
        if current: out.append('</' + current + '>')
    out.append('<p>做法与用量转载自 <a href="' + html.escape(record['source']) + '">HowToCook · ' + html.escape(record['name']) + '</a>，<a href="./howtocook-LICENSE.txt">Unlicense</a>。照片沿用上方同菜成品照，实际配料以各版本正文为准。</p></div></details>')
    out.append('<!-- /howtocook-version:' + anchor + ' -->\n')
    return '\n'.join(out)


def photo_report(root=ROOT):
    records = json.loads((root / 'docs/recipes.json').read_text())
    for record in records:
        refresh_foods(record, words, condiments)
    manifest = json.loads((root / 'docs/howtocook-coverage.json').read_text())
    missing = [{'id':r['id'], 'name':r['name'], 'source':r['source'], 'reason':r.get('imageNote', '尚未取得可核验且与同菜成品对应的真实照片')} for r in records if not r['image']]
    candidate_path = root / 'docs/howtocook-photo-candidates.json'
    candidates = {r['id']:r for r in json.loads(candidate_path.read_text())} if candidate_path.exists() else {}
    for item in missing:
        if item['id'] in candidates:
            candidate = candidates[item['id']]
            item['candidate'] = {k:candidate[k] for k in ('url','author','license','licenseUrl','checkedAt')}
            item['reason'] = candidate['reason']
    photos = sum(bool(r['image']) and r['imageCredit'].get('kind') != 'illustration' for r in records) + 12
    illustrations = sum(bool(r['image']) and r['imageCredit'].get('kind') == 'illustration' for r in records)
    report = {'commit':manifest['commit'], 'recipes':len(records)+12, 'photos':photos, 'illustrations':illustrations, 'missing':missing}
    (root / 'docs/howtocook-photos.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    state = '全量站内图文目标尚未完成。' if missing else '全部已有站内图文；原创插图明确标注为非实拍，不等于全部实拍。'
    rows = ['# HowToCook 全量覆盖与配图缺口', '',
            f"上游快照：[`{manifest['commit'][:7]}`]({SOURCE}{manifest['commit']}/dishes)，正式菜谱 {len(manifest['entries'])} 篇；排除示例模板。",
            '', f"**站内正文覆盖 {len(manifest['entries'])}/{len(manifest['entries'])} 篇；目录 {len(records)+12} 道，使用摄影图片 {photos} 道、原创插图 {illustrations} 道、无配图 {len(missing)} 道。{state}**", '',
            '原有 124 道的正文、配图、ID 和步骤顺序保留。番茄炒蛋、麻婆豆腐的 HowToCook 版本附在各自旧条目内，独立显示用量，不新增重复抽选权重。已有正文不因上游更新而覆盖；逐篇快照哈希、已有导入哈希和站内锚点见 [覆盖清单](howtocook-coverage.json)。', '',
            '配图优先采用上游仓库所声明的 Unlicense 素材及许可明确的外部照片，逐条保留作者、原图、许可和修改说明。已检索仍未取得可核验图片的菜，按用户授权生成原创 SVG 插图，标明非实拍；不声称全网不存在其他授权照片。所有菜可站内搜索、阅读、添加及加入购物单，有配图且满足耗时条件的菜可参加推荐和换批。', '',
            '## 尚缺真实照片', '', '| 菜名 | 原文 | 原因 |', '| --- | --- | --- |']
    rows += [f"| {r['name']} | [HowToCook]({r['source']}) | {r['reason']}" + (f"；[候选原图页面]({r['candidate']['url']})（{r['candidate']['checkedAt']} 核对）" if r.get('candidate') else '') + ' |' for r in missing]
    if not missing: rows.append('无。全部菜谱已有本地配图。')
    rows += ['', '## 原创插图与来源', '', '逐菜说明、图片和原文入口见 [原创插图说明](generated-images.md)。已核验但未采用的照片候选见 [候选核验记录](howtocook-photo-candidates.json)。', '', '本清单为当前本地快照，后续上游新增菜谱不自动视为已覆盖。许可依据公开声明核验，不等于独立的原始权属法律审计。']
    (root / 'docs/howtocook-coverage.md').write_text('\n'.join(rows) + '\n')
    return report


def supplement(upstream, commit, root=ROOT):
    catalog = json.loads((root / 'docs/ingredients.json').read_text())
    words = sorted([(word, row[0]) for rows in catalog.values() for row in rows for word in row], key=lambda x: -len(x[0]))
    condiments = {row[0] for category, rows in catalog.items() if '调味' in category for row in rows}
    records = json.loads((root / 'docs/recipes.json').read_text())
    previous = {urllib.parse.unquote(r['source'].split('/dishes/')[1]):r for r in records}
    index = (root / 'docs/dishes.mjs').read_text()
    native = (root / 'docs/index.html').read_text()
    native = re.sub(r'\n<!-- howtocook-version:[^>]+ -->[\s\S]*?<!-- /howtocook-version:[^>]+ -->\n', '', native)
    coverage_path = root / 'docs/howtocook-coverage.json'
    previous_coverage = {r['path']:r for r in json.loads(coverage_path.read_text())['entries']} if coverage_path.exists() else {}
    native_sources = {}
    for part in re.findall(r'<details class="recipe"[^>]+>[\s\S]*?</details>', native):
        anchor = re.search(r'\bid="([^"]+)"', part).group(1)
        for url in re.findall(r'href="([^"]+/HowToCook/blob/master/dishes/[^"]+)"', part):
            native_sources[urllib.parse.unquote(url.split('/dishes/')[1])] = anchor
    paths = sorted(p for p in (upstream / 'dishes').rglob('*.md') if p.relative_to(upstream / 'dishes').parts[0] != 'template')
    coverage = []; added = []; ids = {r['id'] for r in records}; names = {r['name'] for r in records}
    names.update(re.findall(r'class="recipe-name">([^<]+)</', native))
    for path in paths:
        relative = path.relative_to(upstream / 'dishes').as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if relative in previous:
            record = previous[relative]; anchor = record['anchor']; mode = previous_coverage.get(relative, {}).get('mode', 'existing-json')
        elif relative in native_sources:
            record = None; anchor = native_sources[relative]; mode = 'existing-html'
        elif relative in NATIVE_VERSIONS:
            record = parse_recipe(path, upstream, words, condiments); anchor = NATIVE_VERSIONS[relative]; mode = 'native-version'
            start = native.index('<details class="recipe" id="' + anchor + '"'); end = native.index('</details>', start)
            pos = native.rfind('</div>', start, end); assert pos >= start
            native = native[:pos].rstrip() + version_html(record, anchor) + native[pos:]
        else:
            record = parse_recipe(path, upstream, words, condiments)
            assert record['id'] not in ids and record['name'] not in names, '重复菜谱：' + relative
            install_image(record, path, upstream, commit, root)
            records.append(record); added.append(record); ids.add(record['id']); names.add(record['name'])
            anchor = record['anchor']; mode = 'new-json'
            index = index.replace('\n];', '\n  dish(' + json.dumps(record['name'], ensure_ascii=False) + ', ' + json.dumps(relative, ensure_ascii=False) + '),\n];')
        coverage.append({'path':relative, 'name':record['name'] if record else re.search(r'^#\s+(.+)',path.read_text(),re.M).group(1).removesuffix('的做法'),
                         'anchor':anchor, 'mode':mode, 'upstreamHash':digest, 'importedHash':record['sourceHash'] if record else None})
    assert len({r['id'] for r in records}) == len(records) == len({r['anchor'] for r in records})
    (root / 'docs/recipes.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
    (root / 'docs/dishes.mjs').write_text(index); (root / 'docs/index.html').write_text(native)
    manifest = {'repository':'Anduin2017/HowToCook', 'commit':commit, 'excluded':['template/示例菜/示例菜.md'], 'entries':coverage}
    (root / 'docs/howtocook-coverage.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    photo_report(root)
    missing = [r['name'] for r in records if not r['image']]
    print(json.dumps({'upstream':len(paths),'catalog':len(records)+12,'added':len(added),'newPhotos':sum(bool(r['image']) for r in added),'missingPhotos':len(missing),'unknownTime':sum(r['minutes'] is None for r in records)}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path, help='已安全解压的 HowToCook 快照目录')
    parser.add_argument('--commit', required=True, help='快照对应的完整提交 SHA')
    args = parser.parse_args()
    assert re.fullmatch(r'[a-f0-9]{40}', args.commit), '必须提供完整上游提交 SHA'
    assert (args.upstream / 'dishes').is_dir() and (args.upstream / 'LICENSE').is_file(), '不是完整 HowToCook 快照'
    supplement(args.upstream, args.commit)
