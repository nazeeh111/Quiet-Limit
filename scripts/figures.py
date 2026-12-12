"""Optional redraw of paper graphics. The LaTeX archive includes rendered versions."""
from pathlib import Path
import csv
import os
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'build/plot-cache'))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import json

mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.spines.top':False,
                      'axes.spines.right':False,'axes.linewidth':.65,'pdf.fonttype':42,
                      'axes.labelcolor':'#152931','xtick.color':'#26373e','ytick.color':'#26373e',
                      'lines.linewidth':1.6,'legend.frameon':False,'legend.fontsize':8.3})
INK='#162c38'
T='#006e6a'
O='#b54819'
B='#345499'
P='#784b86'
def save(fig,name):
    fig.savefig(ROOT/'paper'/name,metadata={'Creator':None,'Producer':None,'CreationDate':None})
    plt.close(fig)


def layout():
    fig=plt.figure(figsize=(6.38,2.66))
    a=fig.add_axes([.03,.11,.334,.80],aspect='equal')
    b=fig.add_axes([.46,.11,.516,.80],aspect='equal')
    for ax in (a,b):
        ax.set_axis_off()
    tiles=json.loads((ROOT/'data/designs.json').read_text())['patterns']['robust']['tiles']
    colors=['#c0dbd9','#efdbcc','#c9d7eb','#ded1e5']
    for row in range(2):
        for col in range(2):
            ix=2*row+col
            n,d=tiles[ix]
            x,y=24*col,24*row
            a.add_patch(Rectangle((x,y),24,24,fc=colors[ix],ec=INK,lw=.7))
            for j in range(n):
                for k in range(n):
                    a.add_patch(Circle((x+(k+.5)*24/n,y+(j+.5)*24/n),d/2000,fc=INK,lw=0))
            a.text(x+12,50.3 if row else -2.35,f"{'ABCD'[ix]}   {n} × {n}",ha='center',
                   va='center',weight='bold',fontsize=8,color=INK)
    a.set(xlim=(-1,49),ylim=(-4.4,52.4))
    b.set(xlim=(-8,63),ylim=(-5.5,49.5))
    H=39.442
    b.add_patch(Rectangle((0,0),24,H+2,fc='#c7d4da',ec=INK,lw=.65))
    b.add_patch(Rectangle((.8,2),22.4,H,fc='white',ec=INK,lw=.5))
    for x,r in [(0,3.65),(4.35,11.65),(12.35,19.65),(20.35,24)]:
        b.add_patch(Rectangle((x,H+2),r-x,1,fc=T,lw=.35,ec=INK))
    for x in (4,12,20):
        b.add_patch(FancyArrowPatch((x,49),(x,43.1),arrowstyle='-|>',mutation_scale=8,
                                    lw=.85,color=T))
    b.text(12,H/2+2,'Air',ha='center',va='center',fontsize=9.5,color=INK)
    b.annotate('1.000 mm face',xy=(22,41.94),xytext=(31,43.7),ha='left',
               arrowprops=dict(arrowstyle='-',color=T,lw=.8),color=T,va='center',fontsize=8.2)
    b.annotate('2.000 mm back',xy=(22,1),xytext=(31,-.7),ha='left',
               arrowprops=dict(arrowstyle='-',color=INK,lw=.7),color=INK,va='center',fontsize=8.2)
    b.annotate('0.800 mm wall',xy=(23.6,31),xytext=(31,34),ha='left',
               arrowprops=dict(arrowstyle='-',color=INK,lw=.7),color=INK,va='center',fontsize=8.2)
    b.plot([24,28],[2,2],lw=.5,color=INK)
    b.plot([24,28],[H+2,H+2],lw=.5,color=INK)
    b.annotate('',xy=(27,2),xytext=(27,H+2),arrowprops=dict(arrowstyle='<->',lw=.7,color=INK))
    b.text(31,22,'39.442 mm\nclear depth',ha='left',va='center',color=INK,fontsize=8.4)
    b.text(12,-3.2,'24 mm pitch',ha='center',va='center',color=INK)
    fig.text(.196,.965,'(a)  Four-tile repeat',fontsize=9.4,ha='center',va='top',weight='bold',color=INK)
    fig.text(.688,.965,'(b)  Section through tile A',fontsize=9.4,ha='center',va='top',weight='bold',color=INK)
    save(fig,'geometry.pdf')


def responses():
    with (ROOT/'data/predictions.csv').open() as f:
        data=list(csv.DictReader(f))
    with (ROOT/'data/sensitivity.csv').open() as f:
        alt=list(csv.DictReader(f))
    fig,axes=plt.subplots(2,1,figsize=(6.38,4.5),sharex=True)
    fig.subplots_adjust(left=.096,right=.978,bottom=.117,top=.887,hspace=.58)
    def show(ax,name,variant,label,color,ls='-',field='absorption'):
        rows=[r for r in (data if field=='absorption' else alt)
              if r['design']==name and r['variant']==variant]
        ax.plot([int(r['f_hz']) for r in rows],[float(r[field]) for r in rows],
                label=label,color=color,ls=ls)
    for ax in axes:
        ax.set(xlim=(500,1000),ylabel='Absorption')
        ax.grid(axis='y',lw=.4,color='#d6dcdf')
        ax.axhline(.8,ls=(0,(3,2)),lw=.9,color=INK)
        ax.tick_params(labelsize=8)
        ax.set_xticks(range(500,1001,100))
    ax=axes[0]
    ax.set(ylim=(.775,1.01),yticks=[.80,.85,.90,.95,1.])
    show(ax,'nominal','center','Nominal',O)
    show(ax,'wide','center','Widened',B,'--')
    show(ax,'robust','center','Robust',T)
    show(ax,'reserve','center','Reserve',P,':')
    ax.text(0,1.135,'(a)  Center dimensions',transform=ax.transAxes,va='center',color=INK,weight='bold')
    ax.legend(loc='center right',bbox_to_anchor=(1.027,1.135),ncol=4,columnspacing=1.,handlelength=1.65,handletextpad=.5)
    ax=axes[1]
    ax.set(ylim=(.71,1.01),yticks=[.75,.8,.85,.90,.95,1.])
    show(ax,'wide','split','Widened',B,'--')
    show(ax,'robust','split','Robust',T)
    show(ax,'reserve','split','Reserve',P,':')
    ax.text(0,1.145,'(b)  Split errors at 80% of the limits',transform=ax.transAxes,va='center',color=INK,weight='bold')
    ax.legend(loc='center right',bbox_to_anchor=(1.027,1.145),ncol=3,columnspacing=1.,handlelength=1.65,handletextpad=.5)
    ax.annotate('0.743 at 621 Hz',xy=(621,.74344),xytext=(698,.748),
                arrowprops=dict(arrowstyle='->',lw=.7,color=B),color=B,fontsize=8,
                bbox=dict(facecolor='white',edgecolor='none',pad=1.5))
    ax.set_xlabel('Frequency (Hz)')
    save(fig,'response.pdf')


if __name__=='__main__':
    layout()
    responses()
