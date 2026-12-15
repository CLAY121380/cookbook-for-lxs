"""下载经研究报告核验的照片，以及源站成品图；不改图片、不自动发布。"""
import concurrent.futures
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parents[1]
records = json.loads((root / 'docs/recipes.json').read_text())
source_rows = json.loads((Path(sys.argv[1]) / 'manifest.json').read_text())
jobs = []
for part in (1, 2, 3):
    for photo in json.loads((root / f'.claude/research/photos-{part}.json').read_text()):
        if photo.get('found'):
            record = next(r for r in records if r['name'] == photo['name'])
            jobs.append({'id': record['id'], 'name': record['name'], 'anchor': record['anchor'], 'url': photo['url'], 'credit': {'author': photo['author'], 'license': photo['license'], 'licenseUrl': photo['licenseUrl'], 'url': photo['descriptionUrl'], 'description': photo['evidence'], 'changes': '仅缩放、压缩'}})
for i, (record, source) in enumerate(zip(records, source_rows)):
    if record['image'] or not source['images'] or source['name'] == '台式卤肉饭':
        continue
    text = Path(source['file']).read_text()
    images = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', text)
    selected = images[-1] if i in (17, 23, 54, 58, 69, 76, 80, 102, 104) else images[0]
    url = urllib.parse.urljoin('https://raw.githubusercontent.com/Anduin2017/HowToCook/master/dishes/' + source['path'], selected[1].replace('\n', ''))
    url = urllib.parse.quote(urllib.parse.unquote(url), safe=':/')
    jobs.append({'id': record['id'], 'name': record['name'], 'anchor': record['anchor'], 'url': url, 'credit': {'author': 'HowToCook 贡献者', 'license': 'Unlicense', 'licenseUrl': 'https://github.com/Anduin2017/HowToCook/blob/master/LICENSE', 'url': url.replace('raw.githubusercontent.com/Anduin2017/HowToCook/master/', 'github.com/Anduin2017/HowToCook/blob/master/'), 'description': selected[0], 'changes': '仅缩放、压缩'}})


cache_path = root / '.claude/research/photo-jobs.json'
cache = {j['url']: j for j in json.loads(cache_path.read_text())} if cache_path.exists() else {}

def download(job):
    old = cache.get(job['url'], {})
    if old.get('file') and Path(old['file']).exists():
        job['file'] = old['file']
        return
    directory = Path(tempfile.mkdtemp(prefix='verified-photo-', dir=os.environ['TMPDIR']))
    try:
        with urllib.request.urlopen(urllib.request.Request(job['url'], headers={'User-Agent': 'StaticImageClient/1.0'}), timeout=25) as response:
            if not response.headers.get('Content-Type', '').startswith('image/'):
                raise ValueError('服务器没有返回图片')
            pieces = []
            while True:
                data = response.read(65536)
                if not data:
                    break
                pieces.append(data)
            data = b''.join(pieces)
        if len(data) < 1000 or len(data) > 10_000_000:
            raise ValueError('图片大小异常')
        photo = directory / 'photo.jpg'
        photo.write_bytes(data)
        job['file'] = str(photo)
    except Exception as error:
        job['error'] = str(error)


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    list(executor.map(download, jobs))
(root / '.claude/research/photo-jobs.json').write_text(json.dumps(jobs, ensure_ascii=False, indent=2))
print(json.dumps({'jobs': len(jobs), 'downloaded': sum('file' in j for j in jobs), 'failed': [{'name': j['name'], 'error': j['error']} for j in jobs if 'error' in j]}, ensure_ascii=False))
