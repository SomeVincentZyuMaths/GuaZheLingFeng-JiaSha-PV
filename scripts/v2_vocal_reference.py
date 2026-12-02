"""Extract a temporary vocal reference for timing, never for the published soundtrack."""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
from scipy import fft
from scipy.io import wavfile
import onnxruntime as ort
def split(src,model,dst,device='DmlExecutionProvider'):
    buf=subprocess.check_output(['ffmpeg','-v','error','-i',str(src),'-map','0:a:0','-ar','44100','-ac','2','-f','f32le','-'])
    mix=np.frombuffer(buf,'<f4').reshape(-1,2).T
    opt=ort.SessionOptions();opt.intra_op_num_threads=4;opt.inter_op_num_threads=1;opt.enable_mem_pattern=False
    providers=[device,'CPUExecutionProvider'] if device!='CPUExecutionProvider' and device in ort.get_available_providers() else ['CPUExecutionProvider']
    ses=ort.InferenceSession(str(model),sess_options=opt,providers=providers)
    # UVR-MDX-NET-Voc_FT's published STFT and gain settings; same length as the original.
    n_fft,hop,T,F=7680,1024,256,3072;N=(T-1)*hop;guard=24*hop;step=N-2*guard
    win=np.hanning(n_fft+1)[:-1].astype('f4');w2=win*win
    denominator=np.zeros(N+n_fft,'f4')
    for j in range(T):denominator[j*hop:j*hop+n_fft]+=w2
    src=np.pad(mix,((0,0),(guard,guard+N)))
    chunks=[]
    for start in range(0,mix.shape[1],step):
        q=src[:,start:start+N];q=np.pad(q,((0,0),(n_fft//2,n_fft//2)),mode='reflect')
        spec=fft.rfft(np.lib.stride_tricks.sliding_window_view(q,n_fft,axis=1)[:,::hop,:]*win,axis=-1,workers=2).transpose(0,2,1)
        st=np.stack((spec.real,spec.imag),axis=1).reshape(4,n_fft//2+1,T)
        st=np.ascontiguousarray(st[None,:,:F,:],dtype='f4');st[:,:,:3,:]=0
        out=ses.run(None,{ses.get_inputs()[0].name:st})[0][0].reshape(2,2,F,T)
        b=np.zeros((2,n_fft//2+1,T),np.complex64);b[:,:F]=out[:,0]+1j*out[:,1]
        frames=fft.irfft(b.transpose(0,2,1),n=n_fft,axis=-1,workers=2)*win
        a=np.zeros((2,N+n_fft),'f4')
        for j in range(T):a[:,j*hop:j*hop+n_fft]+=frames[:,j,:]
        a/=np.maximum(denominator,.000001)
        chunks.append(a[:,n_fft//2+guard:n_fft//2+N-guard].copy()*1.021)
        if len(chunks)%10==0:print('vocal reference %.0f%%'%min(100,(start+step)/mix.shape[1]*100),flush=True)
    result=np.concatenate(chunks,axis=1)[:,:mix.shape[1]]
    mono=result.mean(axis=0)
    wavfile.write(str(dst),44100,mono.astype('f4'));print('vocal reference:',dst,len(mono),float(np.max(np.abs(mono))),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('audio',type=Path);p.add_argument('model',type=Path);p.add_argument('out',type=Path);p.add_argument('--device',default='DmlExecutionProvider');a=p.parse_args()
    split(a.audio,a.model,a.out,a.device)
