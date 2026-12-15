"""只读取公开搜索页的照片模型；不执行页面脚本，不使用页面内的 API 配置。"""
import concurrent.futures
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parents[2]
phase = int(sys.argv[1]) if len(sys.argv) > 1 else 1
allowed = {1, 2, 4, 5, 9, 10, 11, 12, 14, 15}
records = [r for r in json.loads((root / 'docs/recipes.json').read_text()) if not r['image'] and r['name'] != '干锅花菜']
if len(sys.argv) > 2:
    requested = set(sys.argv[2:]); records = [r for r in records if r['name'] in requested]
queries = {
'葱煎豆腐': ['葱煎豆腐','蔥 豆腐','fried tofu scallions','pan fried tofu green onions'],
'茄子炖土豆': ['茄子炖土豆','土豆 茄子','eggplant potato stew','eggplant potatoes'],
'家常日本豆腐': ['玉子豆腐','日本豆腐','fried egg tofu','egg tofu sauce'],
'金针菇日本豆腐煲': ['金針菇 豆腐','日本豆腐 金針菇','egg tofu enoki','enoki tofu hotpot'],
'韭菜炒蛋': ['韭菜炒蛋','韭菜 炒蛋','Chinese chives scrambled eggs','韭菜炒雞蛋'],
'凉拌豆腐': ['凉拌豆腐','小蔥 豆腐','tofu salad scallions','涼拌豆腐'],
'清蒸南瓜': ['清蒸南瓜','蒸 南瓜','steamed pumpkin','steamed squash'],
'松仁玉米': ['松子玉米','松子 玉米','corn pine nuts','松仁'],
'素炒豆角': ['素炒豆角','炒 四季豆','stir fried green beans vegetarian','garlic green beans'],
'酸辣土豆丝': ['酸辣土豆丝','土豆絲','shredded potatoes vinegar','potato shreds chili'],
'蒜蓉西兰花': ['蒜蓉西兰花','蒜 西蘭花','broccoli garlic','蒜蓉花椰菜'],
'白菜猪肉炖粉条': ['猪肉炖粉条','白菜 粉條','pork cabbage vermicelli','pork cabbage noodles soup'],
'葱烧鸡腿': ['葱烧鸡腿','蔥 雞腿','chicken legs scallions','braised chicken thighs'],
'红烧鸡翅': ['红烧鸡翅','紅燒 雞翼','braised chicken wings','soy chicken wings'],
'黄瓜炒肉': ['黄瓜炒肉','黃瓜 豬肉','stir fried pork cucumber','cucumber pork'],
'肉饼炖蛋': ['肉饼蒸蛋','蒸 肉餅 蛋','steamed pork patty egg','steamed minced pork egg'],
'蒜苔炒肉末': ['蒜苔 肉','蒜薹 肉末','garlic scapes pork','garlic shoots minced pork'],
'番茄牛腩': ['番茄牛腩','番茄 牛腩','tomato beef brisket','beef tomato stew'],
'香干肉丝': ['香干肉丝','豆干 肉絲','shredded pork dried tofu','tofu pork'],
'孜然牛肉': ['孜然牛肉','孜然 牛肉','cumin beef','cumin stir fried beef'],
'白萝卜丝汤': ['白萝卜丝汤','蘿蔔絲 湯','shredded radish soup','radish soup'],
'黄瓜皮蛋汤': ['黄瓜皮蛋汤','黃瓜 皮蛋','cucumber century egg','皮蛋湯'],
'金针菇汤': ['金针菇汤','金針菇 湯','enoki soup','enokitake soup'],
'山药玉米排骨汤': ['山药玉米排骨汤','山藥 玉米 排骨','yam corn pork ribs','Chinese yam corn soup'],
'生汆丸子汤': ['生汆丸子汤','豬肉丸 湯','Chinese pork meatball soup','pork meatball clear soup'],
'紫菜蛋花汤': ['紫菜蛋花汤','紫菜 蛋花','seaweed egg drop soup','nori egg soup'],
'桂圆红枣粥': ['桂圆红枣粥','桂圓 紅棗','longan red dates congee','桂圓粥'],
'豆角焖面': ['豆角焖面','豆角 燜麵','green beans braised noodles','beans stewed noodles'],
'手工水饺': ['水餃','煮 饺子','boiled jiaozi','boiled dumplings'],
}
aliases = {
'茄子炖土豆':['土豆炖茄子','土豆燉茄子'],
'金针菇日本豆腐煲':['金菇玉子豆腐','金針菇日本豆腐'],
'松仁玉米':['松子粟米','松子炒玉米'],
'白菜猪肉炖粉条':['猪肉白菜炖粉条','白菜豬肉粉條'],
'葱烧鸡腿':['蔥燒雞腿','葱香鸡腿'],
'蒜苔炒肉末':['蒜薹炒肉末','肉末炒蒜苔'],
'番茄牛腩':['西红柿牛腩','番茄炖牛腩'],
'香干肉丝':['香干炒肉丝','豆乾肉絲'],
'白萝卜丝汤':['萝卜丝汤','蘿蔔絲湯'],
'黄瓜皮蛋汤':['皮蛋黄瓜汤','大黃瓜皮蛋湯'],
'生汆丸子汤':['汆丸子汤','肉丸湯'],
'桂圆红枣粥':['红枣桂圆粥','紅棗桂圓粥']}
if phase >= 5:
    records = [r for r in records if r['name'] in aliases]
    for name, names in aliases.items():
        queries[name] += names
    if phase == 6:
        allowed |= {3,6,13,16}
if phase == 7:
    allowed |= {3,6,13,16}
    by_name = {r['name']: r for r in json.loads((root / 'docs/recipes.json').read_text())}
    for name in queries:
        queries[name].append(name)
if phase == 8:
    allowed |= {3,6,13,16}
    extra = {'金针菇日本豆腐煲': '金针菇豆腐煲', '白菜猪肉炖粉条': '猪肉炖粉条', '葱烧鸡腿': '葱烧鸡', '蒜苔炒肉末': '蒜苔炒肉', '白萝卜丝汤': '萝卜丝汤', '黄瓜皮蛋汤': '皮蛋汤', '生汆丸子汤': '丸子汤', '桂圆红枣粥': '红枣桂圆粥'}
    records = [r for r in records if r['name'] in extra]
    for name, q in extra.items():
        queries[name] += [q]
cache_path = root / '.claude/research/remaining-photo-search.json'
cache = json.loads(cache_path.read_text()) if cache_path.exists() else []
by_query = {r['query']: r for r in cache}


def fetch(record):
    query = extra[record['name']] if phase == 8 else queries[record['name']][phase - 1]
    if query in by_query and not by_query[query].get('error') and (phase not in (7,8) or by_query[query].get('phase') == phase):
        return by_query[query]
    result = {'name': record['name'], 'query': query, 'phase': phase, 'photos': []}
    try:
        url = 'https://www.flickr.com/search/?' + urllib.parse.urlencode({'text': query, 'license': ','.join(map(str, sorted(allowed)))})
        request = urllib.request.Request(url, headers={'User-Agent': 'StaticImageClient/1.0'})
        with urllib.request.urlopen(request, timeout=18) as response:
            chunks = []
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        page = b''.join(chunks).decode('utf-8')
        start = page.index('modelExport:')
        start = page.index('"search-photos-lite-models"', start)
        start = page.index('"_data":', start) + len('"_data":')
        pos = page.index('[', start) + 1
        decoder = json.JSONDecoder(); items = []
        while pos < len(page):
            while pos < len(page) and page[pos] in ' \r\n\t,':
                pos += 1
            if pos >= len(page) or page[pos] == ']':
                break
            try:
                item, end = decoder.raw_decode(page[pos:])
            except json.JSONDecodeError:
                result['partial'] = True
                break
            items.append(item); pos += end
        # 只采用完整的照片对象；网页末尾其他模型截断不影响这些公开数据。
        result['total'] = len(items)
        for item in items:
            p = item['data']
            if p.get('license') not in allowed or p.get('isPublic') is False:
                continue
            sizes = {k: v['data'] for k, v in p.get('sizes', {}).get('data', {}).items()}
            size = sizes.get('z', sizes.get('m', sizes.get('c')))
            if not size:
                continue
            image = size['url']
            result['photos'].append({'id': p['id'], 'title': p.get('title', ''), 'description': p.get('description', '')[:1600], 'author': p.get('realname') or p.get('username') or p['ownerNsid'], 'licenseId': p['license'], 'page': 'https://www.flickr.com/photos/' + (p.get('pathAlias') or p['ownerNsid']) + '/' + p['id'] + '/', 'url': 'https:' + image if image.startswith('//') else image, 'width': size['width'], 'height': size['height']})
    except Exception as error:
        result['error'] = str(error)
    return result


with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(fetch, records))
by_query.update({r['query']: r for r in results})
cache_path.write_text(json.dumps(list(by_query.values()), ensure_ascii=False, indent=2))
for r in results:
    print(json.dumps({'name': r['name'], 'query': r['query'], 'total': r.get('total'), 'error': r.get('error'), 'candidates': [(p['id'], p['title'], p['licenseId']) for p in r['photos'][:8]]}, ensure_ascii=False))
