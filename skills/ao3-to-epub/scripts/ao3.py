"""Offline AO3 export converter, Python 3.10+."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from collections import Counter
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import argparse,datetime,html,json,re,sys,uuid
import xml.etree.ElementTree as XML
from bs4 import BeautifulSoup as Soup,Comment
from skins import ASSETS,CATALOG,WOVEN,UPSTREAM,read_skin,choose,classes,clean_css,bundled
esc=html.escape
def norm(s):return re.sub(r'\s+','',s)
def get(path):return Soup(Path(path).read_text(encoding='utf-8-sig'),'html5lib')
def workid(doc):
    for link in doc.select('link[rel=canonical],#preface .message a[href],#main .work.navigation a[href],#main .work a[href],a[href]'):
        m=re.search(r'/works/(\d+)\b',link.get('href',''))
        if m:return m[1]
    return None

def content(src):
    root=src.select_one('#chapters')
    if not root:raise ValueError('请提供 AO3 下载的完整 HTML。浏览器章节源码用 --page 另传。')
    parts=root.select(':scope > .userstuff')
    if not parts:raise ValueError('未识别到下载版正文，检查是否为单页网页或不同版本的导出文件。')
    return parts

def safe_image(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):return 'png','image/png'
    if data.startswith(b'\xff\xd8\xff'):return 'jpg','image/jpeg'
    if data.startswith((b'GIF87a',b'GIF89a')):return 'gif','image/gif'
    if b'<svg' in data[:1024] and b'<!' not in re.sub(b'<!--.*?-->',b'',data,flags=re.S):
        try:
            root=XML.fromstring(data)
            if root.tag!='{http://www.w3.org/2000/svg}svg':return None
            for el in root.iter():
                if el.tag.split('}')[-1] not in ('svg','path','circle','ellipse','rect','polygon','line','polyline','g','title','desc'):return None
                if any(k.lower().split('}')[-1].startswith('on') or k.lower().endswith('href') or k=='style' or 'url' in v.lower() or '\\' in v for k,v in el.attrib.items()):return None
            if b'<?xml-stylesheet' not in data:return 'svg','image/svg+xml'
        except XML.ParseError:pass
    return None

class Media:
    def __init__(self,folder,src):
        self.dir=Path(folder).resolve() if folder else None
        self.urls=list(dict.fromkeys(t.get('src','') for t in src.select('img')))
        self.names=Counter(self.base(u) for u in self.urls)
        self.files={};self.links={};self.missing=[]
    def base(self,u):return Path(unquote(urlsplit(u).path)).name
    def lookup(self,u):
        if u in self.links:return self.links[u]
        self.links[u]=None
        if self.dir and u in self.urls:
            basename=self.base(u)
            index=f'img{self.urls.index(u)+1:04d}'
            for name in [index]+([basename] if basename and self.names[basename]==1 else []):
                f=self.dir/name
                if f.is_symlink() or not f.is_file() or f.resolve().parent!=self.dir:continue
                data=f.read_bytes()
                fmt=safe_image(data)
                if fmt:
                    ext,med=fmt
                    dst=f'images/{index}.{ext}'
                    self.files[dst]=(med,data)
                    self.links[u]=dst
                    return dst
        self.missing.append(u)
    def clean(self,body,soup):
        for comment in body.find_all(string=lambda t:isinstance(t,Comment)):comment.extract()
        for el in body.select('script,style,iframe,object,embed,form,svg,link,meta,base,video,audio,canvas'):
            el.decompose()
        allowed='a abbr address b bdi bdo blockquote br caption center cite code col colgroup dd del details dfn div dl dt em figcaption figure h1 h2 h3 h4 h5 h6 hr i img ins kbd li mark ol p pre q rp rt ruby s samp section small span strong sub summary sup table tbody td tfoot th thead tr u ul var wbr'.split()
        for t in list(body.find_all(True)):
            if t.name not in allowed:t.unwrap();continue
            attrs={k:v for k,v in t.attrs.items() if k in ('class','title','alt','lang','dir','colspan','rowspan','open','id')}
            if t.name=='center':
                t.name='div';attrs.setdefault('class',[]).append('centered')
            if t.get('align') in ('center','right','left','justify'):attrs.setdefault('class',[]).append('a-'+t['align'])
            if t.name=='a':
                href=t.get('href','').strip()
                if href.startswith(('https://','http://','mailto:','#')):attrs['href']=href
                elif href.startswith('/') and not href.startswith('//'):attrs['href']='https://archiveofourown.org'+href
                if not attrs.get('href'):t.name='span'
            if t.name=='img':
                dst=self.lookup(t.get('src',''))
                if not dst:
                    label=t.get('alt') or '图片未收录'
                    t.name='span';t.can_be_empty_element=False;t.attrs={'class':['missing']};t.string='〔'+label+'〕'
                    continue
                attrs.update(src=dst,alt=t.get('alt',''))
            if t.name=='details' and t.has_attr('open'):attrs['open']='open'
            if t.name in ('p','div') and t.find_parent('summary'):t.name='span'
            t.attrs=attrs
        return body.decode_contents(formatter='minimal')

def doc(label,kind,body,sheet='',zh=True):
    lang='zh-Hans' if zh else 'en'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}"><head><title>{esc(label)}</title><link rel="stylesheet" type="text/css" href="book.css"/>{sheet}</head><body class="{kind} {'zh' if zh else 'other'}">{body}</body></html>'''

def package(output,files,spine,labels,title,author,lang,source):
    uid='urn:uuid:'+str(uuid.uuid4())
    items=[];order=[];points=[]
    for i,(fn,(med,data)) in enumerate(files.items()):
        flag=' properties="nav"' if fn=='nav.xhtml' else ''
        items.append(f'<item id="f{i}" href="{fn}" media-type="{med}"{flag}/>')
    for fn in spine:order.append(f'<itemref idref="f{list(files).index(fn)}"/>')
    for n,(fn,label) in enumerate(labels,1):
        points.append(f'<navPoint id="n{n}" playOrder="{n}"><navLabel><text>{esc(label)}</text></navLabel><content src="{fn}"/></navPoint>')
    ncx=f'<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{uid}"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>{esc(title)}</text></docTitle><navMap>{"".join(points)}</navMap></ncx>'
    ts=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    opf=f'''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">{uid}</dc:identifier><dc:title>{esc(title)}</dc:title><dc:creator>{esc(author)}</dc:creator><dc:language>{lang}</dc:language><dc:source>{esc(source)}</dc:source><meta property="dcterms:modified">{ts}</meta></metadata><manifest>{"".join(items)}<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/></manifest><spine toc="ncx">{"".join(order)}</spine></package>'''
    container='<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    for fn,(med,data) in files.items():
        if fn.endswith('.xhtml'):XML.fromstring(data)
    XML.fromstring(opf);XML.fromstring(ncx)
    with ZipFile(output,'x',compression=ZIP_DEFLATED) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=ZIP_STORED)
        z.writestr('META-INF/container.xml',container)
        z.writestr('EPUB/content.opf',opf);z.writestr('EPUB/toc.ncx',ncx)
        for fn,(_,data) in files.items():z.writestr('EPUB/'+fn,data)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('--page');p.add_argument('--css')
    p.add_argument('--media');p.add_argument('--out');p.add_argument('--report')
    p.add_argument('--allow-missing',action='store_true')
    p.add_argument('--skin',action='append',choices=list(CATALOG)+['none'])
    p.add_argument('--lang',choices=['zh-Hans','zh-Hant','en'])
    args=p.parse_args()
    src=get(args.source);blocks=content(src);wid=workid(src)
    title=src.select_one('#preface h1') or src.title
    if not title:raise ValueError('找不到作品标题')
    title=title.get_text(strip=True)
    by=src.select_one('.byline a') or src.select_one('.byline')
    author=by.get_text(' ',strip=True) if by else 'Anonymous'
    source='https://archiveofourown.org/works/'+wid if wid else 'AO3'
    raw=read_skin(src)
    if args.page:
        page=get(args.page)
        if not wid or workid(page)!=wid:raise ValueError('网页与下载版的作品编号不一致或无法核对。')
        raw=read_skin(page) or raw
    if args.css:raw=Path(args.css).read_text(encoding='utf-8-sig')
    original,skipped=clean_css(raw)
    media=Media(args.media,src)
    lang=args.lang or ('zh-Hans' if re.search('[中文國语語汉漢]{2}|Chinese',src.select_one('#preface').get_text()) or len(re.findall('[一-龥]',blocks[0].text[:600]))>45 else 'en')
    zh=lang.startswith('zh')
    report={'work':wid,'title':title,'chapters':len(blocks),'has_original_css':bool(original),'skipped_css':skipped,'pages':[],'images':[{'name':f'img{i:04d}','url':u} for i,u in enumerate(media.urls,1)]}
    files={'book.css':('text/css',(ASSETS/'book.css').read_text())}
    spine=['intro.xhtml','nav.xhtml'];labels=[('intro.xhtml','作品简介')]
    def add(name,label,kind,body,sheet=''):
        s=doc(label,kind,body,sheet,zh)
        if lang=='zh-Hant':s=s.replace('zh-Hans','zh-Hant')
        files[name]=('application/xhtml+xml',s)
    tags=src.select_one('#preface dl')
    notes=src.select('#preface blockquote')
    summary=''.join('<div class="blurb">'+media.clean(b,src)+'</div>' for b in notes)
    meta='<dl>'+media.clean(tags,src)+'</dl>' if tags else ''
    add('intro.xhtml','作品简介','intro',f'<section><h1>{esc(title)}</h1><p class="author">{esc(author)}</p></section>{summary}<p class="start"><a href="nav.xhtml">目录</a>　<a href="ch1.xhtml">开始阅读</a></p>{meta}<p class="source"><a href="{source}">AO3 原文</a></p>' if wid else f'<h1>{esc(title)}</h1>{summary}{meta}')
    links=['<li class="front"><a href="intro.xhtml">作品简介</a></li>']
    def note(x):
        return '<aside class="note"><h2>作者的话</h2>'+media.clean(x,src)+'</aside>' if x else ''
    for i,c in enumerate(blocks,1):
        h=c.find_previous_sibling(class_='group')
        heading=h.find('h2') if h else None
        name=re.sub(r'^Chapter\s+\d+\s*[:：]?\s*','',heading.get_text(strip=True),flags=re.I) if heading else ''
        name=name or ('正文' if len(blocks)==1 else '第'+str(i)+'章')
        start=note(h.find('blockquote')) if h else ''
        end=note(src.select_one(f'#endnotes{i} blockquote'))
        hits,chosen,use_original=choose(c,original,args.skin)
        cs=classes(c)
        sheet='';csscode='';removed=0;extra=''
        if use_original:
            csscode=original
        elif chosen:
            for key in chosen:
                code,count=bundled(key)
                csscode+='\n'+code;removed+=count
            if set(chosen)&WOVEN:extra='<p class="source">Work Skin · <a href="https://archiveofourown.org/users/wovenstarlight">@wovenstarlight</a></p>'
        mode='author' if use_original else 'template' if chosen else 'unmatched' if cs else 'plain'
        unknown=sorted(x for x in cs if '.'+x not in csscode and not re.match(r'^(?:rd|wa)-.+-[\da-fA-F]{6}$',x))
        report['pages'].append(dict(chapter=i,mode=mode,detected=hits,applied=chosen,unmatched_classes=unknown,css_omissions=removed))
        if hits and set(hits)&{'email','whatsapp','reddit'} and csscode:
            classes(c,True)
            csscode+='\n'+(ASSETS/'compatibility.css').read_text()
        if csscode:
            dest='author.css' if use_original and not set(hits)&{'email','whatsapp','reddit'} else f'work{i}.css'
            files[dest]=('text/css',csscode)
            sheet=f'<link rel="stylesheet" type="text/css" href="{dest}"/>'
        for q in c.find_all('p',recursive=False):
            if not q.get('class') and not q.find('img'):
                if not q.text.strip():q['class']=['blank']
                elif q.text.strip() in ('*','***','<<<','>>>','＞＞＞','＜＜＜','fin.','end'):q['class']=['separator']
        before=norm(c.get_text())
        if 'email' in hits:
            for a in c.select('.email-link'):
                em=a.parent if a.parent.name=='em' else a
                left,right=em.previous_sibling,em.next_sibling
                if isinstance(left,str) and left.endswith('<') and isinstance(right,str) and right.startswith('>'):
                    left.replace_with(left[:-1])
                    right.replace_with(right[1:])
                    em.wrap(src.new_tag('span',attrs={'class':'address'}))
                    em.insert_before('<');em.insert_after('>')
        markup=media.clean(c,src)
        if not c.select_one(".missing") and before!=norm(c.get_text()):raise ValueError('清理 HTML 时正文发生变化，停止转换')
        digits='〇一二三四五六七八九'
        cn=digits[i] if i<10 else (('' if i<20 else digits[i//10])+'十'+(digits[i%10] if i%10 else '')) if i<100 else str(i)
        ch='第'+cn+'章' if zh else 'Chapter '+str(i)
        header=f'<header><p class="small">{ch}</p><h1>{esc(name)}</h1></header>' if len(blocks)>1 else ''
        kind='special' if hits and all(t.get('class') for t in c.find_all(recursive=False)) else 'prose'
        fn=f'ch{i}.xhtml'
        label=f'{i:02d}　{name}'
        add(fn,label,'chapter',f'<section epub:type="chapter">{header}{start}<div id="workskin"><div class="userstuff {kind}">{markup}</div></div>{end}{extra}</section>',sheet)
        spine.append(fn);labels.append((fn,label))
        links.append(f'<li><a href="{fn}"><span class="num">{i:02d}　</span>{esc(name)}</a></li>')
    tail=src.select_one('#afterword')
    if tail:
        add('after.xhtml','后记','intro','<h1>后记</h1>'+media.clean(tail,src))
        spine.append('after.xhtml');labels.append(('after.xhtml','后记'))
        links.append('<li class="front"><a href="after.xhtml">后记</a></li>')
    add('nav.xhtml','目录','nav','<nav epub:type="toc" id="toc"><h1>目录</h1><ol>'+''.join(links)+'</ol></nav>')
    report['missing_images']=len(media.missing)
    report['embedded_images']=len(media.files)
    report['missing_urls']=media.missing
    print(json.dumps({k:v for k,v in report.items() if k not in ('images','missing_urls')},ensure_ascii=False))
    if args.report:
        with open(args.report,'x',encoding='utf-8') as fp:json.dump(report,fp,ensure_ascii=False,indent=2)
    if args.out:
        if media.missing and not args.allow_missing:sys.exit('图片缺失。补齐 --media，或明确使用 --allow-missing 输出带占位符的预览。')
        files.update(media.files)
        package(args.out,files,spine,labels,title,author,lang,source)

if __name__=='__main__':main()
