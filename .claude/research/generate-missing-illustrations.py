"""仅为仍缺图菜生成原创SVG；每道显式确定形态，不替换已有图片或修改正文。"""
from html import escape
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('art',Path(__file__).with_name('generate-dish-illustrations.py'))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
# 每项均按原文做法区分，不能按相似菜名自动猜形态或用照片冒充。
PLANS={r.split('|')[0]:r.split('|')[1:] for r in '''肉蟹煲|crab|potato,noodle,pepper|酱汁砂锅中有蟹块、土豆和年糕片
葱油桂鱼|fish|scallion,pepper|整条桂鱼搭配姜葱丝和小米椒，淋蒸鱼汁
酱炖蟹|crab|scallion|蟹块在深棕酱汁中炖煮，蟹钳可辨
蛋煎糍粑|cake|ricecake,egg|金黄长方形糍粑裹鸡蛋煎熟，非萝卜糕
韩国麻药鸡蛋|egg|scallion,pepper|酱油腌制的半熟鸡蛋切半，配葱和辣椒
山西炒西红柿酱|sauce|tomato,scallion|碗中红色番茄浇头，含细小番茄块与葱
油酥|sauce|flour|小碗中面粉、油和盐混成浅色糊状油酥
炸串酱料|sauce|chili,sesame|辣椒面、香辛料和芝麻混合成红棕酱料
简易版炒糖色|sauce|caramel|小碗中琥珀棕色炒糖色，非奶油焦糖
糖醋汁|sauce|brown|浅棕色糖醋汁，不额外画原文没有的番茄
葱油|sauce|scallion|金黄油中有炸香的大葱段和洋葱
蒜香酱油|sauce|garlic,sesame|深棕酱油中可见蒜末与白芝麻
红柚蛋糕|cake|grapefruit|淡金色小蛋糕切块，顶部红柚果肉点缀
魔芋蛋糕|cake|cocoa|可可色魔芋粉蛋糕，切块显示蓬松内部
冬瓜茶|drink|tea|清透琥珀色冬瓜冰糖饮，旁边冬瓜块提示原料
牛油果拉西|drink|avocado|淡绿色牛油果酸奶饮，旁边半颗牛油果
酸梅汤（半成品加工）|drink|plum|玻璃杯中红棕酸梅饮，提示固体饮料冲调版本
乡村啤酒鸭|stew|duck,pepper|切块鸭肉与青红椒在棕色酱汁中炖制
冬瓜桑拿鸡|soup|chicken,wintermelon|冬瓜块与鸡肉共蒸炖，点缀虫草花
冷吃兔|stirfry|rabbit,chili|红棕兔肉丁与干辣椒，非整兔形态
商芝肉|slabs|pork,fern|肥瘦相间扣肉片铺在商芝干菜上
姜葱捞鸡|chicken|scallion|切块熟鸡腿肉拌姜葱，不画成红烧鸡
小米辣炒肉|stirfry|pork,pepper|猪肉薄片与鲜红小米椒同炒
小酥肉|fried|pork|细长金黄色裹粉猪肉条，不画成炸鸡
尖椒炒牛肉|stirfry|beef,pepper|牛肉条与青椒丝快炒
山西过油肉|stirfry|pork,garlicstem|里脊肉片与蒜薹短段同炒
带把肘子|hock|pork|大块带骨肘子挂酱汁，末端保留骨柄
意式烤鸡|chicken|roast,lemon|烤制金褐鸡腿肉，配柠檬和欧芹提示香料
杀猪菜|stew|pork,bloodsausage,cabbage|酸菜、排骨及深色血肠切片共炖
椒盐排条|fried|pork|金黄脆皮排条撒椒盐，非糖醋挂汁
洋葱炒猪肉|stirfry|pork,onion|猪肉片与弧形洋葱片同炒
猪肉烩酸菜|stew|pork,cabbage|酸菜丝、五花肉片和排骨共炖
甜辣烤全翅|wing|chili|整只鸡全翅表面挂甜辣酱，包含翅尖
番茄红酱|sauce|tomato,mince|番茄牛肉肉酱含细碎肉末，不是纯番茄酱
空气炸锅脆皮现腌炸鸡|wing|fried|金黄裹粉鸡翅中，非整鸡腿
腐乳肉|slabs|pork|熟五花肉块挂红腐乳酱，肥瘦层次可辨
萝卜炖羊排|soup|lamb,radish|带骨羊排与白萝卜块浸在浅汤中
青椒土豆炒肉|stirfry|pork,potato,pepper|猪肉、土豆条和青椒同炒
牛油火锅底料|sauce|chili|红色牛油底料中有辣椒和香辛料，非整桌火锅
速冻馄饨|soup|wonton|熟制馄饨折叠面皮在清汤中，非水饺
山药南瓜炖鸡汤|soup|chicken,yam,pumpkin|鸡肉、浅色山药和橙色南瓜共炖
番茄牛肉蛋花汤|soup|beef,tomato,egg|汤中有番茄块、牛肉片和浅黄色蛋花
中式馅饼|pancake|mince|金黄圆形肉馅饼，切面露出肉末
利提巧卡|litti|eggplant|烤制圆形面团球配茄子土豆番茄泥，非炸制版本
可乐炒饭|rice|egg,brown|可乐调味的棕色米粒与鸡蛋碎同炒
扬州炒饭|rice|egg,shrimp,carrot,pea|米粒、鸡蛋、虾仁、青豆和胡萝卜丁
滕州菜煎饼|pancake|cabbage,tofu|折叠薄煎饼，切边可见白菜、豆腐和粉条馅
炒馍|fried|bread|馒头切丁炒成金黄小块，非面包片
煮泡面加蛋|noodles|egg|弯曲泡面浸汤，配整颗熟鸡蛋
猪油拌饭|rice|scallion,crackling|酱油拌米饭搭配猪油渣和葱花
老干妈拌面|noodles|chili|细长面条裹红棕辣椒酱，非清汤面
肉蛋盖饭|rice|egg,mince|米饭上盖熟肉末和煎鸡蛋
醪糟小汤圆|soup|tangyuan,goji|乳白小汤圆与醪糟米粒在清甜汤中，配枸杞
麻辣减脂荞麦面|noodles|chili,cabbage|棕色荞麦面裹麻辣酱，配娃娃菜
凉拌油麦菜|greens|sesame|长条油麦菜叶淋芝麻酱，非煮汤
水油焖蔬菜|greens|leaf|熟绿色叶菜保留菜梗，表面薄油光
油醋爆蛋|egg|fried,pepper|煎蛋挂酸甜酱汁，配红小米椒
炒土豆和胡萝卜蒸菜|stirfry|potatoshred,carrotshred|裹薄粉蒸熟再炒的土豆胡萝卜细丝
炒茄子|stirfry|eggplant|软嫩长条茄子挂酱汁，不画成整条烤茄子
蒲烧茄子|slabs|eggplant|展开压平的茄子挂蒲烧汁，表面有横向纹理
金钱蛋|egg|fried,pepper|熟鸡蛋切圆片煎金黄，与线椒段同炒
陕北熬豆角|stew|bean,potato,tomato|长豆角与土豆番茄共炖，非干炒豆角
雷椒皮蛋|egg|century,pepper|焦香青椒与深色皮蛋块捣拌，非鸡蛋
鸡蛋火腿炒黄瓜|stirfry|egg,ham,cucumber|炒鸡蛋、粉色火腿片与绿黄瓜薄片
鸡蛋花|soup|egg|清水冲成细黄色蛋花，不额外画原文没有的肉或菜'''.splitlines()}


def shape(kind,x,y,rng):
    angle=rng.randrange(-45,46)
    if kind in ('pork','duck','rabbit','chicken','lamb','beef','mince','crackling'):
        color={'beef':'#704633','rabbit':'#994b2d','duck':'#aa623b','mince':'#7d5338','chicken':'#dfbd86','lamb':'#ad8860','crackling':'#ba8644'}.get(kind,'#bf946d')
        size=7 if kind=='mince' else 12 if kind=='crackling' else 27
        return f'<rect x="{x-size:.1f}" y="{y-size/2:.1f}" width="{size*2}" height="{size}" rx="{size/4}" fill="{color}" stroke="#77533b" transform="rotate({angle} {x:.1f} {y:.1f})"/>'
    if kind=='cucumber':return a.cucumber(x,y,angle)
    if kind=='century':return a.century_egg(x,y,angle)
    if kind=='cabbage':return a.cabbage(x,y,angle)
    if kind in ('pepper','chili','scallion','garlicstem','bean','carrotshred','potatoshred'):
        color={'pepper':rng.choice(['#c94d31','#4f9453']),'chili':'#a53126','scallion':'#4b9050','garlicstem':'#549649','bean':'#438544','carrotshred':'#e79243','potatoshred':'#e4cc8d'}[kind]
        return a.line(f'M{x-22:.1f} {y-7:.1f}Q{x:.1f} {y+8:.1f} {x+25:.1f} {y-5:.1f}',color,4 if 'shred' in kind else 9)
    if kind=='fern':return a.line(f'M{x-24:.1f} {y-15:.1f}Q{x+12:.1f} {y-8:.1f} {x+24:.1f} {y+15:.1f}','#71604a',7)+a.line(f'M{x-12:.1f} {y-10:.1f}L{x-22:.1f} {y+8:.1f}M{x+5:.1f} {y:.1f}L{x+15:.1f} {y-15:.1f}','#a58c5c',5)
    if kind=='onion':return a.line(f'M{x-30:.1f} {y:.1f}Q{x:.1f} {y-35:.1f} {x+30:.1f} {y:.1f}','#e4d9ce',7)
    if kind=='eggplant':return a.ell(x,y,48,15,'#7a5545','#594033',2,angle=angle)+a.ell(x,y,36,8,'#c8ae77',angle=angle)
    if kind=='wonton':return f'<path d="M{x-32:.1f} {y-18:.1f}Q{x:.1f} {y-36:.1f} {x+34:.1f} {y-8:.1f}L{x+15:.1f} {y+26:.1f}Q{x-4:.1f} {y+8:.1f} {x-32:.1f} {y-18:.1f}Z" fill="#f2e3b6" stroke="#c4ad79" stroke-width="2"/>'
    if kind=='shrimp':return a.line(f'M{x+14:.1f} {y-14:.1f}C{x-25:.1f} {y-35:.1f} {x-39:.1f} {y+25:.1f} {x+12:.1f} {y+14:.1f}','#edaa80',16)+a.line(f'M{x-11:.1f} {y-10:.1f}L{x-7:.1f} {y+6:.1f}','#b96e50',2)
    if kind in ('tangyuan','pea','goji','sesame','garlic','bloodsausage'):
        return a.ell(x,y,{'tangyuan':20,'pea':7,'goji':9,'sesame':3,'garlic':5,'bloodsausage':27}[kind],{'tangyuan':15,'pea':6,'goji':4,'sesame':1.5,'garlic':4,'bloodsausage':19}[kind],{'tangyuan':'#fcf8e8','pea':'#64a158','goji':'#c34d2b','sesame':'#efddae','garlic':'#ece1bc','bloodsausage':'#663f34'}[kind],angle=angle)
    if kind=='egg':return a.line(f'M{x-16:.1f} {y:.1f}Q{x:.1f} {y-14:.1f} {x+18:.1f} {y+5:.1f}','#f5d770',9)
    if kind in ('potato','radish','yam','pumpkin','carrot','ham','wintermelon','ricecake','bread','tofu','tomato'):
        color={'potato':'#dbbd73','radish':'#f1e9d0','yam':'#efe5ca','pumpkin':'#da843d','carrot':'#e3903e','ham':'#c58c80','wintermelon':'#d5dfb7','ricecake':'#e6bf73','bread':'#d6a55e','tofu':'#dfd1a1','tomato':'#cc5f3f'}[kind]
        return f'<rect x="{x-21:.1f}" y="{y-13:.1f}" width="42" height="26" rx="5" fill="{color}" stroke="#ac8e62" transform="rotate({angle} {x:.1f} {y:.1f})"/>'
    raise ValueError('未实现形态：'+kind)


def draw(record):
    name=record['name'];mode,features,description=PLANS[name];features=features.split(',')
    rng=random.Random(int(hashlib.sha256(name.encode()).hexdigest()[:12],16))
    if mode=='drink':
        color={'tea':'#b47f35','plum':'#7e4235','avocado':'#b6cc88'}[features[0]]
        parts=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="640" viewBox="0 0 960 640" role="img">',f'<title>{escape(name)} · 原创成品插图，非实拍</title>',a.DEFS,'<rect width="960" height="640" fill="url(#paper)"/>','<g>',a.ell(480,534,157,20,'#b9cdc7'),'<path d="M365 175L387 507Q480 543 573 507L595 175Z" fill="#ebf5f3" stroke="#9ebbb5" stroke-width="4"/>',f'<path d="M382 235L401 497Q480 525 559 497L578 235Z" fill="{color}" opacity=".88"/>',a.ell(480,235,97,25,color),'<path d="M408 260L420 485" stroke="#fff" stroke-width="9" opacity=".4"/>']
        if features[0]=='avocado':parts.extend([a.ell(714,434,63,94,'#487a47',angle=22),a.ell(714,434,53,81,'#ceda9b',angle=22),a.ell(711,451,29,34,'#946340')])
        elif features[0]=='tea':parts.extend([a.ell(735,431,74,40,'#90aa6c'),a.ell(735,426,65,32,'#e3e6ba')])
        else:parts.extend(a.ell(725+i*23,460+i%2*15,17,22,'#6a473f') for i in range(4))
    else:
        color='#ede1be' if mode in ('rice','soup','noodles') else '#d5a96a' if mode=='sauce' else '#eddfbd'
        if mode=='sauce':color={'tomato':'#b95336','chili':'#ac412b','caramel':'#ad642d','brown':'#965c36','flour':'#e1cf9f','scallion':'#c5a059','garlic':'#71513a'}.get(features[0],color)
        parts=a.base(name,color,mode in ('stew','crab'))
        if mode in ('rice','noodles'):
            for i in range(160 if mode=='rice' else 48):
                x,y=a.pos(rng)
                if mode=='rice':parts.append(a.ell(x,y,7,2.5,'#bb8c54' if 'brown' in features else '#ede0bc',angle=rng.randrange(180)))
                else:parts.append(a.line(f'M{x-55:.1f} {y:.1f}C{x-15:.1f} {y-25:.1f} {x+22:.1f} {y+23:.1f} {x+62:.1f} {y-6:.1f}','#bd905b' if 'chili' in features else '#e6c981',4))
        if mode=='fish':
            parts.extend([a.ell(480,326,188,82,'#ad956e','#735d45',3),'<path d="M300 326L220 262L237 326L220 390Z" fill="#947750" stroke="#735d45" stroke-width="3"/>',a.ell(640,310,8,8,'#3e352c')])
            for i in range(7):parts.append(a.line(f'M{365+i*36} 272Q{347+i*36} 327 {365+i*36} 380','#806647',3))
        elif mode=='crab':
            for x,y in [(350,283),(560,330),(416,409)]:
                parts.append(a.ell(x,y,63,43,'#b86036','#87412c',3))
                for side in (-1,1):
                    for j in range(3):parts.append(a.line(f'M{x+side*48} {y-20+j*18}L{x+side*80} {y-40+j*34}L{x+side*101} {y-20+j*26}','#ba673c',8))
                    parts.append(a.ell(x+side*92,y-55,23,12,'#c77a42',angle=side*40))
        if mode=='rice' and name=='肉蛋盖饭':
            parts.extend([a.ell(552,312,89,58,'#fff3cc','#dbbd78',2),a.ell(551,309,34,24,'#edb343')])
        elif mode in ('pancake','litti','cake','hock','slabs','wing','egg','chicken'):
            if mode=='hock':parts.extend([a.ell(480,330,128,88,'#a0663d','#77492c',3),'<path d="M575 325L672 291" stroke="#d7c69d" stroke-width="23"/>',a.ell(675,288,17,15,'#ede0bb')])
            elif mode=='slabs':
                for i in range(5):
                    x=333+i*65;parts.append(f'<rect x="{x}" y="243" width="60" height="173" rx="18" fill="{"#7c563f" if "eggplant" in features else "#ad704c"}" stroke="#684530" stroke-width="2"/>')
                    for j in range(4):parts.append(a.line(f'M{x+6} {273+j*35}H{x+52}','#c7ab7e' if 'eggplant' in features else '#e8caa1',7))
            elif mode=='wing':
                for x,y in [(350,275),(540,325),(445,417)]:
                    parts.append(a.ell(x,y,71,32,'#be7c3d','#90552e',2,angle=20))
                    if 'chili' in features:
                        parts.extend([a.ell(x+75,y+32,53,21,'#d19a54',angle=35),a.line(f'M{x+115} {y+48}L{x+149} {y+28}','#96542c',12)])
                    else:
                        for i in range(40):parts.append(a.ell(x+rng.randrange(-50,51),y+rng.randrange(-18,19),2,2,'#e5b365'))
            elif mode=='chicken':
                for i in range(15):x,y=a.pos(rng,222,120);parts.append(shape('chicken',x,y,rng))
            elif mode=='egg' and name=='油醋爆蛋':
                for x,y in [(350,277),(550,323),(419,410)]:
                    parts.extend([a.ell(x,y,82,54,'#f1d49c','#b9894a',3,angle=15),a.ell(x+4,y-4,32,24,'#efbb52'),a.line(f'M{x-46} {y+28}Q{x} {y+40} {x+55} {y+20}','#a96635',5)])
            elif mode=='egg':
                for i in range(8):
                    x,y=a.pos(rng,235,126)
                    if 'century' in features:parts.append(a.century_egg(x,y,rng.randrange(180)))
                    else:parts.extend([a.ell(x,y,42,30,'#eed7a7' if 'fried' in features else '#f6edd4','#c4a779',2,angle=12),a.ell(x,y,22,16,'#e9b23d')])
            elif mode=='litti':
                for x,y in [(320,300),(426,260),(394,369),(516,337)]:parts.extend([a.ell(x,y,54,43,'#cda15b','#9c733d',2),a.line(f'M{x-15} {y-28}L{x+4} {y+24}','#ad8249',3)])
                parts.append(a.ell(655,362,65,46,'#ae8f58'))
            elif mode=='pancake':
                for x,y in [(370,282),(536,323),(403,411)]:parts.extend([a.ell(x,y,83,53,'#d2aa63','#b78849',2),a.line(f'M{x-45} {y-15}L{x+47} {y+13}','#a4793f',3)])
            else:
                fill='#70523d' if 'cocoa' in features else '#d8b574'
                for i in range(4):x=330+i%2*150;y=259+i//2*105;parts.append(f'<rect x="{x}" y="{y}" width="132" height="90" rx="12" fill="{fill}" stroke="#a37d48" stroke-width="2"/>')
                if 'grapefruit' in features:
                    for i in range(18):x,y=a.pos(rng,170,75);parts.append(a.ell(x,y,12,5,'#d49587',angle=rng.randrange(180)))
        for feature in features:
            if feature in ('roast','lemon','fried','cocoa','grapefruit','brown','caramel','flour','tea','plum','avocado','leaf'):continue
            if feature=='egg' and (mode=='egg' or name=='肉蛋盖饭') or feature=='eggplant' and mode in ('slabs','litti'):continue
            if feature=='noodle':
                for i in range(12):x,y=a.pos(rng);parts.append(shape('ricecake',x,y,rng))
            elif feature=='sesame':
                for i in range(75):x,y=a.pos(rng);parts.append(shape(feature,x,y,rng))
            else:
                count=70 if feature=='mince' else 25 if feature in ('scallion','chili','pepper') else 18 if mode in ('soup','stirfry','stew','fried','greens') else 8
                for i in range(count):x,y=a.pos(rng,245,135);parts.append(shape(feature,x,y,rng))
        if mode=='greens':
            for i in range(18):
                x,y=a.pos(rng,200,105);angle=rng.randrange(-45,46)
                parts.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle})"><path d="M-72 1Q-38-34 15-24Q77-23 85 0Q55 28 5 22Q-42 26-72 1Z" fill="url(#leaf)" stroke="#5a8743" stroke-width="2"/><path d="M-65 1Q8-4 77 0" stroke="#dbe9b4" stroke-width="5" fill="none"/></g>')
            if 'sesame' in features:parts.append(a.line('M300 260Q430 345 643 345','#c2a97c',7))
        if 'lemon' in features:parts.extend([a.ell(665,400,40,28,'#e9d167'),a.ell(665,400,32,21,'#f8e7a5')])
    svg=a.finish(parts,name,description)
    svg=svg.replace('</svg>',f'<text x="480" y="597" text-anchor="middle" font-size="20" fill="#526578" font-family="sans-serif">{escape(description[:30])}</text></svg>')
    ET.fromstring(svg)
    assert all(token not in svg for token in ('<script','<image','<foreignObject','href='))
    return svg,description


if __name__=='__main__':
    path=ROOT/'docs/recipes.json';records=json.loads(path.read_text());before=json.loads(path.read_text());missing=[r for r in records if not r['image']]
    assert {r['name'] for r in missing}<=PLANS.keys(),'未定义菜品形态'
    candidates=json.loads((ROOT/'docs/howtocook-photo-candidates.json').read_text())
    known={r['id']:r for r in candidates};generated=[]
    for record in missing:
        svg,description=draw(record);dest=ROOT/'docs/images/generated'/(record['anchor']+'.svg')
        assert not dest.exists() or dest.read_text()==svg,'不得覆盖旧插图'
        dest.write_text(svg,encoding='utf8');record['image']='images/generated/'+dest.name
        credit={'kind':'illustration','author':'本站原创制图','title':record['name']+'成品示意图','license':'原创成品插图 · 非实拍','licenseUrl':'./generated-images.md','url':'./'+record['image'],'description':description+'；根据本站原文程序绘制，非实拍照片。','changes':'原创 SVG 矢量绘制，不使用或描摹第三方照片；示意，不用于判断份量、营养或熟透程度','searchNote':'已检索公开图源和许可缓存，未取得经画面与许可核验的可用图片；不代表全网不存在授权照片。'}
        if record['id'] in known:credit['searchNote']=known[record['id']]['reason']+'；采用原创插图，非实拍。'
        record['imageCredit']=credit;generated.append(record['name'])
    for old,new in zip(before,records):
        assert {k:v for k,v in old.items() if k not in ('image','imageCredit')}=={k:v for k,v in new.items() if k not in ('image','imageCredit')}
        if old['image']:assert (old['image'],old['imageCredit'])==(new['image'],new['imageCredit'])
    assert all(r['image'] and r['imageCredit'] for r in records)
    path.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    drawn=[r for r in records if r['imageCredit'].get('kind')=='illustration']
    photos=12+sum(r['imageCredit'].get('kind')!='illustration' for r in records)
    lines=['# 原创成品插图说明','',f'当前目录 374 道：{photos} 道摄影图片、{len(drawn)} 道原创 SVG 插图，全部有本地配图。**插图非实拍，也不是写实图像生成模型输出。** 原有摄影文件、许可和七张旧插图保持不变。','',
           '配图优先检索 HowToCook、Wikimedia Commons、Flickr 及网页搜索中可核验的公开授权照片。未取得合格照片时，按用户授权根据菜谱文字制作原创矢量图，不复制、描摹第三方照片；不能把有限检索说成全网不存在图片。','',
           '每张插图明确画出主要食材和料理形态（炒、炖、汤、面、米饭、点心、饮品或酱料），并在图片、卡片、搜索和推荐中标注“原创插图，非实拍”。不同调味、份量及成熟度以文字为准，不能从插图推断食疗效果、营养或是否熟透。','',
           '## 逐菜配图与原文','', '| 菜名 | 原创插图 | 绘制依据 | 原文 |', '| --- | --- | --- | --- |']
    for r in drawn:
        note=r['imageCredit'].get('description','按菜谱主要食材绘制').replace('|','／')
        lines.append(f"| {r['name']} | [查看插图]({r['image']}) | {note} | [HowToCook]({r['source']}) |")
    lines+=['','## 使用边界','',
            '本说明不替图片或源代码设定新的公开许可证，也不改变既有第三方照片的许可条件。摄影图片仍分别遵循原作者的署名、非商业、相同方式共享或禁止改作等条款；照片许可不等于代码或原文许可。','',
            '曾经未下载的四个照片候选已经重新核验：利提巧卡和鸡蛋花采用官方缩略图，并标注做法差异；酸梅汤包装照及糖醋汁混合配菜照未采用。记录见 [照片候选核验](howtocook-photo-candidates.json)。','',
            '旧蒜苔炒肉末的“切丝”笔误已按原有站内纠错处理，正文及步骤顺序保持，本轮只补图。']
    (ROOT/'docs/generated-images.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'generated':len(generated),'names':generated,'photos':photos,'illustrations':len(drawn),'missing':sum(not r['image'] for r in records)},ensure_ascii=False))
