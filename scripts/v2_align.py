"""Acoustic character timing for the Jiasha PV; turns audio and the exact LRC into measured CTC anchors.
Working files (models, stems and posteriors) belong in a disposable directory. No new audio is mixed."""
from __future__ import annotations
import argparse, json, re, math, itertools, subprocess
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
import onnxruntime as ort
import kaldi_native_fbank as knf
from pypinyin import lazy_pinyin

ROOT=Path(__file__).resolve().parents[1]
CD=re.compile(r'[\u3400-\u9fff]')
def lrc():
    res=[]
    for line in next((ROOT/'lyric').glob('*.lrc')).read_text(encoding='utf-8-sig').splitlines():
        m=re.match(r'\[(\d+):(\d+(?:\.\d+)?)\](.*)',line)
        if m and not re.match(r'\s*(作词|作曲|编曲)\s*[:：]',m[3]):
            res.append((int(m[1])*60+float(m[2]),m[3].strip()))
    return res
def get_audio(p):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-ar','16000','-ac','1','-f','f32le','-']),'<f4')
def features(x,mvn):
    opts=knf.FbankOptions();opts.frame_opts.samp_freq=16000;opts.frame_opts.frame_shift_ms=10;opts.frame_opts.frame_length_ms=25
    opts.frame_opts.dither=0;opts.frame_opts.window_type='hamming';opts.frame_opts.snip_edges=True;opts.mel_opts.num_bins=80
    fb=knf.OnlineFbank(opts);fb.accept_waveform(16000,(x*32768).tolist());fb.input_finished()
    v=np.stack([fb.get_frame(i) for i in range(fb.num_frames_ready)]);n=len(v)
    # Seven successive frames centered on every sixth frame. Edge padding matches the model frontend.
    ix=np.clip(np.arange(0,n,6)[:,None]+np.arange(-3,4)[None,:],0,n-1)
    v=v[ix].reshape(-1,560)
    params=[np.fromstring(s,sep=' ',dtype='f4') for s in re.findall(r'\[([^\]]+)\]',mvn) if len(s.split())==560]
    return np.ascontiguousarray((v+params[0])*params[1],dtype='f4')
def session(d):
    opts=ort.SessionOptions();opts.intra_op_num_threads=5;opts.inter_op_num_threads=1
    return ort.InferenceSession(str(d/'sense.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
def infer(sess,feature):
    return sess.run(None,{'speech':feature[None],'speech_lengths':np.array([len(feature)],'i4'),
                     'language':np.array([3],'i4'),'textnorm':np.array([15],'i4')})[0][0,4:4+len(feature)].astype('f4')
def spell(s):return ''.join(lazy_pinyin(s))
def read_ids(tokens):
    exact={};tones={}
    for i,k in enumerate(tokens):
        k=k.lstrip('▁')
        if len(k)==1 and CD.fullmatch(k):
            exact.setdefault(k,[]).append(i);tones.setdefault(spell(k),[]).append(i)
    return exact,tones
def shrink(logits,chars,exact,tones):
    p=logits-logsumexp(logits,axis=1,keepdims=True)
    best=p.max(axis=-1)
    # Untranscribed breaths and ad-libs may occupy a blank; they must not force adjacent words to move.
    blank=np.maximum(p[:,0],best-2.0);cols=[blank]
    for ch in chars:
        candidates=exact.get(ch,[]);hom=tones.get(spell(ch),[])
        a=np.max(p[:,candidates],axis=1) if candidates else np.full(len(p),-35.)
        if hom:a=np.maximum(a,np.max(p[:,hom],axis=1)-2.25)
        cols.append(a)
    return np.stack(cols,axis=1),logits.argmax(-1)
def greedy(ids,toks):
    return ''.join(toks[i] for i,_ in itertools.groupby(ids.tolist()) if i and i<len(toks) and not toks[i].startswith('<')).replace('▁',' ')
def measure(d, rows):
    toks=json.loads((d/'tokens.json').read_text(encoding='utf-8-sig'));exact,tones=read_ids(toks);ses=session(d)
    mvn=(d/'am.mvn').read_text()
    v=features(get_audio(d/'vocal.wav'),mvn);m=features(get_audio(next((ROOT/'music').glob('*.mp3'))),mvn)
    store={};diag=[]
    for idx,(start,text) in enumerate(rows):
        end=rows[idx+1][0] if idx+1<len(rows) else start+3.75
        # Wide contexts let the model see real phrase starts; exact line tags are a loose guard rail only.
        a=max(0,int((start-.84)//.06));b=min(len(v),int(math.ceil((end+.65)/.06)))
        chars=CD.findall(text)
        one,iv=shrink(infer(ses,v[a:b]),chars,exact,tones)
        two,im=shrink(infer(ses,m[a:b]),chars,exact,tones)
        store['v'+str(idx)]=one;store['m'+str(idx)]=two;store['a'+str(idx)]=np.array(a)
        diag.append({'i':idx,'time':start,'text':text,'vocal':greedy(iv,toks),'mix':greedy(im,toks)})
    for tag,lo,hi in [('intro',0,12.58),('tail',132.0,150.60)]:
        i=int(lo/.06);j=int(hi/.06);log=infer(ses,v[i:j]);out=log.argmax(-1)
        diag.append({'special':tag,'text':greedy(out,toks),'marks':[(round((i+k)*.06,2),toks[x]) for k,x in enumerate(out) if x and (k==0 or out[k-1]!=x) and not toks[x].startswith('<')]})
    np.savez_compressed(d/'evidence.npz',**store)
    (d/'recognized.json').write_text(json.dumps(diag,ensure_ascii=False,indent=1),encoding='utf-8')
def anchors(scores,times,start,end,chars):
    n=len(chars);T=len(times);K=2*n+1;E=np.repeat(scores[:,0:1],K,axis=1);E[:,1::2]=scores[:,1:]
    width=end-start
    for j in range(n):
        # A shallow ordering prior only resolves weak/indistinct syllables. The voice dominates.
        frac=(j+.4)/max(n,.8);exp=start+min(width,3.7)*frac
        radius=max(.32,width*.33)
        E[:,2*j+1]-=np.maximum(0,abs(times-exp)-radius)*1.90
        E[:,2*j+1]-=np.maximum(0,start-.32-times)*27.+np.maximum(0,times-(end+.04))*27.
    prev=np.full(K,-1e12);prev[0]=0;path=np.zeros((T,K),dtype='i2')
    for t in range(T):
        stay=prev;step=np.r_[-1e12,prev[:-1]];skip=np.r_[[-1e12,-1e12],prev[:-2]];skip[0::2]=-1e12
        for j in range(1,n):
            if chars[j]==chars[j-1]:skip[2*j+1]=-1e12
        mat=np.vstack([stay,step,skip]);pick=np.argmax(mat,axis=0);path[t]=pick
        prev=mat[pick,np.arange(K)]+E[t]
    k=K-1 if prev[-1]>prev[-2] else K-2;states=np.empty(T,int)
    for t in range(T-1,-1,-1):states[t]=k;k-=path[t,k]
    peak=[];conf=[]
    for j in range(n):
        at=np.where(states==j*2+1)[0]
        if not len(at):raise ValueError('empty CTC path '+str((start,j,chars)))
        q=at[np.argmax(scores[at,j+1])];peak.append(float(times[q]));conf.append(float(scores[q,j+1]))
    return np.array(peak),np.array(conf)
def decode(d,rows):
    a=np.load(d/'evidence.npz');out=[]
    for i,(s,text) in enumerate(rows):
        e=rows[i+1][0] if i+1<len(rows) else s+3.75
        ch=CD.findall(text);v,m=a['v'+str(i)],a['m'+str(i)];times=(int(a['a'+str(i)])+np.arange(len(v)))*.06+.0125
        # Preserve a strong reading in either source; the isolated lead is normally clearer.
        fused=np.logaddexp(v+math.log(.74),m+math.log(.26))
        peaks,quality=anchors(fused,times,s,e,ch)
        out.append({'i':i,'s':s,'e':e,'text':text,'peak':[round(x,3) for x in peaks],'quality':[round(x,2) for x in quality]})
    (d/'anchors.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('--cached',action='store_true');args=p.parse_args();rows=lrc()
    if not args.cached:measure(args.work,rows)
    decode(args.work,rows);print(f'{len(rows)} lines measured')
