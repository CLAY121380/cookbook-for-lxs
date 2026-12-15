"""从已下载、核实的 HowToCook 原文生成静态目录；不在手机上抓取第三方网页。"""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parents[1]
sources = Path(sys.argv[1])
manifest = json.loads((sources / 'manifest.json').read_text())
catalog = json.loads((root / 'docs/ingredients.json').read_text())
words = sorted([(word, row[0]) for rows in catalog.values() for row in rows for word in row], key=lambda x: -len(x[0]))
condiments = {row[0] for category, rows in catalog.items() if '调味' in category for row in rows}


def plain(text):
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    return text.replace('**', '').replace('`', '').strip()


aliases = {'食用盐':'盐','油':'食用油','菜籽油':'食用油','白豆腐':'豆腐','姜末':'姜','蒜末':'蒜','蒜蓉':'蒜','糖':'白糖','干木耳':'木耳','葱段':'葱','小葱花':'葱','生姜片':'姜','生姜末':'姜','葱末':'葱','小香葱':'葱','白熟芝麻':'白芝麻','芝麻香油':'香油','熟松子仁':'松子','熟花生米':'花生','罐头菠萝片':'菠萝','带皮五花肉':'五花肉','五花肉薄片':'五花肉','大鸡腿':'鸡腿','黑椒':'黑胡椒','蒜苔':'蒜薹','土豆干粉条':'粉条','半只鸡':'鸡肉','活虾':'虾','海虾':'虾','黑虎虾':'虾','胡箩卜':'胡萝卜','去壳核桃':'核桃','糯玉米':'玉米','凉白开水':'水','饮用水':'水','热水':'水','冷水':'水','鸡蛋清':'鸡蛋','蛋清':'鸡蛋','一个鸡蛋的鸡蛋清':'鸡蛋','两片姜片':'姜','香菜一颗':'香菜','炒河粉':'河粉','年糕/白粿':'年糕','肉丁/肉末':'猪肉末','猪肉/牛肉':'猪肉','香芹/芹菜':'芹菜','料/黄酒':'料酒'}

def foods(text):
    result = []
    for line in text.splitlines():
        if not re.match(r'^\s*[-*+]\s+', line) or '可选' in line:
            continue
        line = plain(re.sub(r'^\s*[-*+]\s+', '', line))
        # 先删除整段括注再分词，避免把“或……”与说明误记为食材。
        while re.search(r'[（(][^（）()]*[）)]', line):
            line = re.sub(r'[（(][^（）()]*[）)]', '', line)
        line = line.replace('葱姜蒜', '葱、姜、蒜').replace('或者', '或')
        for token in re.split(r'[、，,；;]|或', line):
            token = token.strip()
            name = re.split(r'[（(=＝：:\d\s]', token)[0].strip()
            name = re.sub(r'^(新鲜|适量的|少许的)', '', name)
            if not name or any(s in name for s in ('工具','锅','铲','刀','砧板','温度计','厨房纸','保鲜膜','电饭','碗','盘子','筷子','冰箱','燃气灶','刷子','量杯','擦丝器','盆','擀面杖','电饼铛','蒸笼垫','草垫','粽叶','硅油纸','如下','调一个','准备','食量','配料','原料','调味料')):
                continue
            name = aliases.get(name, name)
            name = next((canonical for word, canonical in words if word == name), name)
            for word, canonical in words:
                if name.startswith(word) and re.fullmatch(r'[一二三四五六七八九十两]+[个只根颗片瓣朵]*', name[len(word):]):
                    name = canonical
                    break
            if name not in ('水','清水','开水','温水','沸水') and 0 < len(name) <= 24 and name not in result:
                result.append(name)
    return result


def blocks(text, steps=False):
    rows = []
    for line in text.splitlines():
        line = plain(line)
        if not line or 'Issue 或 Pull request' in line or line.startswith('```') or re.fullmatch(r'[-| :]+', line):
            continue
        numbered = re.match(r'^\d+[.、)]\s*(.*)', line)
        bullet = re.match(r'^[-*+]\s+(.*)', line)
        heading = re.match(r'^#+\s+(.+)', line)
        if numbered or bullet:
            value = (numbered or bullet).group(1)
            if value:
                rows.append({'kind': 'step' if steps else 'item', 'text': value})
        elif heading:
            rows.append({'kind': 'heading', 'text': heading.group(1)})
        elif rows and rows[-1]['kind'] in ('step', 'item') and not line.startswith('>'):
            rows[-1]['text'] += ' ' + line
        else:
            rows.append({'kind': 'paragraph', 'text': line.lstrip('> ').strip()})
    return rows


records = []
for i, entry in enumerate(manifest):
    text = Path(entry['file']).read_text()
    chunks = re.split(r'^##\s+(.+)\n', text, flags=re.M)
    sections = [{'title': chunks[j].strip(), 'blocks': blocks(chunks[j+1], chunks[j].strip() == '操作')}
                for j in range(1, len(chunks)-1, 2)]
    required = next((chunks[j+1] for j in range(1, len(chunks)-1, 2) if chunks[j].strip() == '必备原料和工具'), '')
    ingredients = foods(required)
    calculation = next((chunks[j+1] for j in range(1, len(chunks)-1, 2) if chunks[j].strip() == '计算'), '')
    known_foods = {canonical for _, canonical in words} | set(aliases.values()) | set(ingredients)
    ingredients += [name for name in foods(calculation) if name in known_foods and name not in ingredients]
    # 只读取原文明说的备菜到出锅时间；没有则保留未知，不能把某一步时长当总耗时。
    m = re.search(r'(\d+)\s*(?:[-—~～至]\s*(\d+)\s*)?分钟', chunks[0])
    minutes = int(m.group(2) or m.group(1)) if m else None
    category = entry['path'].split('/')[0]
    kind = {'vegetable_dish': '蔬菜蛋豆', 'meat_dish': '肉类', 'aquatic': '鱼虾', 'soup': '汤羹', 'breakfast': '早餐', 'staple': '主食'}.get(category, '家常菜')
    source = 'https://github.com/Anduin2017/HowToCook/blob/master/dishes/' + urllib.parse.quote(entry['path'])
    anchor = 'htc-' + hashlib.sha1(entry['name'].encode()).hexdigest()[:10]
    record = {'id': 'htc:' + entry['name'], 'anchor': anchor, 'name': entry['name'], 'minutes': minutes,
              'minutesSource': m.group(0) if m else None, 'type': kind, 'weather': 'cold' if category == 'soup' else 'neutral',
              'ingredients': ingredients, 'main': [n for n in ingredients if n not in condiments],
              'sections': sections, 'source': source, 'sourceHash': hashlib.sha256(text.encode()).hexdigest(),
              'image': None, 'imageCredit': None}
    if not record['main']:
        record['main'] = ingredients[:1]
    images = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', text)
    # 台式卤肉饭只有生肉条示例，不能使用该过程照作为成品图。
    if images and entry['name'] != '台式卤肉饭':
        selected = images[-1] if i in (8, 17, 23, 54, 58, 69, 76, 80, 102, 104) else images[0]
        url = urllib.parse.urljoin('https://raw.githubusercontent.com/Anduin2017/HowToCook/master/dishes/' + entry['path'], selected[1].replace('\n', ''))
        url = urllib.parse.quote(urllib.parse.unquote(url), safe=':/')
        record['_imageUrl'] = url
        record['_sourceImage'] = selected[0]
    records.append(record)


previous = {r['id']: r for r in json.loads((root / 'docs/recipes.json').read_text())} if (root / 'docs/recipes.json').exists() else {}

def download(record):
    if '_imageUrl' not in record:
        return
    url = record.pop('_imageUrl')
    alt = record.pop('_sourceImage')
    old = previous.get(record['id'], {})
    if '--data-only' in sys.argv:
        record['image'], record['imageCredit'] = old.get('image'), old.get('imageCredit')
        return
    try:
        cache = re.search(r"'([^']+/original)'", old.get('imageError', ''))
        if old.get('image') and (root / 'docs' / old['image']).exists():
            record['image'], record['imageCredit'] = old['image'], old['imageCredit']
            return
        if cache and Path(cache.group(1)).exists():
            data = Path(cache.group(1)).read_bytes()
        else:
            # 代理可能重编码图片但保留原 Content-Length；分块读取并检查图片，而非信任长度。
            with urllib.request.urlopen(url, timeout=20) as response:
                chunks = []
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                data = b''.join(chunks)
        extension = '.jpg' if data.startswith(b'\xff\xd8') and b'\xff\xd9' in data[-128:] else '.png' if data.startswith(b'\x89PNG') else '.webp' if data[:4] == b'RIFF' and data[8:12] == b'WEBP' else None
        if not extension:
            raise ValueError('未取得完整、可识别的图片')
        dest = root / 'docs/images/catalog' / (record['anchor'] + extension)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        record['image'] = 'images/catalog/' + dest.name
        record['imageCredit'] = {'author': 'HowToCook 贡献者', 'license': 'Unlicense', 'licenseUrl': 'https://github.com/Anduin2017/HowToCook/blob/master/LICENSE', 'url': url.replace('raw.githubusercontent.com/Anduin2017/HowToCook/master/', 'github.com/Anduin2017/HowToCook/blob/master/'), 'description': alt}
    except Exception as error:
        record['imageError'] = str(error)


with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(download, records))
(root / 'docs/recipes.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
license_path = root / 'docs/howtocook-LICENSE.txt'
if not license_path.exists():
    license_text = urllib.request.urlopen('https://raw.githubusercontent.com/Anduin2017/HowToCook/master/LICENSE', timeout=15).read().decode()
    license_path.write_text(license_text)
print(json.dumps({'recipes': len(records), 'images': sum(bool(r['image']) for r in records), 'unknownTime': sum(r['minutes'] is None for r in records), 'missingIngredients': [r['name'] for r in records if not r['ingredients']], 'missingSteps': [r['name'] for r in records if not any(b['kind'] == 'step' for s in r['sections'] for b in s['blocks'])], 'imageFailures': [{'name': r['name'], 'error': r['imageError']} for r in records if 'imageError' in r]}, ensure_ascii=False))
