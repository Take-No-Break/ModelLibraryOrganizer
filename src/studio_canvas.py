"""Canvas rendering of ComfyUI geometry. Never render prompts or loaded media."""
import math
import re
import tkinter as tk
from tkinter import font
from i18n import tr

PAL={'MODEL':'#bfa4fa','CLIP':'#f2cf69','LATENT':'#f5a2da','CONDITIONING':'#ffb05f','VAE':'#f07c7e','IMAGE':'#66baf7','STRING':'#65d4ab'}

def coords(v,defaults):
    if isinstance(v,dict):v=[v.get(str(i),k) for i,k in enumerate(defaults)]
    try:
        p=[float(v[i]) for i in range(len(defaults))]
        if all(math.isfinite(x) and abs(x)<1e7 for x in p):return p
    except (IndexError,ValueError,TypeError,OverflowError):pass
    return defaults

def tint(t):
    for keys,color in [(('lora','checkpoint','unet','loader'),'#a994ff'),(('save','preview','decode','showtext'),'#67bdf1'),
                       (('sampl','latent','scheduler'),'#efa85f'),(('negative',),'#f48385'),(('note','label'),'#9aa7b9')]:
        if any(k in t.lower() for k in keys):return color
    return '#52cba8'

def link_fields(row):
    if isinstance(row,dict):return [row.get(k) for k in ('id','origin_id','origin_slot','target_id','target_slot','type')]
    return row[:6]

def clean_title(n):
    name=str(n.get('title') or n['type']).replace('\n',' ').strip()
    return name[:100] if len(name)<100 else n['type']

class Graph(tk.Canvas):
    def __init__(self,parent,detail):
        super().__init__(parent,bg='#111a27',highlightthickness=0,width=380,height=220,cursor='hand2')
        self.detail=detail
        self.data={};self.box={};self.edges=[];self.groups=[];self.active=None
        self.scale=1;self.tx=self.ty=0;self.fitted=True;self.timer=None;self.fonts={}
        self.inline=None;self.inline_node=None
        self.editable=lambda node:False
        self.select_node=lambda node:None
        self.bind('<Configure>',lambda e:self.fit() if self.fitted else self.schedule())
        self.bind('<Button-1>',self.down)
        self.bind('<B1-Motion>',self.drag)
        self.bind('<ButtonRelease-1>',self.release)
        self.bind('<MouseWheel>',lambda e:self.zoom(1.2 if e.delta>0 else 1/1.2,e.x,e.y))
        self.bind('<Double-Button-1>',self.focus_node)
        self.bind('<Destroy>',self.cancel_paint,add='+')

    def cancel_paint(self,event=None):
        if self.timer is not None:
            self._root().after_cancel(self.timer)
            self.timer=None

    def show(self,graph):
        self.clear_inline()
        self.data={str(n['id']):n for n in graph.get('nodes',[])}
        self.box={};self.edges=[];self.groups=[];self.active=None
        for i,(k,n) in enumerate(self.data.items()):
            x,y=coords(n.get('pos'),[(i%5)*345,(i//5)*200])
            w,h=coords(n.get('size'),[296,116])
            if (n.get('flags') or {}).get('collapsed'):w,h=205,6
            self.box[k]=(x,y-28,max(32,w),max(34,h+28))
        for row in graph.get('links') or []:
            if not isinstance(row,(dict,list)) or len(row)<5:continue
            a=link_fields(row)
            if str(a[1]) in self.box and str(a[3]) in self.box:
                self.edges.append((str(a[1]),str(a[3]),str(a[5] if len(a)>5 else '*')))
        for group in graph.get('groups') or []:
            if isinstance(group,dict):self.groups.append((coords(group.get('bounding'),[0,0,0,0]),str(group.get('title',''))))
        self.fit()

    def clear_inline(self):
        if self.inline is not None:
            self.inline.destroy()
            self.inline=None
        self.inline_node=None

    def set_inline(self,node,frame):
        self.clear_inline()
        self.inline_node=node
        self.inline=frame
        self.schedule()

    def fit(self):
        self.fitted=True
        bounds=list(self.box.values())+[b for b,t in self.groups if b[2]>0 and b[3]>0]
        if bounds:
            lo=[min(b[i] for b in bounds) for i in (0,1)]
            hi=[max(b[i]+b[i+2] for b in bounds) for i in (0,1)]
            w=max(self.winfo_width(),100);h=max(self.winfo_height(),80)
            self.scale=min((w-50)/max(1,hi[0]-lo[0]),(h-56)/max(1,hi[1]-lo[1]),1.6)
            self.tx=(w-(lo[0]+hi[0])*self.scale)/2;self.ty=(h-(lo[1]+hi[1])*self.scale)/2
        self.schedule()

    def schedule(self):
        if self.timer is None:self.timer=self._root().after_idle(self.paint)

    def zoom(self,factor,x=None,y=None):
        if x is None:x=self.winfo_width()/2;y=self.winfo_height()/2
        s=max(.001,min(4,self.scale*factor));k=s/self.scale
        self.tx=x+(self.tx-x)*k;self.ty=y+(self.ty-y)*k
        self.scale=s;self.fitted=False;self.schedule()
        return 'break'

    def down(self,e):
        self.origin=(e.x,e.y,self.tx,self.ty)

    def drag(self,e):
        if not hasattr(self,'origin'):return
        x,y,a,b=self.origin;self.tx=a+e.x-x;self.ty=b+e.y-y
        self.fitted=False;self.schedule()

    def hit(self,e):
        for k,(x,y,w,h) in reversed(self.box.items()):
            if x<=(e.x-self.tx)/self.scale<=x+w and y<=(e.y-self.ty)/self.scale<=y+h:return k

    def release(self,e):
        if not hasattr(self,'origin') or abs(e.x-self.origin[0])+abs(e.y-self.origin[1])>5:return
        self.active=self.hit(e)
        if self.active:
            n=self.data[self.active]
            left=[self.data[a]['type'] for a,b,t in self.edges if b==self.active]
            right=[self.data[b]['type'] for a,b,t in self.edges if a==self.active]
            self.detail.set(f"#{self.active}  {clean_title(n)} / {n['type']}   {tr('入力')}  {', '.join(dict.fromkeys(left)) or '—'}   {tr('出力')}  {', '.join(dict.fromkeys(right)) or '—'}")
        else:self.detail.set('ノードを選ぶと、接続元と接続先が表示されます。')
        self.select_node(self.active)
        self.schedule()

    def focus_node(self,e):
        k=self.hit(e)
        if not k:self.fit();return
        self.active=k
        x,y,w,h=self.box[k];self.scale=min(1.4,self.winfo_width()/(w*1.8),self.winfo_height()/(h*1.5))
        self.tx=self.winfo_width()/2-(x+w/2)*self.scale;self.ty=self.winfo_height()/2-(y+h/2)*self.scale
        self.fitted=False;self.schedule()

    def focus_editor(self,node,scale):
        x,y,w,h=self.box[node]
        self.scale=scale
        self.tx=max(14,(self.winfo_width()-w*scale)/2)-x*scale
        self.ty=max(10,min(45,(self.winfo_height()-h*scale)/2))-y*scale
        self.fitted=False
        self.schedule()

    def label(self,x,y,w,text,color,size,bold=False):
        if w<19:return
        pixels=round(size*max(1,self.winfo_fpixels('1i')/96))
        key=(pixels,bold)
        if key not in self.fonts:self.fonts[key]=font.Font(self,family='Yu Gothic UI',size=-pixels,weight='bold' if bold else 'normal')
        f=self.fonts[key]
        if f.measure(text)>w:
            lo=0;hi=len(text)
            while hi-lo>1:
                mid=(lo+hi)//2
                if f.measure(text[:mid]+'…')<=w:lo=mid
                else:hi=mid
            text=text[:lo]+'…'
        self.create_text(x,y,text=text,font=f,fill=color,anchor='w')

    def paint(self):
        self.timer=None;self.delete('all')
        s=self.scale;W=self.winfo_width();H=self.winfo_height()
        dpi=max(1,self.winfo_fpixels('1i')/96)
        def pos(b):
            x,y,w,h=b
            return self.tx+x*s,self.ty+y*s,w*s,h*s
        for i in range(int(self.tx%32),W,32):self.create_line(i,0,i,H,fill='#182433')
        for j in range(int(self.ty%32),H,32):self.create_line(0,j,W,j,fill='#182433')
        for b,name in self.groups:
            x,y,w,h=pos(b)
            self.create_rectangle(x,y,x+w,y+h,fill='#182839',outline='#354d64')
            if h>25 and w>60:self.label(x+6,y+min(12,18*s),w-14,name,'#93b8d3',max(9,min(15,int(20*s))),True)
        boxes={k:pos(b) for k,b in self.box.items()}
        connected=set()
        for a,b,t in self.edges:
            x,y,w,h=boxes[a];x+=w;y+=min(h*.5,50*s)
            u,v,_,h=boxes[b];v+=min(h*.5,50*s)
            bright=not self.active or self.active in (a,b)
            if self.active in (a,b):connected.update((a,b))
            bend=min(180,max(14,abs(u-x)*.45))
            self.create_line(x,y,x+bend,y,u-bend,v,u,v,smooth='raw',splinesteps=18,
                             fill=PAL.get(t,'#90aabc') if bright else '#35495b',width=2 if self.active and bright else 1.25)
        for k,(x,y,w,h) in boxes.items():
            if x>W or y>H or x+w<0 or y+h<0:continue
            n=self.data[k];color=tint(n['type'])
            if self.active and k not in connected:color='#677e92'
            title=clean_title(n);muted=n.get('mode') in (2,4)
            self.create_rectangle(x,y,x+w,y+h,fill='#213040' if not muted else '#1b2431',outline='#ffffff' if k==self.active else color,width=2 if k in connected else 1)
            if w<36 or h<15:
                self.create_line(x,y,x+w,y,fill=color,width=2);continue
            top=min(h,max(26*dpi,min(42*dpi,32*s)))
            line=18*dpi
            self.create_rectangle(x+1,y+1,x+w-1,y+top-1,fill='#304457',outline='')
            self.create_rectangle(x,y,x+3,y+top,fill=color,outline='')
            self.label(x+7,y+top/2,w-13,title,'#eff7ff',max(14,min(24,int(19*s))),True)
            if h>top+20*dpi and w>72:self.label(x+7,y+top+line*.65,w-14,('OFF  ' if muted else '')+n['type'],'#c2d9eb',max(13,min(20,int(15*s))))
            body=top+line*1.5
            if self.inline is not None and k==self.inline_node:
                width=self.inline.winfo_reqwidth()
                if w>=width+16 and h>=body+6+self.inline.winfo_reqheight():
                    self.create_window(x+8,y+body,anchor='nw',window=self.inline,
                                       width=int(min(w-16,max(380,width))),tags=('inline',))
                elif w>110 and h>body+line:
                    self.label(x+8,y+body+line/2,w-16,tr('拡大すると入力欄を表示'),'#c8ebdb',13)
            elif self.editable(n) and w>105 and h>body+line:
                self.label(x+8,y+body+line/2,w-16,tr('クリックで編集'),'#a5e2c7',13)
            elif h>body+line and w>100:
                names=[str(a.get('name','')) for a in n.get('inputs',[]) if isinstance(a,dict) and a.get('link') is not None]
                for i,v in enumerate(names[:min(6,int((h-body)/line))]):
                    self.label(x+8,y+body+(i+.5)*line,w-16,'·  '+v,'#a5bfd2',12)
        self.tag_raise('inline')
        self.create_rectangle(6,H-25,75,H-5,fill='#111a27',outline='')
        self.label(12,H-15,60,f'{s:.0%}','#b4cadb',11)
