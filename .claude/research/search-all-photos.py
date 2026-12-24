"""只检索公开 Commons 图源及逐图许可，候选不等于可用照片；不自动安装。"""
import concurrent.futures
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
# 仅使用同一道菜的常见英文名；候选仍需检查成品内容与许可。
ENGLISH = dict(line.split('|', 1) for line in '''太阳蛋|sunny side up egg
完美水煮蛋|hard boiled egg
微波炉荷包蛋|poached egg
微波炉蒸蛋|Chinese steamed eggs
微波炉蛋糕|microwave mug cake
意式香肠北非蛋|shakshuka sausage
手抓饼|Taiwanese scallion pancake
水煮玉米|boiled corn
温泉蛋|onsen tamago
溏心蛋|soft boiled egg
牛奶燕麦|porridge milk oats
空气炸锅面包片|toasted bread
美式炒蛋|scrambled eggs
蒸水蛋|Chinese steamed eggs
蒸花卷|huajuan
蛋煎糍粑|fried ciba rice cake
金枪鱼酱三明治|tuna sandwich
韩国麻药鸡蛋|mayak eggs
鸡蛋三明治|egg sandwich
山西炒西红柿酱|Chinese tomato sauce
糖醋汁|sweet sour sauce
葱油|scallion oil
奥利奥冰淇淋|Oreo ice cream
胡萝卜甜糕|carrot cake
草莓冰淇淋|strawberry ice cream
B52轰炸机|B-52 cocktail
Mojito莫吉托|Mojito
冬瓜茶|winter melon tea
印度奶茶|masala chai
可乐桶|whisky cola
奶茶|milk tea
杨枝甘露|mango pomelo sago
牛油果拉西|avocado lassi
酸梅汤（半成品加工）|suanmeitang
长岛冰茶|Long Island Iced Tea
乡村啤酒鸭|beer duck
冷吃兔|Sichuan rabbit
奥尔良风味烤鸡腿|New Orleans chicken legs
姜葱捞鸡|chicken ginger scallions
小炒肉|Chinese chili pork
小米辣炒肉|Chinese chili pork
小酥肉|Chinese fried pork
尖椒炒牛肉|beef green peppers
山西过油肉|guoyourou
带把肘子|Chinese pork knuckle
意式烤鸡|Italian roast chicken
杀猪菜|shazhucai
枝竹羊腩煲|lamb stew bean curd
椒盐排条|salt pepper pork
洋葱炒猪肉|pork onions stir fry
烤鸡翅|roasted chicken wings
煎烤羊排|lamb chops
猪肉烩酸菜|pork sauerkraut
甜辣烤全翅|sweet chili chicken wings
番茄红酱|tomato sauce
南派红烧肉|hong shao rou
腐乳肉|fermented tofu pork
萝卜炖羊排|lamb daikon stew
虎皮肘子|braised pork knuckle
青椒土豆炒肉|pork potato green pepper
麻辣香锅|mala xiang guo
黄油鸡|butter chicken
凉皮|liangpi
半成品意面|pasta tomato sauce
牛油火锅底料|hot pot base
速冻水饺|jiaozi
速冻馄饨|wonton soup
奶油蘑菇汤|cream mushroom soup
米粥|congee
罗宋汤|Chinese borscht
中式馅饼|Chinese meat pie
利提巧卡|litti chokha
印度烤饼|naan
印度焖饭|biryani
汤面|noodle soup
滕州菜煎饼|Chinese vegetable pancake
炒馍|fried mantou
热干面|reganmian
照烧鸡腿饭|teriyaki chicken rice
煮泡面加蛋|instant noodles egg
猪油拌饭|lard rice
电饭煲蒸米饭|cooked white rice
红芸豆拌饭|red kidney beans rice
老干妈拌面|Lao Gan Ma noodles
蒸卤面|braised noodles
螺蛳粉|luosifen
酸辣蕨根粉|fern root noodles
醪糟小汤圆|tangyuan jiuniang
鹰嘴豆炸饼|falafel
麻油拌面|sesame oil noodles
印度土豆花菜|aloo gobi
印度葫芦丸子|lauki kofta
炒茄子|Chinese stir fried eggplant
炸洋葱花|blooming onion
蒲烧茄子|eggplant kabayaki
金钱蛋|Hunan fried eggs
雷椒皮蛋|century eggs chili
鸡蛋火腿炒黄瓜|cucumber eggs ham
蒸箱鸡蛋羹|Chinese steamed eggs
鸡蛋花|egg drop soup
咖喱炒蟹|Thai curry crab
响油鳝丝|eel shredded Chinese
微波葱姜黑鳕鱼|black cod ginger scallion
红烧鱼头|braised fish head
红烧鲤鱼|braised carp
肉蟹煲|crab pot
葱油桂鱼|mandarin fish scallions
酱炖蟹|braised crab
吐司果酱|toast jam'''.splitlines())


def search(name):
    out = {'name':name, 'queries':[], 'candidates':[], 'errors':[]}
    for query in dict.fromkeys([name, ENGLISH.get(name, name)]):
        out['queries'].append(query)
        params = {'action':'query','generator':'search','gsrsearch':query,'gsrnamespace':6,'gsrlimit':4,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':960,'format':'json'}
        request = urllib.request.Request('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(params), headers={'User-Agent':'RecipeSourceResearch/1.0'})
        try:
            with urllib.request.urlopen(request, timeout=25) as response: data = json.load(response)
            if 'error' in data: raise ValueError(data['error'])
            for page in data.get('query',{}).get('pages',{}).values():
                if not page.get('imageinfo'): continue
                info = page['imageinfo'][0]; meta = info.get('extmetadata',{})
                out['candidates'].append({'title':page['title'], 'page':info['descriptionurl'], 'url':info.get('thumburl') or info['url'], 'original':info['url'],
                    'author':meta.get('Artist',{}).get('value',''), 'license':meta.get('LicenseShortName',{}).get('value',''), 'licenseUrl':meta.get('LicenseUrl',{}).get('value',''),
                    'description':meta.get('ImageDescription',{}).get('value',''), 'restrictions':meta.get('Restrictions',{}).get('value',''), 'query':query})
        except Exception as error:
            out['errors'].append(str(error))
            if '429' in str(error) or 'too-busy' in str(error): break
    return out


if __name__ == '__main__':
    records = json.loads((ROOT/'docs/recipes.json').read_text())
    targets = [r['name'] for r in records if not r['image']]
    results = []
    for name in targets:
        result = search(name); results.append(result)
        if any('429' in error or 'too-busy' in error for error in result['errors']):
            break  # 尊重服务限流，未检索项不伪记为没有照片。
    (ROOT/'.claude/research/all-photo-candidates.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'searched':len(results),'withCandidates':sum(bool(r['candidates']) for r in results),'withoutCandidates':[r['name'] for r in results if not r['candidates']],'requestErrors':sum(len(r['errors']) for r in results)},ensure_ascii=False))
