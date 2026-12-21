"""下载已经核对许可的候选用于本地看图；看图通过前不修改菜谱正文数据。"""
import concurrent.futures
import html
import importlib.util
import json
from pathlib import Path
import re
import urllib.parse

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('installer',Path(__file__).with_name('install-all-photos.py'))
installer=importlib.util.module_from_spec(spec);spec.loader.exec_module(installer)
SELECTED={'乡村啤酒鸭':'3157938447','姜葱捞鸡':'14701393404','小炒肉':'10227239473','燕麦鸡蛋饼':'4335314624','牛奶燕麦':'49653765261','空气炸锅脆皮现腌炸鸡':'53611178185','空气炸锅面包片':'52972870949','蒸卤面':'301632082','虎皮肘子':'4247173526','枝竹羊腩煲':'299414798','麻辣香锅':'13380543514','汤面':'1506705968'}
NOTES={'利提巧卡':'原图为同菜的炸制版本，本站做法为烤制，不代表本次配方实拍。','微波炉荷包蛋':'原图为同菜的水波蛋成品，不代表本次微波炉操作实拍。','泰国手标红茶':'原图为泰式奶茶成品，不代表本次制作实拍或对手标品牌的认证。','红芸豆拌饭':'原图为红芸豆咖喱与米饭分装版本，食用时拌合；配料以站内原文为准。','鸡蛋花':'原图为蛋花汤成品，仅参考蛋花外观，不证明原文冲泡方法或食疗功效。','汤面':'原图为阳春面清汤面版本；配料及用量以站内正文为准。','空气炸锅面包片':'原图为同菜烤吐司成品，不代表本次空气炸锅操作实拍。'}

if __name__=='__main__':
    records=json.loads((ROOT/'docs/recipes.json').read_text());by={r['name']:r for r in records}
    baseline=ROOT/'.claude/research/photo-round2-baseline.json'
    if not baseline.exists():baseline.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    candidates=json.loads((ROOT/'.claude/research/photo-round2-candidates.json').read_text());jobs=[]
    for name,pid in SELECTED.items():
        p=next(p for r in candidates if r['name']==name for p in r['photos'] if p['id']==pid)
        license_name,license_url=installer.LICENSES[p['licenseId']]
        credit={'author':html.unescape(re.sub('<[^>]*>','',p['author'])),'title':p['title'],'url':p['page'],'license':license_name,'licenseUrl':license_url,'download':p['url']}
        jobs.append((dict(by[name]),credit))
    commons=json.loads((ROOT/'.claude/research/commons-round2-candidates.json').read_text())
    for p in commons['photos']:
        if p.get('error'):continue
        credit={k:p[k] for k in ('author','title','url','license','licenseUrl','download')}
        jobs.append((dict(by[p['name']]),credit))
    for record,credit in jobs:
        assert not record['image'], '不得替换已有配图：'+record['name']
        assert credit['author'] and credit['licenseUrl'].startswith('https://creativecommons.org/')
        credit['changes']='按公开许可图源提供的图片版本转载，未主动裁剪或改作；同菜成品外观参考，配料和用量以站内原文为准。'+NOTES.get(record['name'],'')
    results=[];blocked=set()
    for i in range(0,len(jobs),2):
        batch=[job for job in jobs[i:i+2] if urllib.parse.urlsplit(job[1]['download']).hostname not in blocked]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:done=list(pool.map(installer.install,batch))
        results+=done
        for job,result in zip(batch,done):
            if '429' in result.get('error','') or '403' in result.get('error',''):
                blocked.add(urllib.parse.urlsplit(job[1]['download']).hostname)
    proposed=[{'id':r['id'],'name':r['name'],'image':r['image'],'imageCredit':r['imageCredit']} for r,c in jobs if r['image']]
    (ROOT/'.claude/research/photo-round2-proposals.json').write_text(json.dumps({'proposals':proposed,'results':results},ensure_ascii=False,indent=2)+'\n')
    (ROOT/'docs/photo-round2-review.json').write_text(json.dumps(proposed,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'downloaded':len(proposed),'errors':[r for r in results if 'error' in r],'dishes':[r['name'] for r in proposed]},ensure_ascii=False))
