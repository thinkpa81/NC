"""Render the EU distance-order residual path and the Oklahoma pair from archived display data."""
import argparse, csv, io
from pathlib import Path
from zipfile import ZipFile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib import rcParams
rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.labelcolor':'#1e293b','xtick.color':'#334155','ytick.color':'#334155','axes.edgecolor':'#64748b'})
def write(path,rows):
    with path.open('w',newline='',encoding='utf-8') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def save(fig,dst,n):
    for ext in ['pdf','png']:
        fig.savefig(dst/(n+'.'+ext),dpi=270,bbox_inches='tight',pad_inches=.07)
    plt.close(fig)
def run(src,dst):
    dst.mkdir(parents=True,exist_ok=True)
    with ZipFile(src) as z:
        lines=lambda n:list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig'))))
        if 'Supplementary_Figure_5.csv' in z.namelist():
            eu=lines('Figure_3.csv')
            selective=lines('Supplementary_Figure_5.csv')
            for row in selective: row['panel']={'a':'b','b':'c','c':'d'}[row['panel']]
            us=lines('Supplementary_Figure_6.csv')
        else:
            eu=[{k:r[k] for k in ('checked','observed_remaining','max_remaining','min_remaining','source','target')} for r in lines('Figure_1.csv') if r['panel']=='a']
            selective=[r for r in lines('Figure_1.csv') if r['panel'] in ('b','c','d')]
            us=[{k:r[k] for k in ('county','early','late','late_label')} for r in lines('Figure_3.csv') if r['panel']=='b']
    assert len(eu)==237 and len(us)==2 and any('McIntosh' in r['county'] for r in us)
    write(dst/'Figure_3.csv',eu);write(dst/'Supplementary_Figure_6.csv',us)
    fig,ax=plt.subplots(figsize=(5.85,2.85))
    x=[int(r['checked']) for r in eu]
    blue='#115A7A'; orange='#BD4C16'
    ax.step(x,[int(r['max_remaining']) for r in eu],where='post',color=blue,lw=2.0,label='Largest number compatible with the records')
    ax.step(x,[int(r['observed_remaining']) for r in eu],where='post',color=orange,lw=2.0,ls='--',label='Actual discrepancies among unopened files')
    ax.scatter([23,219],[103,0],s=21,c=blue,zorder=4);ax.scatter([23],[0],s=21,c=orange,zorder=4)
    ax.annotate('103 still possible',(23,103),(41,119),arrowprops={'arrowstyle':'-','color':blue},color=blue)
    ax.annotate('Last discovery (23)',(23,0),(31,23),arrowprops={'arrowstyle':'-','color':orange},color=orange)
    ax.annotate('Agreement certain (219)',(219,0),(146,23),arrowprops={'arrowstyle':'-','color':blue},color=blue)
    ax.set(xlim=(-1,237),ylim=(-4,138),xlabel='Regional records opened',ylabel='Discrepancies remaining',xticks=[0,50,100,150,200,236],yticks=[0,30,60,90,120])
    ax.grid(axis='y',alpha=.17);ax.legend(loc='upper right',bbox_to_anchor=(1,.99),fontsize=7.2,frameon=False)
    fig.tight_layout();save(fig,dst,'Figure_3')
    # Panels a/b/c retain the selective checks, between-summary difference and cost model.
    from fractions import Fraction
    for r in selective:r['panel']={'b':'a','c':'b','d':'c'}[r['panel']]
    write(dst/'Supplementary_Figure_5.csv',selective)
    fig,axs=plt.subplots(1,3,figsize=(9.0,3.3),gridspec_kw={'width_ratios':[1.25,1.05,1.15]})
    ax=axs[0]; controls=['neither','gdp','counts','both']; ypos=[3,2,1,0]
    for j,(target,col,name) in enumerate([('2019',blue,'Issued'),('2026',orange,'Later')]):
        rows=[r for r in selective if r['panel']=='a' and r['target']==target]
        vals=[float(next(r['value'] for r in rows if r['control']==c)) for c in controls]
        ax.plot(vals,[y+.10-j*.20 for y in ypos],'o' if j==0 else 's',color=col,ms=5,label=name)
    ax.set(yticks=ypos,yticklabels=['Neither','GDP','Counts','Both'],xlabel='Direct checks',xlim=(125,245),ylim=(-.5,3.5));ax.legend(fontsize=7.4,loc='upper left');ax.set_title('a   Selective inspection',loc='left',fontsize=9)
    ax=axs[1]
    for j,r in enumerate([r for r in selective if r['panel']=='b']):
        ax.plot([float(r['saved_min']),float(r['saved_max'])],[j,j],lw=2,color='#93a8b3');ax.plot([float(r['value'])],[j],'o',color=blue)
    ax.set(ylim=(-.55,1.55),yticks=[0,1],yticklabels=['Later','Issued'],xlabel='Direct checks saved',xlim=(-2,150));ax.set_title('b   Savings across orders',loc='left',fontsize=9)
    ax=axs[2]
    for frame,col,ls,label in [('full',blue,'-','Full'),('other_countries',orange,'--','Without Croatia')]:
        rows=[r for r in selective if r['panel']=='c' and r['source']=='2026' and r['frame']==frame]
        ax.plot([float(Fraction(r['cost_ratio_exact'])) for r in rows],[float(r['lower_saving_exact']) for r in rows],lw=2,color=col,ls=ls,label=label)
    ax.axhline(0,color='gray',lw=.6);ax.set(xlabel='Maximum / minimum file cost',ylabel='Lower cost saving',yticks=[-3,-2,-1,0,1],xticks=[1,4/3,2],xticklabels=['1','4/3','2']);ax.legend(fontsize=7,loc='upper right');ax.set_title('c   Hypothetical cost bound',loc='left',fontsize=9)
    fig.tight_layout(w_pad=1.5);save(fig,dst,'Supplementary_Figure_5')
    fig,ax=plt.subplots(figsize=(5.7,2.9))
    ax.axhline(7.03,ls='--',lw=1.1,color='#606974',label='FY2022 cutoff (7.03%)')
    for i,r in enumerate(us):
        ys=[float(r['early']),float(r['late'])];color=[blue,orange][i]
        ax.plot([0,1],ys,marker=['o','s'][i],color=color,lw=1.8,label=r['county'])
        for k,y in enumerate(ys):
            ax.annotate(f'{y:.2f}',(k,y),xytext=(-7 if k==0 else 7,4 if y>7.03 else -9),textcoords='offset points',ha='right' if k==0 else 'left',fontsize=8,color=color)
    ax.set(xlim=(-.14,1.14),ylim=(6.84,8.12),xticks=[0,1],xticklabels=['April 2021','May 2026'],ylabel='Pooled county unemployment (%)');ax.legend(loc='upper right',fontsize=7.4,frameon=False)
    ax.yaxis.set_major_locator(MultipleLocator(.25));ax.grid(axis='y',alpha=.13)
    fig.tight_layout();save(fig,dst,'Supplementary_Figure_6')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source_data',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args();run(a.source_data,a.output)
