"""Small offline regression test, using only synthetic examples."""
import json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from bs4 import BeautifulSoup
from skins import match,bundled,read_skin,clean_css,CATALOG
examples={
'discord':'discord message upload','discord_v2':'discord message','sranks_system':'window windowcontent',
'sranks_hs':'hyj hyh','orv_system':'windorv inner','deworkskin':'de-convo de-skill',
'homestuck_ex':'prompt com1','wo3':'message-component msg-bubble',
'whatsapp':'wa-row-22ffab wa-bubble-22ffab','reddit':'rd-wrap-123abc rd-card-123abc',
'email':'textfield ebody','twitter':'twt twt-content','news':'article-box article-menu',
'texting':'texting-container left','basic':'book dropcap'}
def soup(s):return BeautifulSoup(s,'html5lib')
def main():
    assert set(examples)==set(CATALOG)
    for key,classes in examples.items():
        d=soup(f'<div class="{classes}"><p class="upload">ok</p></div>' if key=='discord' else f'<div class="{classes}">ok</div>')
        assert match(d)==[key],key
        css,_=bundled(key)
        assert css and 'url(' not in css.lower(),key
    assert not match(soup('<p class="message">Hello</p>'))
    assert clean_css(read_skin(soup('<style>#workskin .custom{color:red}</style>')))[0]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        doc=root/'example.html'
        doc.write_text('<div id="preface"><h1>Sample</h1></div><div id="chapters"><div class="userstuff"><div class="discord lightmode"><div class="message"><p>Hello</p></div></div></div><div class="userstuff"><p>Second.</p></div></div>',encoding='utf-8')
        target=root/'sample.epub'
        report=subprocess.check_output([sys.executable,str(Path(__file__).with_name('ao3.py')),str(doc),'--out',str(target)])
        assert [x['mode'] for x in json.loads(report)['pages']]==['template','plain']
        with zipfile.ZipFile(target) as z:
            assert z.testzip() is None and z.read('mimetype')==b'application/epub+zip'
            assert b'@wovenstarlight' in z.read('EPUB/ch1.xhtml') and b'work1.css' not in z.read('EPUB/ch2.xhtml')
    print('PASS',len(examples),'skin signatures and offline two-chapter export')
if __name__=='__main__':main()
