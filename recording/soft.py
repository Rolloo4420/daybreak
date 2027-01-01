# joins one voice's lines into a passage with the softer finish: no clipping, no rough slowing, tamed s-sounds, light room
import sys,subprocess,glob,os,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,oaconvolve,resample_poly
IDS='f9c67233 30f30b3c 7b5bc851 1a6ec3ed d556ebb8 b29ac356 bd2d1e1c'.split();GAP=[1.6,2.6,2.8,2.2,3.4,3.2,1.5];SR=48000
S=lambda *a,**k:butter(*a,fs=SR,output='sos',**k)
rng=np.random.default_rng(1);n=int(1.6*SR);ir=sosfilt(S(2,[200,3000],btype='bandpass'),rng.standard_normal(n)*np.exp(-6.9*np.arange(n)/SR/1.6));ir/=np.sqrt((ir**2).sum())
def rb(x,t):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'rubberband=tempo={t}:transients=smooth:formant=preserved:pitchq=quality:window=long','-f','f32le','-'],input=x.astype('f4').tobytes(),capture_output=True,check=True).stdout,'f4').astype('f8') if t!=1 else x
def finish(x,t=1.,ess=1.):
    i=np.where(abs(x)>.015*abs(x).max())[0];x=x[max(0,i[0]-1800):i[-1]+7000].copy();k=960;x[:k]*=np.linspace(0,1,k);x[-6000:]*=np.linspace(1,0,6000)**1.5
    x=rb(x,t);x=np.concatenate([x,np.zeros(int(.9*SR))])
    x=sosfilt(S(2,55,btype='highpass'),x);x=x+.32*sosfilt(S(1,240),x)
    from scipy.signal import welch
    f,P=welch(x,SR,nperseg=4096);b=lambda a,c:P[(f>=a)&(f<c)].sum();up=min(5,max(0,-24-10*np.log10(b(2000,5000)/b(100,1000))))
    x=x+(10**(up/20)-1)*sosfilt(S(1,[1800,5500],btype='bandpass'),x)   # a very dark voice gets some clarity back
    lo=sosfilt(S(1,4200),x);hi=x-lo                      # everything above ~4 kHz
    env=np.sqrt(sosfilt(S(1,40),hi**2).clip(1e-12));body=np.sqrt((lo[abs(lo)>.02*abs(lo).max()]**2).mean())
    g=np.minimum(1,(.16*body/env))**.75                   # the louder the hiss, the more it is turned down
    x=lo+hi*g*(.75 if ess else 1)
    x=x+.09*oaconvolve(x,ir)[:len(x)]
    l=abs(x)>.02*abs(x).max();x*=10**(-16.8/20)/np.sqrt((x[l]**2).mean());p=abs(x).max();return x*min(1,.89/p)
if __name__=='__main__':
    os.makedirs('mix',exist_ok=True)
    v,out,t=sys.argv[1],sys.argv[2],float(sys.argv[3]);o=[np.zeros(int(.4*SR))]
    pick=dict(a.split('=') for a in sys.argv[4:])         # id=seed for a better take
    for i,gp in zip(IDS,GAP):
        x,sr=sf.read(f's/{v}_{i}_{pick.get(i,1)}.wav');assert sr==SR
        o+=[finish(x,t),np.zeros(int(max(.1,gp-.6)*SR))]
    x=np.concatenate(o);sf.write(f'mix/{out}.wav',x,SR);print(out,round(len(x)/SR,1),'peak',round(abs(x).max(),2))
