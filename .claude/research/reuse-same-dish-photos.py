"""同菜不同设备版本复用已核验实拍，明确说明并非本次做法实拍。"""
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'docs/recipes.json'
records=json.loads(path.read_text());by={r['name']:r for r in records}
for name in ('微波炉蒸蛋','蒸水蛋','蒸箱鸡蛋羹'):
    r=by[name]
    if r['image']: continue
    r['image']='images/steamed-eggs.jpg'
    r['imageCredit']={'author':'Tam3415','title':'Chinese steamed eggs (cropped)','url':'https://commons.wikimedia.org/wiki/File:Chinese_steamed_eggs_(cropped).jpg','license':'CC BY 2.0','licenseUrl':'https://creativecommons.org/licenses/by/2.0/','changes':'沿用站内同菜的蒸锅版本照片，仅缩放、压缩；不是本次设备或做法的实拍，实际操作以各道原文为准'}
r=by['速冻水饺'];original=by['手工水饺']
if not r['image']:
    assert original['image'] and original['imageCredit'].get('kind')!='illustration'
    r['image']=original['image'];r['imageCredit']=dict(original['imageCredit'])
    r['imageCredit']['changes']+='；同菜的水煮饺子成品参考，非所购速冻产品实拍，具体馅料以包装为准'
path.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('catalog',ROOT/'.claude/import-catalog.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.photo_report()
print('同菜实拍复用完成：三个蒸蛋版本及速冻水饺，出处与版本差异已注明')
