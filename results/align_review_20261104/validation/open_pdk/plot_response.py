"""Plot preserved actual ngspice raw files; does not rerun or resample simulation."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from n2s.simcheck import parse_raw_ascii

p=Path(__file__).resolve().parent

def vec(directory,analysis,name):
 plot=parse_raw_ascii((directory/f'{analysis}.raw').read_text())[0]
 return [complex(v[plot['vars'].index(name)]) for v in plot['points']]

src=p/'evidence/positive/ngspice/source'; actual=p/'evidence/positive/ngspice/other'; mutation=p/'evidence/width/ngspice/other'
fig,axes=plt.subplots(1,3,figsize=(14,3.8),layout='constrained')
ax=axes[0]
ax.bar(['source','saved native','W=2 mutation'],[vec(d,'op','v(vout)')[0].real for d in (src,actual,mutation)],color=['#2b6cb0','#ed8936','#c53030'])
ax.set(ylabel='Output voltage (V)',title='Operating point at Vin=0.9 V')
ax.tick_params(axis='x',labelrotation=20)
ax=axes[1]
for d,label,style in ((src,'source','-'),(actual,'saved native','--'),(mutation,'W=2 mutation',':')):
 ax.loglog([v.real for v in vec(d,'ac','frequency')],[abs(v) for v in vec(d,'ac','v(vout)')],style,label=label)
ax.set(xlabel='Frequency (Hz)',ylabel='|Vout/Vin|',title='AC, input amplitude 1 V');ax.legend(fontsize=8)
ax=axes[2]
for d,label,style in ((src,'source output','-'),(actual,'saved native output','--')):
 ax.plot([v.real*1e9 for v in vec(d,'tran','time')],[v.real for v in vec(d,'tran','v(vout)')],style,label=label)
ax.plot([v.real*1e9 for v in vec(src,'tran','time')],[v.real for v in vec(src,'tran','v(vin)')],':',label='input',alpha=.7)
ax.set(xlabel='Time (ns)',ylabel='Voltage (V)',title='Transient, 10 fF external load');ax.legend(fontsize=8)
for ax in axes: ax.grid(alpha=.2)
fig.suptitle('Actual saved SKY130 inverter — TT, 27°C, 1.8 V; synthetic fixture')
fig.savefig(p/'response.png',dpi=180)
