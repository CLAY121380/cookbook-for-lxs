"""按现有菜谱绘制原创SVG成品插图；不使用照片、不访问网络。"""
from html import escape
import hashlib
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
TARGETS = ['金针菇日本豆腐煲','白菜猪肉炖粉条','葱烧鸡腿','蒜苔炒肉末','白萝卜丝汤','黄瓜皮蛋汤','桂圆红枣粥']
OUT = ROOT / 'docs/images/generated'
OUT.mkdir(parents=True, exist_ok=True)
DEFS = '''<defs>
<linearGradient id="paper" x2="1" y2="1"><stop stop-color="#f5faf8"/><stop offset="1" stop-color="#e5efed"/></linearGradient>
<linearGradient id="porcelain" x2=".4" y2="1"><stop stop-color="#ffffff"/><stop offset=".7" stop-color="#edf4f4"/><stop offset="1" stop-color="#b5cbd0"/></linearGradient>
<radialGradient id="broth"><stop stop-color="#fffcdf"/><stop offset=".75" stop-color="#efead0"/><stop offset="1" stop-color="#c9c7a5"/></radialGradient>
<radialGradient id="clear"><stop stop-color="#fffef2"/><stop offset="1" stop-color="#dce9da"/></radialGradient>
<radialGradient id="sauce"><stop stop-color="#c87832"/><stop offset=".75" stop-color="#9b4d20"/><stop offset="1" stop-color="#64331f"/></radialGradient>
<linearGradient id="gold" x2=".3" y2="1"><stop stop-color="#ffe7a7"/><stop offset=".45" stop-color="#e9aa42"/><stop offset="1" stop-color="#aa632a"/></linearGradient>
<linearGradient id="chicken" x2=".2" y2="1"><stop stop-color="#eab266"/><stop offset=".5" stop-color="#b56a35"/><stop offset="1" stop-color="#754323"/></linearGradient>
<linearGradient id="leaf" x2=".2" y2="1"><stop stop-color="#d9ef9f"/><stop offset=".6" stop-color="#91bb56"/><stop offset="1" stop-color="#4f8a47"/></linearGradient>
<linearGradient id="stem" x2="0" y2="1"><stop stop-color="#8ebc61"/><stop offset=".4" stop-color="#4d944a"/><stop offset="1" stop-color="#2d6c39"/></linearGradient>
<radialGradient id="porridge"><stop stop-color="#f4dfb0"/><stop offset="1" stop-color="#c79a58"/></radialGradient>
<radialGradient id="date"><stop stop-color="#b75f43"/><stop offset=".6" stop-color="#893e31"/><stop offset="1" stop-color="#54251f"/></radialGradient>
<filter id="shadow" x="-40%" y="-40%" width="180%" height="200%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#172e42" flood-opacity=".18"/></filter>
<clipPath id="food"><ellipse cx="480" cy="326" rx="288" ry="174"/></clipPath>
</defs>'''


def ell(x,y,rx,ry,fill,stroke='',width=1,opacity=1,angle=0):
    return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="{width}" opacity="{opacity}" transform="rotate({angle:.1f} {x:.1f} {y:.1f})"/>'


def line(d,color,width=2,opacity=1):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" opacity="{opacity}"/>'


def pos(rng,rx=255,ry=144):
    a=rng.random()*math.tau;radius=math.sqrt(rng.random())
    return 480+math.cos(a)*rx*radius,326+math.sin(a)*ry*radius


def scallion(x,y,rng):
    a=rng.randrange(180)
    return ell(x,y,8,4,'#357f49','#286338',1,1,a)+ell(x,y,4.5,2.4,'#c2e3a3',angle=a)


def tofu(x,y,a):
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})" filter="url(#shadow)"><path d="M-37 0V13C-36 33 37 33 37 13V0Z" fill="#b9752e"/><ellipse rx="38" ry="24" fill="url(#gold)" stroke="#af6d24" stroke-width="2"/><ellipse cy="-2" rx="29" ry="17" fill="#f9dea0"/><path d="M-23-11Q0-23 23-10" fill="none" stroke="#fff2c7" stroke-width="3" opacity=".7"/></g>'


def pork(x,y,a):
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})" filter="url(#shadow)"><rect x="-29" y="-14" width="58" height="28" rx="9" fill="#a96c48" stroke="#7c4a31"/><path d="M-23-7Q0-13 24-5M-22 5Q0 0 23 7" fill="none" stroke="#e0bc91" stroke-width="6"/><path d="M-20-10L12-12" stroke="#f6d9a9" stroke-width="2" opacity=".6"/></g>'


def cabbage(x,y,a):
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})"><path d="M-38 2Q-48-21-19-28Q-6-46 9-28Q36-36 38-9Q58 9 27 27Q11 46-7 30Q-44 34-38 2Z" fill="url(#leaf)" stroke="#76a354"/><path d="M-33 14Q-1 11 28-13" stroke="#edf2ce" stroke-width="12" fill="none"/><path d="M-25 17L-23-11M-4 8L0-20M13-1L27 10" stroke="#d2e6aa" stroke-width="2" fill="none"/></g>'


def cucumber(x,y,a):
    return ell(x,y,34,19,'#4e9153','#376b3a',1,angle=a)+ell(x,y,29,15,'#d1e8a7',angle=a)+ell(x,y,17,10,'#edf5cd',angle=a)+f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})"><path d="M-12-3L-4-6M7-5L14-2M-10 5L-3 7M7 6L14 3" stroke="#a9c779" stroke-width="3" stroke-linecap="round"/></g>'


def century_egg(x,y,a):
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})" filter="url(#shadow)"><path d="M-33 12Q-34-24-4-28Q23-26 35 13L-33 12Z" fill="#694436" stroke="#442d28" stroke-width="2"/><path d="M-25 7Q-25-18-3-20Q17-19 25 7Z" fill="#a37b4d"/><path d="M-16 8Q-17-12 1-12Q18-11 19 8Z" fill="#5b6651"/><path d="M-10 7Q-10-5 2-5Q11-5 13 7Z" fill="#858c66"/><path d="M-28-4Q-21-22-5-24" stroke="#c3a07a" stroke-width="2" fill="none" opacity=".5"/></g>'


def base(name,liquid,casserole=False):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="640" viewBox="0 0 960 640" role="img">',f'<title>{escape(name)} · 原创成品插图，非实拍</title>',DEFS,'<rect width="960" height="640" fill="url(#paper)"/>', '<path d="M0 582H960" stroke="#c9dad8" stroke-width="2"/>', '<ellipse cx="495" cy="548" rx="325" ry="33" fill="#829aa1" opacity=".16"/>']
    if casserole:
        parts += ['<rect x="92" y="305" width="105" height="58" rx="24" fill="#304451"/><rect x="763" y="305" width="105" height="58" rx="24" fill="#304451"/>','<ellipse cx="480" cy="354" rx="335" ry="221" fill="#263b48" filter="url(#shadow)"/>','<ellipse cx="480" cy="326" rx="322" ry="205" fill="#465d64"/>','<ellipse cx="480" cy="326" rx="302" ry="187" fill="#202f36"/>']
    else:
        parts += ['<ellipse cx="480" cy="351" rx="339" ry="216" fill="#a8bfc6" filter="url(#shadow)"/>','<ellipse cx="480" cy="326" rx="338" ry="214" fill="url(#porcelain)" stroke="#b2c9cf" stroke-width="2"/>','<ellipse cx="480" cy="326" rx="315" ry="193" fill="#fff" stroke="#193f75" stroke-width="3"/>','<ellipse cx="480" cy="326" rx="304" ry="184" fill="#f7faf5" stroke="#d8e6e3" stroke-width="2"/>']
    parts += [ell(480,326,291,177,liquid),'<g clip-path="url(#food)">']
    return parts


def finish(parts,name,description):
    parts += ['</g>', '<path d="M222 190Q458 81 733 211" fill="none" stroke="#ffffff" stroke-width="5" opacity=".28"/>',f'<text x="48" y="63" font-size="28" font-weight="700" fill="#193f75" font-family="PingFang SC,Microsoft YaHei,sans-serif">{escape(name)}</text>','<rect x="676" y="24" width="236" height="43" rx="21" fill="#fff" opacity=".95"/><text x="694" y="52" font-size="18" fill="#526578" font-family="sans-serif">原创成品插图 · 非实拍</text>',f'<desc>{escape(description)}。按本站主料和做法程序绘制的矢量示意图，不是真实照片，不用于判断份量或食物是否熟透。</desc>','</svg>']
    return ''.join(parts)


def draw(name):
    rng=random.Random(int(hashlib.sha256(name.encode()).hexdigest()[:8],16))
    sauce=name in ['金针菇日本豆腐煲','白菜猪肉炖粉条']
    dry=name in ['葱烧鸡腿','蒜苔炒肉末']
    parts=base(name,'#f1e2bb' if dry else 'url(#sauce)' if sauce else 'url(#porridge)' if name=='桂圆红枣粥' else 'url(#clear)' if name=='白萝卜丝汤' else 'url(#broth)',name=='金针菇日本豆腐煲')
    if name=='金针菇日本豆腐煲':
        for i in range(85):
            x,y=pos(rng);length=rng.randrange(65,120);parts.append(line(f'M{x:.1f} {y+20:.1f}Q{x+12:.1f} {y-16:.1f} {x+length*.35:.1f} {y-length*.55:.1f}','#f2e7c7',3.5));parts.append(ell(x+length*.35,y-length*.55,7,4.5,'#fff0cf','#c6b386',.7))
        for x,y,a in [(310,275,-18),(435,245,8),(570,260,-8),(658,338,15),(540,359,-9),(383,371,20),(458,437,5)]:parts.append(tofu(x,y,a))
        for i in range(17):
            x,y=pos(rng);parts.append(ell(x,y,6,4,'#b23c29',angle=rng.randrange(180)))
        description='砂锅中金黄圆片日本鸡蛋豆腐与细长金针菇同煲，点缀小米椒和葱花'
    elif name=='白菜猪肉炖粉条':
        for i in range(20):
            x,y=pos(rng);parts.append(cabbage(x,y,rng.randrange(180)))
        for i in range(32):
            x,y=pos(rng);parts.append(line(f'M{x-65:.1f} {y:.1f}C{x-30:.1f} {y-42:.1f} {x+82:.1f} {y+38:.1f} {x+70:.1f} {y-12:.1f}','#e4c69c',4,.7));parts.append(line(f'M{x-64:.1f} {y-1:.1f}Q{x+6:.1f} {y-18:.1f} {x+67:.1f} {y-10:.1f}','#fff0ca',1.5,.65))
        for i in range(17):
            x,y=pos(rng,225,125);parts.append(pork(x,y,rng.randrange(180)))
        description='一碗白菜、薄五花肉片与半透明玻璃粉条炖菜，汤汁棕褐，白菜嫩叶与白色菜梗可辨'
    elif name=='葱烧鸡腿':
        for i in range(59):
            x,y=pos(rng,238,132);a=rng.randrange(180);parts.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})" filter="url(#shadow)"><path d="M-28-15Q-11-31 17-19Q38-10 28 17Q10 33-19 22Q-36 9-28-15Z" fill="url(#chicken)" stroke="#81482b"/><path d="M-17-11Q0-24 18-9" fill="none" stroke="#f5cd83" stroke-width="4" opacity=".7"/><path d="M-19 6L15 12" stroke="#96562e" stroke-width="2"/></g>')
        for i in range(23):
            x,y=pos(rng,242,130);a=rng.randrange(180);parts.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})"><rect x="-25" y="-9" width="50" height="18" rx="7" fill="#d7e0a9" stroke="#9caa6c"/><path d="M-18-4H18M-19 3H18" stroke="#f5ecc8" stroke-width="3"/></g>')
        description='去骨鸡腿切成熟制金褐鸡肉丁，酱汁挂在表面，厚大葱段和绿色葱花同炒；不是整只鸡或生鸡肉'
    elif name=='蒜苔炒肉末':
        for i in range(220):
            x,y=pos(rng,244,135);a=rng.randrange(180);parts.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({a})"><rect x="-23" y="-4" width="46" height="8" rx="3" fill="url(#stem)"/><ellipse cx="-21" rx="3" ry="4" fill="#aac477"/><path d="M-16-2H18" stroke="#a0c879" stroke-width="1.3" opacity=".65"/></g>')
        for i in range(450):
            x,y=pos(rng,242,133);size=rng.uniform(4,7);parts.append(f'<path d="M{x-size:.1f} {y:.1f}L{x-size*.3:.1f} {y-size:.1f}L{x+size:.1f} {y-size*.2:.1f}L{x+size*.6:.1f} {y+size:.1f}Z" fill="{rng.choice(["#ba8962","#996a48","#c99b71","#845a40"])}" stroke="#724b35" stroke-width=".5"/>')
        description='鲜绿圆柱形蒜薹切短段与熟肉末颗粒炒匀，肉是细碎肉末而非长肉丝，不使用韭菜花替代蒜薹'
    elif name=='白萝卜丝汤':
        for i in range(125):
            x,y=pos(rng);length=rng.randrange(38,112);bend=rng.randrange(-20,20);parts.append(line(f'M{x-length/2:.1f} {y:.1f}Q{x:.1f} {y+bend:.1f} {x+length/2:.1f} {y-8:.1f}','#fffef1',2.8,.9))
        for i in range(27):
            x,y=pos(rng);parts.append(ell(x,y,rng.uniform(1.5,3.8),rng.uniform(1,2.5),'#d2d7bb',opacity=.5))
        description='清淡的白萝卜细丝汤，白萝卜呈细长半透明丝状浸在清汤中，不画成大萝卜块，也不加入肉块'
    elif name=='黄瓜皮蛋汤':
        for i in range(20):
            x,y=pos(rng,245,140);parts.append(cucumber(x,y,rng.randrange(180)))
        for i in range(10):
            x,y=pos(rng,220,120);parts.append(century_egg(x,y,rng.randrange(-45,45)))
        for i in range(12):
            x,y=pos(rng);parts.append(ell(x,y,2,1.5,'#c7cea5',opacity=.4))
        description='浅乳白汤中有带绿皮的黄瓜薄片、深褐皮蛋蛋白和灰绿色蛋黄楔块，撒葱花；是汤而非凉拌菜'
    else:
        for i in range(225):
            x,y=pos(rng,265,151);parts.append(ell(x,y,rng.uniform(2.5,4.7),rng.uniform(1.2,2.4),rng.choice(['#fff0cb','#eacf99','#f2deb4']),opacity=.65,angle=rng.randrange(180)))
        for x,y,a in [(301,270,-25),(519,242,10),(660,341,-15),(432,411,26),(574,427,-8)]:
            parts.append(ell(x,y,24,38,'url(#date)','#672f26',1,1,a));parts.append(f'<g transform="rotate({a} {x} {y})">'+line(f'M{x-10} {y-27}Q{x-16} {y} {x-8} {y+28}','#c67d59',1.5,.65)+line(f'M{x+8} {y-27}Q{x+16} {y} {x+7} {y+30}','#592921',2,.6)+'</g>')
        for i in range(14):
            x,y=pos(rng,230,130);parts.append(ell(x,y,18,12,'#cfab74','#b18b56',1,.9,rng.randrange(180)));parts.append(ell(x-4,y-3,8,4,'#fae8b8',opacity=.5))
        description='浓稠糯米粥中同时可见红褐色带皱纹的红枣和浅琥珀色桂圆肉，展示桂圆、红枣和糯米三种主料，不用普通白粥代替'
    if name!='白萝卜丝汤' and name!='桂圆红枣粥':
        for i in range(19):
            x,y=pos(rng,250,146);parts.append(scallion(x,y,rng))
    return finish(parts,name,description)


path=ROOT/'docs/recipes.json';records=json.loads(path.read_text())
for name in TARGETS:
    record=next(r for r in records if r['name']==name)
    dest=OUT/(record['anchor']+'.svg');dest.write_text(draw(name),encoding='utf-8')
    record['image']='images/generated/'+dest.name
    record['imageCredit']={'kind':'illustration','author':'本站原创制图','title':name+'成品示意图','license':'原创成品插图 · 非实拍','licenseUrl':'./generated-images.md','url':'./'+record['image'],'description':'按本站菜谱主要食材与成品形态程序绘制的原创SVG插图，非实拍照片；未使用第三方图片。','changes':'原创矢量绘制；示意，不用于判断份量、营养或熟透程度'}
    record.pop('imageError',None)
    if name=='蒜苔炒肉末':
        for section in record['sections']:
            if section['title']=='操作':
                for block in section['blocks']:
                    if block['text'].startswith('五花肉切 5mm') or '五花肉切成 5mm' in block['text']:
                        block['text']='五花肉切成细小肉末，备用。'
                        record['contentNote']='原文此步写“切成丝状”，与菜名“肉末”不一致；本站仅将此步纠正为切末，其余做法保留。'
path.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'generated':TARGETS,'photos':12+sum(bool(r['image']) and r.get('imageCredit',{}).get('kind')!='illustration' for r in records),'illustrations':sum(r.get('imageCredit',{}).get('kind')=='illustration' for r in records),'missing':sum(not r['image'] for r in records)},ensure_ascii=False))
