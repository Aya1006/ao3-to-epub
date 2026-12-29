"""Offline Work Skin selection. Never run input markup or fetch linked resources."""
import json,re
from pathlib import Path
import tinycss2 as css
ASSETS=Path(__file__).resolve().parents[1]/'assets'
CATALOG=json.loads((ASSETS/'catalog.json').read_text())
WOVEN={'discord','discord_v2','sranks_hs','sranks_system','homestuck_ex','orv_system'}
UPSTREAM=WOVEN|{'deworkskin','wo3'}

def classes(node,alias=False):
    found=set()
    for tag in node.select('[class]'):
        labels=tag['class'][:]
        found.update(labels)
        for cls in labels:
            plain=re.sub(r'^(wa-.+|rd-.+)-[\da-fA-F]{6}$',r'\1',cls)
            found.add(plain)
            if alias and plain not in tag['class']:tag['class'].append(plain)
    return found

def match(node):
    cs=classes(node)
    hits=[k for k,patterns in CATALOG.items() if any(set(p)<=cs for p in patterns)]

    if 'discord_v2' in hits and node.select_one('.discord p.upload'):
        hits[hits.index('discord_v2')]='discord'
    return hits

def read_skin(soup):
    return '\n'.join(str(t.string or '') for t in soup.find_all('style') if '#workskin' in str(t.string or ''))

def unsafe(tokens):
    for t in tokens:
        if t.type in ('url','error','bad-url','at-keyword'):return True
        if t.type=='function':
            if t.lower_name in ('expression','url','image','src','element','paint','image-set','-webkit-image-set','cross-fade') or unsafe(t.arguments):return True
        if hasattr(t,'content') and unsafe(t.content):return True
    return False

def clean_css(raw,scoped=True):
    lines=[]; dropped=0
    for r in css.parse_stylesheet(raw,skip_comments=True,skip_whitespace=True):
        if r.type!='qualified-rule':
            dropped+=1;continue
        selector=css.serialize(r.prelude).strip()
        if scoped and not all(re.match(r'^#workskin(?:\s|[>.:#\[])',x.strip()) for x in selector.split(',')):
            dropped+=1;continue
        if unsafe(r.prelude) or '<' in selector:
            dropped+=1;continue
        props=[]
        for d in css.parse_declaration_list(r.content,skip_comments=True,skip_whitespace=True):
            if d.type!='declaration' or d.lower_name in ('behavior','-moz-binding') or unsafe(d.value):
                dropped+=1;continue
            if d.lower_name=='position' and css.serialize(d.value).strip() in ('fixed','sticky'):
                dropped+=1;continue
            val=css.serialize([d])
            props.append(re.sub(r'z-index:\s*(\d+)\.0;',r'z-index: \1;',val))
        if props:lines.append(selector+' {'+''.join(props)+'}')
    return '\n'.join(lines),dropped

def bundled(name):
    raw=(ASSETS/'skins'/(name+'.css')).read_text()
    code,n=clean_css(raw,False)
    if name in WOVEN:code='/* Adapted from @wovenstarlight, https://archiveofourown.org/users/wovenstarlight */\n'+code
    if name=='wo3':code='/* '+(ASSETS/'skins/wo3-LICENSE.txt').read_text()+' */\n'+code
    return code,n

def choose(body,original,force):
    hits=match(body)
    if force==['none']:return hits,[],False
    if force:return hits,force,False
    if not original:return hits,hits,False
    return hits,[],True
