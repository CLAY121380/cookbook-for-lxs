"""只安装本轮逐张核验的目标照片，不访问网络、不改其他菜或功能代码。"""
import json
from pathlib import Path
import subprocess
import re
import hashlib
root = Path(__file__).resolve().parents[2]
path = root / 'docs/recipes.json'
records = json.loads(path.read_text())
selected = json.loads((root / '.claude/research/remaining-photos-selected.json').read_text())
completed = []
for photo in selected:
    record = next(r for r in records if r['name'] == photo['name'])
    source = Path(photo['file'])
    if not source.is_file():
        raise ValueError('缺少已核验图片：' + photo['name'])
    dest = root / 'docs/images/catalog' / (record['anchor'] + '.jpg')
    if 'ND' in photo['credit']['license']:
        photo['credit']['sourceSha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    if record.get('image') and record.get('imageCredit') == photo['credit'] and dest.exists():
        continue
    if 'ND' in photo['credit']['license']:
        if photo.get('crop'):
            raise ValueError('禁止改作的图片不能裁剪：' + photo['name'])
        data = source.read_bytes(); dest.write_bytes(data)
        record['image'] = 'images/catalog/' + dest.name
        record['imageCredit'] = photo['credit']
        record['imageCredit']['sourceSha256'] = hashlib.sha256(data).hexdigest()
        record.pop('imageError', None); completed.append(photo['name']); continue
    args = ['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '76']
    if photo.get('crop'):
        h, w, y, x = photo['crop']; args += ['-c', str(h), str(w), '--cropOffset', str(y), str(x)]
    dimensions = subprocess.check_output(['sips','-g','pixelWidth','-g','pixelHeight',str(source)], text=True)
    pixels = [int(n) for n in re.findall(r'pixel(?:Width|Height): (\d+)',dimensions)]
    if photo.get('crop'):
        pixels = list(photo['crop'][:2])
    if pixels and max(pixels) > 960:
        args += ['-Z','960']
    args += [str(source), '--out', str(dest)]
    subprocess.run(args, check=True, capture_output=True)
    record['image'] = 'images/catalog/' + dest.name
    record['imageCredit'] = photo['credit']
    record.pop('imageError', None)
    completed.append(photo['name'])
path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'installed': completed, 'withPhotos': sum(bool(r['image']) for r in records) + 12, 'missing': [r['name'] for r in records if not r['image']]}, ensure_ascii=False))
