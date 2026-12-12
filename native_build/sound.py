from pathlib import Path
import wave
import numpy as np
p=Path(__file__).resolve().parents[1]/'native_project'/'audio'
p.mkdir(exist_ok=True)
sr=22050
def save(name,s):
    with wave.open(str(p/(name+'.wav')),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.int16(np.clip(s,-1,1)*32000).tobytes())
t=np.arange(2*sr)/sr
phase=2*np.pi*(42*t+.026*np.sin(2*np.pi*3*t)+.008*np.sin(2*np.pi*7*t))
s=sum((.65/(i**1.35))*np.sin(i*phase+.26*i) for i in range(1,13))*(.63+.05*np.cos(2*np.pi*10*t))
save('motor',s)
Path(str(p/'motor.wav')+'.import').write_text('[remap]\nimporter="wav"\ntype="AudioStreamWAV"\n\n[deps]\nsource_file="res://audio/motor.wav"\n\n[params]\nedit/loop_mode=1\nedit/loop_begin=0\nedit/loop_end=-1\n')
rng=np.random.default_rng(156)
t=np.arange(12*sr)/sr
def band(t,low,hi):
    f=np.fft.rfftfreq(len(t),1/sr)
    a=np.fft.irfft(np.fft.rfft(rng.normal(size=len(t)))*(1-np.exp(-(f/low)**2))*np.exp(-(f/hi)**2))
    return a/np.std(a)
save('wind',(.078*band(t,65,390)+.026*band(t,1500,4500))*(1+.23*np.cos(np.pi*t*.5)+.16*np.sin(np.pi*t/3)))
save('rain',.103*band(t,130,3100)+.064*band(t,3100,7000))
t=np.arange(int(sr*.32)//2*2)/sr
for name,hz in [('earth',1250),('gravel',4700),('wood',650)]:
    save(name,(band(t,50,hz)*.10+np.sin(2*np.pi*(98*t-82*t*t))*.24)*np.exp(-23*t)+band(t,800,hz+750)*.048*np.exp(-((t-.096)/.035)**2))
save('take',(.38*np.sin(2*np.pi*480*t)+.15*band(t,1100,2500))*np.exp(-54*t)+np.sin(2*np.pi*710*t)*.12*np.exp(-((t-.075)/.023)**2))
for k in ('wind','rain'):
    (p/(k+'.wav.import')).write_text((p/'motor.wav.import').read_text().replace('motor',k))
t=np.arange(sr*2)/sr
save('shot',np.tanh(band(t,100,5400)*.62+np.sin(t*2*np.pi*(162-t*218))*1.2)*np.exp(-t*17)+band(t,150,660)*.09*np.exp(-t*6))
save('distant',band(t,100,840)*.22*np.exp(-t*16))
save('thud',np.sin(t*2*np.pi*(136-t*143))*.65*np.exp(-t*19)+band(t,40,630)*.1*np.exp(-t*9))
save('snarl',np.tanh(1.63*np.sin(2*np.pi*(91*t-39*t*t+.22*np.sin(90*t)))+.52*band(t,80,1400))*(.36*np.exp(-((t-.21)/.162)**2)+.18*np.exp(-((t-.4)/.16)**2)))
save('pulse',sum(.44*np.sin(2*np.pi*61*t)*np.exp(-((t-s)/.056)**2) for s in [.14,.36,1.03,1.25]))
