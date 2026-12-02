"""Editorial grouping, acoustic onset refinement, and portable word timeline for this song."""
from __future__ import annotations
import argparse, json, re, subprocess, hashlib, math
from pathlib import Path
import numpy as np
from scipy import signal, ndimage
ROOT=Path(__file__).resolve().parents[1]
PROJECT_TITLE='袈裟 · 空相'
TIMELINE=ROOT/'lyric'/'卦者灵风 - 袈裟.v2.逐词.json'
HAN=re.compile(r'[\u3400-\u9fff]')
# | divides highlighted words. / is a motivated change of caption at a phrase boundary.
PLAN='''给我|你的|袈裟
当我|把它|披到|身上/就是|一段|佳话
施主|可否|为我|添一份/成佛的|砝码
五光十色|助我|修行/巩固|生根|发芽
请你|献上|袈裟
拜托|这对我|真的|非常|重要
我的|瓶颈|正在|动摇
呜|急需|一抹|猛药
非凡的|功效
我|找来了|千年的|灵芝/和|万年的|人参|捣碎|冲搅
和着|朱砂|映的|满江红了/做成|神丹|入药
我品|水温|刚刚好/在锅内|掀起|波波|浪潮
小妖|把汤熬|别大意|放哨/有|不同的|杂质|记得|挑出|藏好
无数个|深夜|和|清晨/都要|早起|别偷懒
功德|还是|不够/从|别的|妖修|身上|周转|再
水面|映出|一抹|黑熊|面庞/有些|凶煞
我那|心中|桎梏/就要|依靠|袈裟|融化
佛祖|菩萨|不知/我的|虔诚|是否|送达
所以|赶紧|献上|袈裟
这|唐僧|我记得|非常|好骗
取下|袈裟|本应|易如反掌
喊那|观音禅院|众僧|多多|美言
三人成虎|金蝉子|也|难挡
山中的|熊仙|是|佛门的|延续
你到这|就是|与|佛门|缘起
献出|袈裟|你可否|愿意
我在此|送你|“一场|天理”
我就要|成佛
依靠|药力|谎言|偷窃/就是|不靠|积攒|功德
只有|劣佛|驱逐|良佛
我们|才能|尽情|吸收|人间的|香火
即使|这次|被|孙猴|识破
我也将|在|未来|不断|执着
别人|成佛|衣服|变成|袈裟
我|披上|袈裟|假装|自己|是佛'''
plans={l.replace('/','').replace('|',''):[p.split('|') for p in l.split('/')] for l in PLAN.splitlines()}

def audio_context(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','16000','-f','f32le','-'])
    x=np.frombuffer(raw,'<f4');fr=np.lib.stride_tricks.sliding_window_view(np.pad(x,(200,200)),400)[::80]
    sp=np.abs(np.fft.rfft(fr*np.hanning(400),axis=1))
    band=np.stack([np.log(.18+np.mean(sp[:,l:h],axis=1)) for l,h in [(2,5),(5,9),(9,15),(15,23),(23,32),(32,45),(45,65),(65,92),(92,128),(128,177)]],axis=1)
    d=np.maximum(0,band[2:]-band[:-2]).mean(1);d=np.r_[0,d,0]
    db=10*np.log10(np.mean(fr*fr,axis=1)+1.e-12)
    return band,d,db

def repeat_consensus(rows,band):
    # Borrow high-confidence syllables only when both the beginning and end of an independently
    # recorded refrain actually correlate, so the stretched final hook keeps its own timing.
    out=[np.array(r['peak']) for r in rows]; aligns=[]
    for i,one in enumerate(rows):
        cur=out[i].copy();stack=[cur];ws=[1.5/(1+np.abs(one['quality'])*.55)];matched=[]
        for j,two in enumerate(rows):
            if j==i or one['text']!=two['text']:continue
            dur=min(one['e']-one['s'],two['e']-two['s'],3.45)-.20
            if dur<.6:continue
            def reg(l,r):
                at=np.arange(int((one['s']+l)/.005),int((one['s']+r)/.005))
                sh=round((two['s']-one['s'])/.005)
                a=band[at];a=a-np.mean(a,axis=0);a=a/(np.linalg.norm(a,axis=0)+1.e-5)
                vals=[]
                for k in range(-42,43):
                    b=band[at+sh+k];b=b-b.mean(axis=0);b=b/(np.linalg.norm(b,axis=0)+1.e-5)
                    vals.append(np.mean(np.sum(a*b,axis=0)))
                n=np.argmax(vals);return (sh+n-42)*.005,float(vals[n])
            delta1,c1=reg(.03,dur*.54);delta2,c2=reg(dur*.47,dur)
            if min(c1,c2)<.705 or abs(delta1-delta2)>.052:continue
            proposed=np.array(two['peak'])-(delta1+delta2)*.5
            # Do not force two different performances together.
            weight=(min(c1,c2)**2)/(1+np.abs(two['quality'])*.55)*np.exp(-(abs(proposed-cur)/.21)**2)
            stack.append(proposed);ws.append(weight);matched.append((j,round(min(c1,c2),2)))
        out[i]=np.average(stack,axis=0,weights=ws)
        if matched:aligns.append((i,matched))
    return out,aligns

def assemble(d):
    rows=json.loads((d/'anchors.json').read_text(encoding='utf8'));band,flux,db=audio_context(d/'vocal.wav')
    peaks,matched=repeat_consensus(rows,band)
    print('repeat consistency independently confirmed for',len(matched),'lines')
    starts=[]
    for i in range(len(rows)):
        t=peaks[i].copy();n=len(t);s,e=rows[i]['s'],rows[i]['e']
        if i and t[0]<s-.14:t[0]=max(s-.014,min(t[1]-.075,s+.04))
        if i and t[-1]>e-.03:t[-1]=max(t[-2]+.065,e-.065)
        times=[]
        for k,v in enumerate(t):
            dt=v-t[k-1] if k else .21
            # CTC posteriors gather around the syllable nucleus. Look back to the consonant attack
            # on the isolated lead and locally refine on a 5 ms spectral-onset grid.
            lag=np.clip(.038+dt*.19,.053,.111)
            desired=v-lag
            lo=int(round((desired-.035)/.005));hi=int(round((desired+.034)/.005))+1
            idx=np.arange(max(1,lo),min(len(flux)-1,hi))
            sal=ndimage.gaussian_filter1d(flux[idx],.8)
            sal=sal/(max(.20,np.percentile(flux[max(0,lo-28):hi+28],88)))
            best=idx[np.argmax(np.minimum(sal,2.8)-((idx*.005-desired)/.03)**2)]
            onset=.32*desired+.68*best*.005
            if times:onset=max(onset,times[-1]+.046)
            times.append(onset)
        starts.append(times)
    # Prevent a late CTC peak of the previous line from overlapping the next downbeat.
    for i in range(1,len(rows)-1):
        latest=starts[i+1][0]-.047
        for k in range(len(starts[i])-1,-1,-1):
            starts[i][k]=min(starts[i][k],latest);latest=starts[i][k]-.045
    out=[]
    for i,r in enumerate(rows):
        text=r['text']
        if i==0 and text=='袈裟':continue  # The LRC title credit sits over an instrumental at -70 dBFS.
        group=plans[text];start=np.array(starts[i]);chars=HAN.findall(text)
        next_on=starts[i+1][0] if i+1<len(rows) else 138
        last=start[-1]
        left=int((last+.085)/.005);right=int(min(next_on-.018,last+1.9)/.005)
        if right<=left:stop=next_on-.012
        else:
            span=ndimage.median_filter(db[max(0,int(last/.005)-6):right+4],size=5)
            threshold=max(-42.,float(np.percentile(span,82))-25.)
            active=ndimage.median_filter(db[left:right],size=7)>threshold
            off=None; need=19
            if len(active)>=need:
                runs=np.convolve((~active).astype(int),np.ones(need,dtype=int),'valid')
                found=np.where(runs>=need)[0]
                if len(found):off=left+int(found[0])
            stop=min(next_on-.01,(off*.005+.018 if off is not None else right*.005))
        stop=max(last+.045,stop);ptr=0
        for part in group:
            words=[]
            for w in part:
                count=len(HAN.findall(w));k=ptr;ptr+=count
                end=start[ptr] if ptr<len(chars) else stop
                words.append({'text':w,'in':round(float(start[k]),3),'out':round(float(end),3)})
            out.append({'line':i,'text':''.join(part),'words':words})
        if ptr!=len(chars):raise ValueError(text)
    for i,cue in enumerate(out):
        first=cue['words'][0]['in'];last=cue['words'][-1]['out']
        previous=out[i-1]['words'][-1]['out'] if i else 0
        nxt=out[i+1]['words'][0]['in'] if i+1<len(out) else 145
        cue['show']=round(max(previous,first-.16),3)
        cue['hide']=round(min(nxt,last+.15),3)
    # Adjacent cards can only share a cut, never be double exposed.
    for x,y in zip(out,out[1:]):
        if x['hide']>y['show']:
            m=round((x['hide']+y['show'])/2,3);x['hide']=y['show']=m
    for c in out:
        assert c['show']<=c['words'][0]['in']+.001 and c['hide']>=c['words'][-1]['out']-.001
        assert all(w['out']-w['in']>=.042 for w in c['words'])
    h=hashlib.md5(next((ROOT/'music').glob('*.mp3')).read_bytes()).hexdigest()
    doc={'title':PROJECT_TITLE,'audio_md5':h,'units':'seconds','timing':'lead-vocal and mix CTC, vocal attack refinement; repeated hooks cross-checked','cues':out}
    TIMELINE.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(out),'caption cards;',sum(len(c['words']) for c in out),'word highlights;',out[0]['show'],'to',out[-1]['hide'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);a=p.parse_args();assemble(a.work)
