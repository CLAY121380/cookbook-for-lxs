import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {readFile} from 'node:fs/promises';
import {extraDishes} from '../docs/dishes.mjs';

const load = async name => JSON.parse(await readFile(new URL(`../docs/${name}`, import.meta.url), 'utf8'));

test('362 道已发布菜谱能从保留的原文区块重复生成购物食材和用量标记', () => {
  const importer = fileURLToPath(new URL('../.claude/import-catalog.py', import.meta.url));
  const code = `
import copy, importlib.util, json, sys
spec = importlib.util.spec_from_file_location('catalog', sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
catalog = json.loads((m.ROOT / 'docs/ingredients.json').read_text())
words = [(word, row[0]) for rows in catalog.values() for row in rows for word in row]
words.sort(key=lambda entry: -len(entry[0]))
condiments = {row[0] for group, rows in catalog.items() if '调味' in group for row in rows}
records = json.loads((m.ROOT / 'docs/recipes.json').read_text())
assert len(records) == 362
for record in records:
    rebuilt = copy.deepcopy(record)
    m.refresh_foods(rebuilt, words, condiments)
    assert rebuilt == record, record['name']
`;
  execFileSync('python3', ['-I', '-B', '-c', code, importer], {encoding: 'utf8'});
});
test('导入器处理括号图片、空行标题、工具过滤及无明确总耗时，不执行原文HTML', () => {
  const code = `
import importlib.util, tempfile
from pathlib import Path
spec=importlib.util.spec_from_file_location('catalog', '${fileURLToPath(new URL('../.claude/import-catalog.py', import.meta.url))}')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m.image_links('![冰粉](./石凉粉(冰粉)成品1.jpg)')[0][3]=='./石凉粉(冰粉)成品1.jpg'
assert m.plain('搅拌![图](./配料(1).png)完成')=='搅拌完成'
assert m.foods('- 鸡蛋\\n- 筷子\\n- 烤箱\\n- 食用盐', [('鸡蛋','鸡蛋'),('盐','盐')])==['鸡蛋','盐']
assert m.foods('- 125ml 淡奶油\\n- 1 袋半成品薯条\\n- 1 个空气炸锅', [])==['淡奶油','半成品薯条']
assert m.foods('- 工具\\n- 微波炉\\n- 原料：\\n- 熟透的牛油果\\n- 小豆蔻粉（可选）', [('牛油果','牛油果')])==['牛油果']
assert m.foods('- 调味料：火锅底料、花生酱\\n- 原料：荞麦面、生菜', [])==['火锅底料','花生酱','荞麦面','生菜']
assert m.foods('- 青蟹\\n- 肉蟹 1 只\\n- 圆碟子\\n- 蒸架', [('螃蟹','螃蟹')])==['螃蟹']
assert m.foods('- 食盐 2g，参考估算值。\\n- 糖 3g', [('食盐','盐')])==['盐','白糖']
assert m.foods('- 奇亚籽 24g\\n- 葡萄柚 1 个\\n- 每平匙约能盛装 2g 食盐\\n- 油的质量 = 3g', [('葡萄','葡萄')], quantities=True)==['奇亚籽','葡萄柚']
assert m.duration('制作需1小时，加上腌制时间共约1小时45分钟')==(105.0,'1小时45分钟')
assert m.duration('实际操作1小时，加上冷藏共约4小时')==(240.0,'4小时')
assert m.duration('泡发1小时，再煮20分钟')==(None,None)
assert m.duration('从准备到上桌需要20～30分钟')==(30,'20～30分钟')
assert m.duration('预计1～2小时')==(120.0,'1～2小时')
assert m.duration('需要半小时')==(30,'半小时')
with tempfile.TemporaryDirectory() as d:
 root=Path(d); p=root/'dishes/drink/测试.md'; p.parent.mkdir(parents=True)
 p.write_text('\\n# 测试的做法\\n说明\\n## 必备原料和工具\\n- 鸡蛋\\n## 计算\\n- 鸡蛋 1 个\\n## 操作\\n1. 煮 5 分钟\\n2. <script>alert(1)</script>\\n## 附加内容\\n说明')
 r=m.parse_recipe(p, root, [('鸡蛋','鸡蛋')], set())
 assert r['name']=='测试' and r['minutes'] is None and r['type']=='饮品'
 assert len(r['sections'])==5 and r['sections'][3]['blocks'][1]['text']=='<script>alert(1)</script>'
 html=m.version_html(r,'native'); assert '<script>' not in html and '&lt;script&gt;' in html
print('parser assertions passed')
`;
  assert.match(execFileSync('python3', ['-I', '-c', code], {encoding:'utf8'}), /parser assertions passed/);
});

test('374篇上游原文逐篇映射站内条目，模板排除，两个原文版本不重复抽选', async () => {
  const manifest = await load('howtocook-coverage.json'), records = await load('recipes.json');
  const html = await readFile(new URL('../docs/index.html', import.meta.url), 'utf8');
  assert.match(manifest.commit, /^[a-f0-9]{40}$/);
  assert.equal(manifest.entries.length, 374);
  assert.equal(new Set(manifest.entries.map(r => r.path)).size, 374);
  assert.equal(records.length, 362); assert.equal(extraDishes.length, records.length);
  assert.equal(manifest.entries.filter(r => r.mode === 'native-version').length, 2);
  for (const entry of manifest.entries) {
    assert.ok(!entry.path.startsWith('template/'));
    assert.match(entry.upstreamHash, /^[a-f0-9]{64}$/);
    assert.ok(records.some(r => r.anchor === entry.anchor) || html.includes(`id="${entry.anchor}"`), entry.path);
    if (entry.mode === 'native-version') {
      assert.ok(html.includes(`howtocook-version:${entry.anchor}`));
      assert.ok(html.includes(encodeURI(entry.path)), entry.path);
    }
  }
  assert.equal(records.filter(r => r.name === '麻婆豆腐' || r.name === '西红柿炒鸡蛋').length, 0);
});

test('配图审计逐项列出真实照片缺口，不将旧七张插图算作实拍', async () => {
  const report = await load('howtocook-photos.json'), records = await load('recipes.json');
  assert.deepEqual(report.missing.map(r => r.id).sort(), records.filter(r => !r.image).map(r => r.id).sort());
  assert.equal(report.photos, records.filter(r => r.image && r.imageCredit?.kind !== 'illustration').length + 12);
  assert.equal(report.illustrations, records.filter(r => r.imageCredit?.kind === 'illustration').length);
  assert.equal(report.photos + report.illustrations, 374);
  assert.equal(report.missing.length, 0);
  const status = await readFile(new URL('../docs/howtocook-coverage.md', import.meta.url), 'utf8');
  assert.ok(status.includes(`无配图 ${report.missing.length} 道`));
  assert.ok(status.includes(report.missing.length ? '全量站内图文目标尚未完成' : '全部已有站内图文'));
  for (const missing of report.missing.filter(r => r.candidate)) {
    assert.equal(records.find(r => r.id === missing.id).image, null);
    assert.match(missing.candidate.url, /^https:\/\/commons\.wikimedia\.org\/wiki\/File:/);
    assert.ok(missing.candidate.author && missing.candidate.license);
    assert.match(missing.candidate.licenseUrl, /^https:\/\/creativecommons\.org\//);
    assert.match(missing.reason, /候选.*429.*画面核验/);
  }
  for (const r of records.filter(r => r.image)) assert.ok(r.imageCredit?.author && r.imageCredit?.license && r.imageCredit?.url, r.name);
  for (const name of ['金针菇日本豆腐煲','白菜猪肉炖粉条','葱烧鸡腿','蒜苔炒肉末','白萝卜丝汤','黄瓜皮蛋汤','桂圆红枣粥']) {
    assert.equal(records.find(r => r.name === name).imageCredit?.kind, 'illustration');
  }
  for (const name of ['微波炉蒸蛋','蒸水蛋','蒸箱鸡蛋羹','速冻水饺']) {
    const r = records.find(r => r.name === name);
    assert.ok(r.image && r.imageCredit?.kind !== 'illustration');
    assert.match(r.imageCredit.changes, /非.*实拍|不是.*实拍/);
  }
});
