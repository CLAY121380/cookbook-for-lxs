"""仅转换已下载且核验的照片；无网络请求。"""
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
records = json.loads((root / 'docs/recipes.json').read_text())
jobs = json.loads((root / '.claude/research/photo-jobs.json').read_text())
completed, failed = [], []
# 主代理查看原图后，仅截取合餐照片中的目标菜，避免其他菜占据展示卡。
crops = {'蚝油生菜': (240, 390, 110, 110), '黄焖鸡': (250, 280, 185, 350), '苦瓜排骨汤': (216, 386, 85, 318), '小米粥': (330, 440, 295, 0), '咸肉菜饭': (365, 480, 145, 20), '上汤娃娃菜': (850, 830, 0, 0)}
for job in jobs:
    if 'file' not in job:
        continue
    record = next(r for r in records if r['id'] == job['id'])
    dest = root / 'docs/images/catalog' / (job['anchor'] + '.jpg')
    try:
        args = ['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '76']
        if job['name'] in crops:
            h, w, y, x = crops[job['name']]
            args += ['-c', str(h), str(w), '--cropOffset', str(y), str(x)]
            job['credit']['changes'] = '已裁剪合餐中的目标菜、缩放和压缩'
        args += ['-Z', '960', job['file'], '--out', str(dest)]
        if record.get('imageCredit') == job['credit'] and record.get('image') == 'images/catalog/' + dest.name and dest.exists():
            continue
        subprocess.run(args, check=True, capture_output=True)
        record['image'] = 'images/catalog/' + dest.name
        record['imageCredit'] = job['credit']
        completed.append(job['name'])
    except subprocess.CalledProcessError as error:
        failed.append({'name': job['name'], 'error': error.stderr.decode('utf-8', 'replace')})
for record in records:
    credit = record.get('imageCredit')
    if credit and credit['licenseUrl'].startswith('http://creativecommons.org/'):
        credit['licenseUrl'] = 'https://' + credit['licenseUrl'][7:]
(root / 'docs/recipes.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'completed': completed, 'failed': failed, 'withPhotos': sum(bool(r['image']) for r in records) + 12}, ensure_ascii=False))
