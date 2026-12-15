"""核验候选原页的实际许可，再下载供人工看图；不执行站点脚本。"""
import concurrent.futures
import json
import os
from pathlib import Path
import tempfile
import urllib.request
root = Path(__file__).resolve().parents[2]
input_path = root / '.claude/research/remaining-review-candidates.json'
rows = json.loads(input_path.read_text())
license_table = {
 1: ('CC BY-NC-SA 2.0','https://creativecommons.org/licenses/by-nc-sa/2.0/'),
 2: ('CC BY-NC 2.0','https://creativecommons.org/licenses/by-nc/2.0/'),
 3: ('CC BY-NC-ND 2.0','https://creativecommons.org/licenses/by-nc-nd/2.0/'),
 4: ('CC BY 2.0','https://creativecommons.org/licenses/by/2.0/'),
 5: ('CC BY-SA 2.0','https://creativecommons.org/licenses/by-sa/2.0/'),
 9: ('CC0','https://creativecommons.org/publicdomain/zero/1.0/'),
 10: ('Public Domain Mark','https://creativecommons.org/publicdomain/mark/1.0/'),
 11: ('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'),
 12: ('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),
 14: ('CC BY-NC 4.0','https://creativecommons.org/licenses/by-nc/4.0/'),
 15: ('CC BY-NC-SA 4.0','https://creativecommons.org/licenses/by-nc-sa/4.0/')}
output = root / '.claude/research/remaining-review-verified.json'
previous = {r['id']:r for r in json.loads(output.read_text())} if output.exists() else {}


def read(url):
    request = urllib.request.Request(url, headers={'User-Agent':'StaticImageClient/1.0'})
    with urllib.request.urlopen(request, timeout=20) as response:
        content_type = response.headers.get('Content-Type','')
        pieces = []
        while True:
            data = response.read(65536)
            if not data:
                break
            pieces.append(data)
        return b''.join(pieces), content_type


def verify(row):
    old = previous.get(row['id'])
    if old and old.get('file') and Path(old['file']).exists():
        return old
    row = dict(row)
    try:
        html, _ = read(row['page']); html = html.decode('utf-8')
        start = html.index('modelExport:')
        start = html.index('"photo-models":', start)
        start = html.index('[', start) + 1
        while html[start].isspace():
            start += 1
        model, _ = json.JSONDecoder().raw_decode(html[start:]); photo = model['data']
        if str(photo['id']) != str(row['id']):
            raise ValueError('原页照片ID不符')
        if photo['license'] not in license_table:
            raise ValueError('原页没有所需可改作授权')
        row['license'], row['licenseUrl'] = license_table[photo['license']]
        if row['licenseUrl'].rstrip('/') not in html:
            raise ValueError('原页实际许可链接无法确认')
        row['actualTitle'] = photo.get('title','')
        row['actualLicenseId'] = photo['license']
        data, mime = read(row['url'])
        if not mime.startswith('image/') or len(data) < 1000 or len(data) > 4_000_000:
            raise ValueError('未取得合理大小的图片')
        folder = Path(tempfile.mkdtemp(prefix='flickr-food-photo-',dir=os.environ['TMPDIR']))
        path = folder / 'photo.jpg'; path.write_bytes(data); row['file'] = str(path)
        row['evidence'] = '原页照片ID、公开许可及图片下载已核验；画面仍需主代理人工确认。'
    except Exception as error:
        row['error'] = str(error)
    return row


with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    verified = list(pool.map(verify, rows))
output.write_text(json.dumps(verified,ensure_ascii=False,indent=2))
for row in verified:
    print(json.dumps({k:row.get(k) for k in ['name','id','actualTitle','license','file','error']},ensure_ascii=False))
