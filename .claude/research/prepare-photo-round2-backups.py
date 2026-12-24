"""只用已有许可缓存中的替代照片，不重试已失败的图片地址。"""
import concurrent.futures
import importlib.util
import json
from pathlib import Path
import html
import re
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('installer',Path(__file__).with_name('install-all-photos.py'));installer=importlib.util.module_from_spec(s);s.loader.exec_module(installer)
SELECTED={'奶茶':'14185031420','酸梅汤（半成品加工）':'12945849714','红芸豆拌饭':'3819680934','牛奶燕麦':'49654044897','虎皮肘子':'4246400155','微波炉荷包蛋':'3278735040','米粥':'52186763832'}
NOTES={'微波炉荷包蛋':'原图为同菜的微波水波蛋配面包版本，配菜不计入本页用料。','红芸豆拌饭':'原图为同菜的红芸豆咖喱拌饭，份量以站内原文为准。'}
if __name__=='__main__':
    records=json.loads((ROOT/'docs/recipes.json').read_text());by={r['name']:r for r in records}
    rows=json.loads((ROOT/'.claude/research/photo-round2-candidates.json').read_text())+json.loads((ROOT/'.claude/research/all-flickr-candidates.json').read_text())
    jobs=[]
    for name,pid in SELECTED.items():
        if by[name]['image']:continue
        p=next(p for r in rows if r['name']==name for p in r['photos'] if p['id']==pid)
        license_name,license_url=installer.LICENSES[p['licenseId']]
        credit={'author':html.unescape(re.sub('<[^>]*>','',p['author'])),'title':p['title'],'url':p['page'],'license':license_name,'licenseUrl':license_url,'download':p['url'],'changes':'按公开许可图源提供的版本转载，未主动裁剪或改作；同菜成品外观参考，用料与份量以原文为准。'+NOTES.get(name,'')}
        jobs.append((dict(by[name]),credit))
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(installer.install,jobs))
    proposals=[{'id':r['id'],'name':r['name'],'image':r['image'],'imageCredit':r['imageCredit']} for r,c in jobs if r['image']]
    path=ROOT/'.claude/research/photo-round2-proposals.json';out=json.loads(path.read_text());out['proposals']+=proposals;out['results']+=results;path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'docs/photo-round2-review.json').write_text(json.dumps(proposals,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'downloaded':len(proposals),'dishes':[r['name'] for r in proposals],'errors':[r for r in results if 'error' in r]},ensure_ascii=False))
