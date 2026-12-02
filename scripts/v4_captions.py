"""Typeset the v4 Chinese/pinyin pair from ONE word clock. Coordinates are at 1080p."""
import os, unicodedata
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import render_v2 as v2

PRON = v2.ROOT/'lyric'/'卦者灵风 - 袈裟.v4.拼音.tsv'
SS = 2
# Independent ink baselines; the ruby never moves when the highlighted word changes.
RUBY_BASE, HAN_BASE = 37, v2.BASE

def is_han(ch):
    return '\u3400' <= ch <= '\u9fff'

def load():
    cues = v2.read_timeline()
    rows = {}
    for row in PRON.read_text(encoding='utf-8-sig').splitlines():
        if not row or row.startswith('#'): continue
        line, roman = unicodedata.normalize('NFC',row).split('\t')
        sounds = roman.split()
        if line in rows or len(sounds) != sum(map(is_han,line)):
            raise ValueError('拼音乐句或音节数不符：'+line)
        it = iter(sounds); rows[line] = [next(it) if is_han(c) else '' for c in line]
    if set(rows) != {c['text'] for c in cues}: raise ValueError('拼音表和词轴乐句不一致')
    for cue in cues: cue['ruby'] = rows[cue['text']]
    return cues

@lru_cache(None)
def faces():
    han = v2.typeface(64*SS)
    fonts = Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    ruby = ImageFont.truetype(str(fonts/'cambria.ttc'),27*SS,index=0)
    missing = bytes(ruby.getmask('\uffff'))
    if any(bytes(ruby.getmask(c)) == missing for c in 'āáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜ'):
        raise ValueError('拼音字体缺少声调字形')
    return han,ruby

@lru_cache(None)
def measure(ch,syll):
    han,ruby = faces(); ha = han.getlength(ch)/SS
    if not syll: return min(ha,39.), ha
    py = ruby.getlength(syll)/SS
    return max(ha,py+7.),ha

def layout(cue):
    ruby = iter(cue['ruby']); groups = []
    for word in cue['words']:
        cells=[]
        for ch in word['text']:
            syll=next(ruby); width,advance=measure(ch,syll); cells.append((ch,syll,width,advance))
        groups.append((cells,sum(x[2] for x in cells)+1.25*(len(cells)-1)))
    width=sum(w for _,w in groups)+7.*(len(groups)-1)
    if width>v2.X*.83: raise ValueError('双层字幕越出安全区：'+cue['text'])
    return groups,(v2.X-width)/2

def line_mask(cue):
    han,ruby=faces(); groups,x=layout(cue); bounds=[]
    hi=Image.new('L',(v2.X*SS,v2.H*SS)); pen=ImageDraw.Draw(hi)
    for cells,w in groups:
        left=x
        for j,(ch,syll,width,ha) in enumerate(cells):
            mid=(x+width*.5)*SS
            pen.text((round(mid),HAN_BASE*SS),ch,font=han,fill=255,anchor='ms')
            if syll: pen.text((round(mid),RUBY_BASE*SS),syll,font=ruby,fill=255,anchor='ms')
            x+=width+(1.25 if j+1<len(cells) else 0.)
        bounds.append((left-2.,left+w+2.)); x+=7.
    ink=hi.resize((v2.X,v2.H),Image.Resampling.LANCZOS)
    edge=ink.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.36))
    soft=edge.filter(ImageFilter.GaussianBlur(3.9));shadow=Image.new('L',ink.size);shadow.paste(soft,(1,3))
    return Image.merge('RGB',(ink,edge,shadow)),bounds

# The smaller line uses a quieter paper tone; both lines take gold with precisely the same mask.
FRAG=v2.FRAG.replace('c=mix(c,mix(paper,gold,focused),ink*opacity);', '''
   float smallType=1.-smoothstep(902.,909.,p.y);
   paper=mix(paper,vec3(.90,.854,.748),smallType);
   gold=mix(gold,vec3(1.,.822,.409),smallType);
   c=mix(c,mix(paper,gold,focused),ink*opacity);''')
