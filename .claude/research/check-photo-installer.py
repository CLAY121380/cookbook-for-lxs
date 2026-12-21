"""离线自检仅验证图片命名/不覆盖规则，不证明许可或照片内容；不发网络请求。"""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('installer',Path(__file__).with_name('install-all-photos.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r=next(r for r in json.loads((ROOT/'docs/recipes.json').read_text()) if r['name']=='微波葱姜黑鳕鱼')
data=(ROOT/'docs'/r['image']).read_bytes()
credit={'download':'https://live.staticflickr.com/offline-test.jpg'}
with tempfile.TemporaryDirectory(prefix='photo-installer-check-',dir=os.environ['TMPDIR']) as d:
    m.ROOT=Path(d);(m.ROOT/'docs/images/catalog').mkdir(parents=True)
    with patch('urllib.request.urlopen',side_effect=lambda *a,**k:io.BytesIO(data)):
        first={'name':'离线样本','anchor':'test','image':None,'imageCredit':None}
        assert m.install((first,credit)).get('installed')
        assert hashlib.sha256(data).hexdigest()[:10] in first['image']
        same={'name':'离线样本','anchor':'test','image':None,'imageCredit':None}
        assert m.install((same,credit)).get('installed')
        dest=m.ROOT/'docs'/first['image'];dest.write_bytes(b'protected existing file')
        other={'name':'离线样本','anchor':'test','image':None,'imageCredit':None}
        assert '摘要冲突' in m.install((other,credit))['error']
        assert dest.read_bytes()==b'protected existing file'
print('离线校验通过：摘要命名、同内容重复安装、不同内容禁止覆盖；没有网络请求')
