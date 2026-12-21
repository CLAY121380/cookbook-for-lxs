"""复用 Flickr 公开搜索页照片模型；仅检索 CC BY/BY-SA/CC0/公有领域候选。"""
import concurrent.futures
import importlib.util
import json
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('queries', Path(__file__).with_name('search-all-photos.py'))
queries = importlib.util.module_from_spec(spec); spec.loader.exec_module(queries)
PRIORITY = ['Mojito莫吉托','B52轰炸机','长岛冰茶','印度奶茶','奶茶','杨枝甘露','牛油果拉西','黄油鸡','凉皮','鹰嘴豆炸饼','印度土豆花菜','印度烤饼','印度焖饭','利提巧卡','螺蛳粉','热干面','奶油蘑菇汤','草莓冰淇淋','奥利奥冰淇淋','温泉蛋','溏心蛋','美式炒蛋','鸡蛋三明治','手抓饼','蒸花卷','水煮玉米','南派红烧肉','烤鸡翅','煎烤羊排','冬瓜茶','猪油拌饭','糖醋汁','葱油','罗宋汤','杀猪菜','奶茶','完美水煮蛋','吐司果酱','印度葫芦丸子','金钱蛋']


def search(name, query=None):
    query = query or queries.ENGLISH.get(name, name)
    result = {'name':name,'query':query,'photos':[]}
    try:
        url = 'https://www.flickr.com/search/?' + urllib.parse.urlencode({'text':query,'license':'4,5,9,10'})
        request = urllib.request.Request(url,headers={'User-Agent':'StaticImageClient/1.0'})
        with urllib.request.urlopen(request,timeout=25) as response:
            chunks=[]
            while True:
                chunk=response.read(65536)
                if not chunk:break
                chunks.append(chunk)
            page=b''.join(chunks).decode('utf8')
        start=page.index('modelExport:');start=page.index('"search-photos-lite-models"',start);start=page.index('"_data":',start)+len('"_data":');pos=page.index('[',start)+1
        decoder=json.JSONDecoder();items=[]
        while pos<len(page):
            while pos<len(page) and page[pos] in ' \r\n\t,':pos+=1
            if pos>=len(page) or page[pos]==']':break
            try:item,end=decoder.raw_decode(page[pos:])
            except json.JSONDecodeError:break
            items.append(item);pos+=end
        for item in items:
            p=item['data']
            if p.get('license') not in {4,5,9,10} or p.get('isPublic') is False:continue
            sizes={k:v['data'] for k,v in p.get('sizes',{}).get('data',{}).items()};size=sizes.get('z',sizes.get('m',sizes.get('c')))
            if not size:continue
            image=size['url']
            result['photos'].append({'id':p['id'],'title':p.get('title',''),'description':p.get('description','')[:1800], 'author':p.get('realname') or p.get('username') or p['ownerNsid'],'licenseId':p['license'],'page':'https://www.flickr.com/photos/'+(p.get('pathAlias') or p['ownerNsid'])+'/'+p['id']+'/', 'url':'https:'+image if image.startswith('//') else image,'width':size['width'],'height':size['height']})
    except Exception as error:result['error']=str(error)
    return result


if __name__=='__main__':
    missing={r['name'] for r in json.loads((ROOT/'docs/recipes.json').read_text()) if not r['image']}
    names=[n for n in dict.fromkeys(PRIORITY) if n in missing]
    cache_path=ROOT/'.claude/research/all-flickr-candidates.json'
    cached={r['name']:r for r in json.loads(cache_path.read_text()) if 'error' not in r} if cache_path.exists() else {}
    results=list(cached.values());names=[n for n in names if n not in cached]
    names += sorted(n for n in missing if n not in cached and n not in names)
    for i in range(0,len(names),2):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: batch=list(pool.map(search,names[i:i+2]))
        results+=batch
        if any('429' in r.get('error','') or '403' in r.get('error','') for r in batch):break
    (ROOT/'.claude/research/all-flickr-candidates.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'searched':len(results),'withCandidates':sum(bool(r['photos']) for r in results),'errors':[(r['name'],r['error']) for r in results if 'error' in r]},ensure_ascii=False))
