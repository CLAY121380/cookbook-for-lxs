"""仅应用已看图批准的实拍；保护其他字段和所有已有配图。"""
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
APPROVED={'小炒肉','燕麦鸡蛋饼','空气炸锅面包片','蒸卤面','枝竹羊腩煲','麻辣香锅','汤面','胡萝卜甜糕','热干面','泰国手标红茶','奶茶','红芸豆拌饭','牛奶燕麦','微波炉荷包蛋','米粥','虎皮肘子'}
if __name__=='__main__':
    path=ROOT/'docs/recipes.json';records=json.loads(path.read_text());by={r['id']:r for r in records}
    baseline=json.loads((ROOT/'.claude/research/photo-round2-baseline.json').read_text())
    proposed=json.loads((ROOT/'.claude/research/photo-round2-proposals.json').read_text())['proposals']
    assert APPROVED<={r['name'] for r in proposed}
    for p in proposed:
        if p['name'] not in APPROVED:continue
        r=by[p['id']]
        assert not r['image'] or (r['image']==p['image'] and r['imageCredit']==p['imageCredit']), '不得替换已有配图'
        assert (ROOT/'docs'/p['image']).stat().st_size>1000
        r['image']=p['image'];r['imageCredit']=p['imageCredit']
    for old in baseline:
        r=by[old['id']]
        assert {k:v for k,v in old.items() if k not in ('image','imageCredit')}=={k:v for k,v in r.items() if k not in ('image','imageCredit')}
        if old['image']:assert r['image']==old['image'] and r['imageCredit']==old['imageCredit']
    path.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    spec=importlib.util.spec_from_file_location('catalog',ROOT/'.claude/import-catalog.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    report=m.photo_report();print(json.dumps({'applied':len(APPROVED),'photos':report['photos'],'missing':len(report['missing']),'oldPhotoAndContentPreserved':True},ensure_ascii=False))
