"""只读 Commons 分类与 File 页的图片专属许可；不重试已限流的搜索 API。"""
import concurrent.futures
import html
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
BASE='https://commons.wikimedia.org'
PAGES={
 '胡萝卜甜糕':'File:Gajar_ka_halwa_topped_with_cashew_nuts.jpg',
 '微波炉荷包蛋':'File:Ovo-poche.jpg',
 '热干面':'File:Hot_Dry_Noodles.jpg',
 '酸梅汤（半成品加工）':'File:Sour_plum_drink.jpg',
 '利提巧卡':'File:Fried_Litti_with_Baigan_Bharta.jpg',
}
PAGES.update({'奶茶':'File:Hong_Kong-style_Milk_Tea.jpg','泰国手标红茶':'File:Cha_yen.JPG','红芸豆拌饭':'File:Rajma_Chawal_Thali.jpg','牛奶燕麦':'File:Oatmeal.jpg','米粥':'File:Chinese_rice_congee.jpg','番茄红酱':'File:Flickr_-_cyclonebill_-_Tomatsauce.jpg','糖醋汁':'File:Chinese_Sweet_and_Sour_Sauce.JPG','鸡蛋花':'File:Egg_drop_soup_(cropped).jpg'})
CATEGORIES={
 '热干面':'Re_gan_mian','奶茶':'Hong_Kong-style_milk_tea','泰国手标红茶':'Thai_tea',
 '冬瓜茶':'Winter_melon_tea','红芸豆拌饭':'Rajma','牛奶燕麦':'Oatmeal',
 '米粥':'Congee','番茄红酱':'Tomato_sauce','糖醋汁':'Sweet_and_sour_sauce',
 '韩国麻药鸡蛋':'Mayak_gyeran','空气炸锅脆皮现腌炸鸡':'Fried_chicken',
 '速冻馄饨':'Wonton_soup','鸡蛋花':'Egg_drop_soup',
}


def fetch(url):
    request=urllib.request.Request(url,headers={'User-Agent':'RecipeSourceResearch/1.0'})
    with urllib.request.urlopen(request,timeout=30) as response:
        chunks=[]
        while True:
            chunk=response.read(65536)
            if not chunk:break
            chunks.append(chunk)
    return html.unescape(b''.join(chunks).decode('utf8'))


def plain(s):return ' '.join(re.sub('<[^>]*>',' ',s).split())


def field(text,key):
    match=re.search(r'id="fileinfotpl_'+key+r'"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>',text,re.S)
    return plain(match.group(1)) if match else ''


def choose_license(text):
    fields=lambda key:[plain(s) for s in re.findall(r'class="[^"]*\blicensetpl_'+key+r'\b[^"]*"[^>]*>(.*?)</span>',text,re.S)]
    names,links=fields('short'),fields('link')
    assert len(names)==len(links),'图片许可字段不成对'
    for name,link in zip(names,links):
        parsed=urllib.parse.urlsplit(link)
        if parsed.hostname=='creativecommons.org' and parsed.path.startswith(('/licenses/by/','/licenses/by-sa/','/publicdomain/zero/')):
            return name,link.replace('http:','https:')
    raise ValueError('未提供可核验的 CC BY/BY-SA/CC0 图片许可')


def photo(name,page):
    url=BASE+'/wiki/'+urllib.parse.quote(page,safe=':_()');result={'name':name,'page':url}
    try:
        text=fetch(url)
        images=re.findall(r'(?:href|src)="((?:https?:)?//upload\.wikimedia\.org/[^"?]+\.(?:jpg|jpeg|png|webp))(?:\?[^"]*)?"',text,re.I)
        images=[u if u.startswith('https:') else 'https:'+u if u.startswith('//') else u.replace('http:','https:') for u in images]
        original=next((u for u in images if '/thumb/' not in u),None)
        short,link=choose_license(text)
        author=field(text,'aut');description=field(text,'desc')
        assert original and author, '缺少可核验的原图或作者'
        thumbnail=next((u for u in images if '/thumb/' in u and urllib.parse.unquote(original.rsplit('/',1)[-1]) in urllib.parse.unquote(u)),None)
        result.update({'title':page.removeprefix('File:').replace('_',' '),'url':url,'download':thumbnail or original,'original':original,'author':author,'license':short,'licenseUrl':link,'description':description})
    except Exception as e:result['error']=str(e)
    return result


def category(job):
    name,title=job;url=BASE+'/wiki/Category:'+urllib.parse.quote(title,safe='_()');out={'name':name,'url':url,'files':[]}
    try:
        text=fetch(url);files=list(dict.fromkeys(re.findall(r'href="(/wiki/File:[^"]+\.(?:jpg|jpeg|png|webp))"',text,re.I)))
        out['files']=[BASE+p for p in files]
    except Exception as e:out['error']=str(e)
    return out


if __name__=='__main__':
    path=ROOT/'.claude/research/commons-round2-candidates.json';cached=json.loads(path.read_text()) if path.exists() else {'photos':[],'categories':[]}
    old={r['name']:r for r in cached['photos']};photos=[old[n] if n in old and not old[n].get('error') else photo(n,p) for n,p in PAGES.items()]
    old={r['name']:r for r in cached['categories']}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:categories=list(pool.map(lambda j:old.get(j[0]) or category(j),CATEGORIES.items()))
    path.write_text(json.dumps({'photos':photos,'categories':categories},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'photos':[(p['name'],p.get('license'),p.get('author'),p.get('error')) for p in photos],'categories':[(r['name'],len(r['files']),r.get('error')) for r in categories]},ensure_ascii=False))
