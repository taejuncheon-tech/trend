import numpy as np,subprocess,sys,wave
F1=float(sys.argv[1]); sr=48000
x=np.frombuffer(subprocess.run('ffmpeg -v error -i B.mp4 -ac 1 -ar 48000 -f f32le -',shell=True,capture_output=True).stdout,np.float32).astype(float)
t0,t1=4.075,4.275; a,b=int(t0*sr),int(t1*sr); p=16; D=3
# work at 16k band via decimation-free approach: LPC on 16k signal, apply ratio filter H_new/H_old = A_old/A_new at 16k then upsample difference
from numpy.fft import rfft,irfft
def rs(y,n): # fft resample
    Y=rfft(y); m=n//2+1; Z=np.zeros(m,complex); k=min(m,len(Y)); Z[:k]=Y[:k]; return irfft(Z,n)*n/len(y)
seg=x[a-4800:b+4800].copy(); L=len(seg)//3*3; seg=seg[:L]; lo=rs(seg,L//3); fs=16000
N=480;H=120; w=np.hanning(N+1)[:-1]; out=np.zeros(len(lo)+N); norm=np.zeros(len(lo)+N)
for i in range(0,len(lo)-N,H):
    s=lo[i:i+N]; tc=t0-.1+(i+N/2)/fs; g=np.clip(min((tc-t0)/.02,(t1-tc)/.02),0,1)
    y=s*w
    if g>0 and np.sqrt((s**2).mean())>1e-4:
        e=np.append(s[0],s[1:]-.97*s[:-1])*np.hamming(N); r=np.correlate(e,e,'full')[N-1:N+p]
        R=np.array([[r[abs(u-v)] for v in range(p)] for u in range(p)])+1e-6*r[0]*np.eye(p); al=np.linalg.solve(R,r[1:p+1]); rt=np.roots(np.r_[1,-al])
        f=np.angle(rt)*fs/2/np.pi; bw=-np.log(np.abs(rt))*fs/np.pi; new=rt.copy()
        c=[k for k in range(p) if 380<f[k]<720 and bw[k]<400]
        for k in c:
            nf=f[k]+(F1-f[k])*g; z=np.exp(-np.pi*min(bw[k],90)/fs)*np.exp(2j*np.pi*nf/fs); new[k]=z
            j=np.argmin(abs(rt-np.conj(rt[k]))); new[j]=np.conj(z)
        M=2048; W=np.exp(-1j*2*np.pi*np.arange(p+1)[:,None]*np.arange(M//2+1)/M)
        Ao=(np.poly(rt).real[:,None]*W).sum(0); An=(np.poly(new).real[:,None]*W).sum(0)
        G=np.clip(np.abs(Ao)/np.maximum(np.abs(An),1e-3),.15,6); Y=rfft(y,M)*G; y2=irfft(Y,M)[:N]; y2*=np.sqrt((y**2).sum()/max((y2**2).sum(),1e-12)); y=y2
    out[i:i+N]+=y*w; norm[i:i+N]+=w*w
out=out[:len(lo)]/np.maximum(norm[:len(lo)],1e-3); d=out-lo; tt=np.arange(len(lo))/fs+t0-.1; m=np.clip(np.minimum((tt-t0)/.01,(t1-tt)/.01),0,1); d*=m
x[a-4800:a-4800+L]+=rs(d,L)
x=np.clip(x,-1,1); W_=wave.open('B_fix.wav','wb'); W_.setnchannels(1); W_.setsampwidth(2); W_.setframerate(sr); W_.writeframes((x*32767).astype(np.int16).tobytes())
