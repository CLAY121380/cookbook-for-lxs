"""第二轮：每道缺图菜最多两个定向关键词，复用公共许可模型与旧缓存。"""
import concurrent.futures
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('flickr',Path(__file__).with_name('search-all-flickr.py'))
flickr=importlib.util.module_from_spec(spec);spec.loader.exec_module(flickr)
QUERIES=dict((line.split('|')[0],line.split('|')[1:]) for line in '''微波葱姜黑鳕鱼|蒸鳕鱼|black cod ginger
肉蟹煲|肉蟹煲|crab casserole
葱油桂鱼|葱油鳜鱼|steamed mandarin fish
酱炖蟹|紅燒蟹|braised crabs
微波炉荷包蛋|"poached egg"|microwave poached eggs
燕麦鸡蛋饼|oatmeal pancakes|oat pancakes
牛奶燕麦|milk oatmeal|oatmeal porridge
空气炸锅面包片|"toast bread"|plain toast
蛋煎糍粑|煎糍粑|fried rice cakes egg
韩国麻药鸡蛋|mayak gyeran|soy marinated eggs
山西炒西红柿酱|西紅柿醬|homemade tomato sauce
油酥|油酥|Chinese pastry oil flour
炸串酱料|炸串酱|Chinese barbecue sauce
简易版炒糖色|caramelized sugar|sugar caramel sauce
糖醋汁|"sweet and sour sauce"|糖醋醬
葱油|"scallion oil"|蔥油
蒜香酱油|garlic soy sauce|蒜蓉醬油
红柚蛋糕|grapefruit cake|pomelo cake
胡萝卜甜糕|gajar halwa|carrot halwa
魔芋蛋糕|konjac chocolate cake|魔芋蛋糕
冬瓜茶|"winter melon drink"|冬瓜茶
奶茶|"Hong Kong milk tea"|奶茶
泰国手标红茶|Thai iced tea|cha yen
牛油果拉西|avocado yogurt drink|avocado lassi drink
酸梅汤（半成品加工）|酸梅湯|sour plum drink
乡村啤酒鸭|啤酒鴨|beer braised duck
冬瓜桑拿鸡|冬瓜桑拿雞|steamed chicken winter melon
冷吃兔|冷吃兔|rabbit Sichuan pepper
商芝肉|商芝肉|商芝扣肉
奥尔良风味烤鸡腿|奥尔良烤鸡腿|New Orleans roast chicken
姜葱捞鸡|薑蔥撈雞|ginger scallion chicken
小炒肉|農家小炒肉|Hunan stir fried pork
小米辣炒肉|小米辣炒肉|pork chili stir fry
小酥肉|小酥肉|Sichuan crispy pork
尖椒炒牛肉|青椒牛肉|beef pepper stir fry
山西过油肉|過油肉|guo you rou
带把肘子|帶把肘子|braised pork elbow
意式烤鸡|Italian roasted chicken|roast chicken herbs
杀猪菜|殺豬菜|northeastern pork cabbage stew
枝竹羊腩煲|枝竹羊腩煲|羊腩煲
椒盐排条|椒鹽排條|salt pepper pork strips
洋葱炒猪肉|洋蔥炒豬肉|pork onion stir fry
猪肉烩酸菜|酸菜白肉|酸菜燉肉
甜辣烤全翅|sweet chili roasted wings|烤全翅
番茄红酱|homemade tomato sauce|marinara sauce
空气炸锅脆皮现腌炸鸡|air fryer fried chicken|crispy fried chicken
腐乳肉|腐乳肉|red fermented bean curd pork
萝卜炖羊排|蘿蔔羊肉|lamb radish stew
虎皮肘子|虎皮肘子|braised pork hock
青椒土豆炒肉|青椒土豆肉絲|pork potatoes peppers
麻辣香锅|麻辣香鍋|mala dry pot
牛油火锅底料|牛油火锅底料|Sichuan hot pot broth
速冻馄饨|wonton soup|餛飩湯
山药南瓜炖鸡汤|山藥南瓜雞湯|chicken pumpkin yam soup
番茄牛肉蛋花汤|tomato beef egg soup|番茄牛肉蛋湯
米粥|plain congee|白粥
中式馅饼|餡餅|Chinese stuffed pancake
利提巧卡|litti|Bihari litti chokha
可乐炒饭|可乐炒饭|cola fried rice
扬州炒饭|Yangzhou fried rice|揚州炒飯
汤面|clear noodle soup|陽春麵
滕州菜煎饼|滕州菜煎饼|Shandong vegetable pancake
炒馍|炒馍|fried bread cubes Chinese
热干面|Wuhan hot dry noodles|熱乾麵
煮泡面加蛋|instant noodles egg|泡麵蛋
猪油拌饭|豬油拌飯|lard mixed rice
红芸豆拌饭|rajma chawal|rajma rice
老干妈拌面|老干妈拌面|chili oil noodles
肉蛋盖饭|pork egg rice bowl|肉蛋蓋飯
蒸卤面|河南蒸面條|steamed noodles pork beans
醪糟小汤圆|湯圓酒釀|jiuniang tangyuan
麻辣减脂荞麦面|麻辣蕎麥麵|spicy buckwheat noodles
凉拌油麦菜|涼拌油麥菜|Chinese lettuce salad
水油焖蔬菜|水油燜菜|boiled leafy greens
油醋爆蛋|油醋荷包蛋|醋煎蛋
炒土豆和胡萝卜蒸菜|粉蒸土豆胡萝卜|steamed shredded potatoes carrots
炒茄子|炒茄子|aubergine stir fry Chinese
蒲烧茄子|蒲燒茄子|eggplant unagi style
金钱蛋|金錢蛋|Hunan golden coin eggs
陕北熬豆角|土豆燉豆角|green beans potato stew
雷椒皮蛋|擂椒皮蛋|century eggs peppers
鸡蛋火腿炒黄瓜|黄瓜鸡蛋火腿|cucumber egg ham stir fry
鸡蛋花|清水蛋花湯|egg flower soup'''.splitlines())

if __name__=='__main__':
    missing={r['name'] for r in json.loads((ROOT/'docs/recipes.json').read_text()) if not r['image']}
    assert missing<=QUERIES.keys(),missing-QUERIES.keys()
    path=ROOT/'.claude/research/photo-round2-candidates.json'
    cached={(r['name'],r['query']):r for r in json.loads(path.read_text())} if path.exists() else {}
    old={(r['name'],r['query']):r for r in json.loads((ROOT/'.claude/research/all-flickr-candidates.json').read_text())}
    jobs=[(name,q) for name in sorted(missing) for q in dict.fromkeys(QUERIES[name]) if (name,q) not in cached and (name,q) not in old]
    results=list(cached.values());results += [old[(name,q)] for name in sorted(missing) for q in dict.fromkeys(QUERIES[name]) if (name,q) in old and (name,q) not in cached]
    count=0
    for i in range(0,len(jobs),2):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: batch=list(pool.map(lambda job:flickr.search(*job),jobs[i:i+2]))
        results+=batch;count+=len(batch)
        if any('429' in r.get('error','') or '403' in r.get('error','') for r in batch):break
    path.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'newQueries':count,'totalQueries':len(results),'dishesWithCandidates':len({r['name'] for r in results if r['photos']}),'errors':[(r['name'],r['query'],r['error']) for r in results if 'error' in r]},ensure_ascii=False))
