"""安装已逐项核对菜名和许可的真实照片；不修改已有照片、插图或正文。"""
import concurrent.futures
import html
import hashlib
from http.client import IncompleteRead
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
SELECTED={'印度土豆花菜':'8545270683','印度烤饼':'52403274852','草莓冰淇淋':'6469997659','美式炒蛋':'29307696265','南派红烧肉':'5982983729','B52轰炸机':'54343928364','长岛冰茶':'3817738094','印度奶茶':'5451020865','奶茶':'2518188391','黄油鸡':'4837735270','凉皮':'47012322722','鹰嘴豆炸饼':'415767394','印度焖饭':'2496789403','螺蛳粉':'9923827643','奥利奥冰淇淋':'7505700510','温泉蛋':'6855110366','溏心蛋':'14290503042','鸡蛋三明治':'19441805331','水煮玉米':'6737786257','烤鸡翅':'5476503422','煎烤羊排':'4624324328','冬瓜茶':'4443439738','印度葫芦丸子':'37092647266','奶油蘑菇汤':'2287144051','罗宋汤':'4654310052','手抓饼':'24858469058','杨枝甘露':'3285552727','吐司果酱':'16768443026'}
SELECTED.update({'长岛冰茶':'49886417108','奶茶':'16338011772','煎烤羊排':'4896761849','手抓饼':'31075558456','鹰嘴豆炸饼':'3933231871','蒸花卷':'2640321485','Mojito莫吉托':'3697467059','完美水煮蛋':'7177637421','半成品意面':'6833838123','可乐桶':'50638749517','咖喱炒蟹':'4923465922','响油鳝丝':'1864486680','太阳蛋':'9604241279','微波炉蛋糕':'3302974022','意式香肠北非蛋':'50030066238','炸洋葱花':'14141878013','照烧鸡腿饭':'15568930','电饭煲蒸米饭':'22728324083','番茄红酱':'6935254333','米粥':'36621724364','红烧鱼头':'2059194718','红烧鲤鱼':'240473209','蒸卤面':'53497361985','速冻水饺':'52948243267','酸辣蕨根粉':'5633111798','金枪鱼酱三明治':'8639755707','麻油拌面':'51330683812'})
SELECTED.update({'炸洋葱花':'5021543677','黄油鸡':'35608944206'})
for name in ('冬瓜茶','蒸卤面','速冻水饺','奶茶','番茄红酱','米粥'): SELECTED.pop(name,None)
LICENSES={4:('CC BY 2.0','https://creativecommons.org/licenses/by/2.0/'),5:('CC BY-SA 2.0','https://creativecommons.org/licenses/by-sa/2.0/'),9:('CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/'),10:('Public Domain Mark','https://creativecommons.org/publicdomain/mark/1.0/')}


def install(job):
    record,credit=job
    if record['image']: return {'name':record['name'],'kept':True}
    try:
        url=credit['download']
        host=urllib.parse.urlsplit(url).hostname
        assert host and (host.endswith('.staticflickr.com') or host in ('upload.wikimedia.org','thumb.wikimedia.org')), '不是已选平台的图片主机'
        # 每份外部文件放入独立空目录，仅按数据检查，绝不运行。
        with tempfile.TemporaryDirectory(prefix='recipe-photo-',dir=os.environ['TMPDIR']) as d:
            request=urllib.request.Request(url,headers={'User-Agent':'StaticImageClient/1.0'})
            with urllib.request.urlopen(request,timeout=30) as response:
                chunks=[]
                while True:
                    try:chunk=response.read(65536)
                    except IncompleteRead as error:
                        chunks.append(error.partial);break
                    if not chunk:break
                    chunks.append(chunk)
            data=b''.join(chunks);p=Path(d)/'photo';p.write_bytes(data)
            extension='.jpg' if data.startswith(b'\xff\xd8') and data.rstrip().endswith(b'\xff\xd9') else '.png' if data.startswith(b'\x89PNG') and b'IEND' in data[-12:] else '.webp' if data[:4]==b'RIFF' and data[8:12]==b'WEBP' and int.from_bytes(data[4:8],'little')+8==len(data) else None
            assert len(data)>1000 and extension, f'非完整照片：{data[:12]!r}，{len(data)} 字节'
            dest=ROOT/'docs/images/catalog'/(record['anchor']+'-photo-'+hashlib.sha256(data).hexdigest()[:10]+extension)
            assert not dest.exists() or dest.read_bytes()==data, '候选图片摘要冲突，拒绝覆盖已有文件'
            dest.write_bytes(data)
        record['image']='images/catalog/'+dest.name;record['imageCredit']={k:v for k,v in credit.items() if k!='download'}
        return {'name':record['name'],'installed':True}
    except Exception as error:return {'name':record['name'],'error':str(error)}


if __name__=='__main__':
    records=json.loads((ROOT/'docs/recipes.json').read_text());by={r['name']:r for r in records}
    candidates={r['name']:r for r in json.loads((ROOT/'.claude/research/all-flickr-candidates.json').read_text())}
    jobs=[]
    for name,photo_id in SELECTED.items():
        p=next(p for p in candidates[name]['photos'] if p['id']==photo_id)
        assert p['author'] and p['page'].startswith('https://www.flickr.com/photos/')
        license_name,license_url=LICENSES[p['licenseId']]
        credit={'author':html.unescape(re.sub('<[^>]+>','',p['author'])),'title':p['title'],'url':p['page'],'license':license_name,'licenseUrl':license_url,'download':p['url'],'changes':'转载公开许可原图，未裁剪或改作；同菜成品外观参考，配料与份量以站内原文为准'}
        jobs.append((by[name],credit))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(install,jobs))
    (ROOT/'docs/recipes.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'.claude/research/installed-all-photos.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    spec=importlib.util.spec_from_file_location('catalog',ROOT/'.claude/import-catalog.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.photo_report()
    print(json.dumps({'installed':sum(r.get('installed',False) for r in results),'kept':sum(r.get('kept',False) for r in results),'errors':[r for r in results if 'error' in r]},ensure_ascii=False))
