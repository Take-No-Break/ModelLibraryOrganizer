"""Native workflow catalog in Model Library Organizer."""
import os
import threading
from collections import Counter
import tkinter as tk
from pathlib import Path
from queue import Queue, Empty
from i18n import LocalizedToplevel, StatusVar, filedialog, messagebox, ttk, tr
import studio_labels
from core import read_json,atomic_json
from comfy_client import ComfyClient
from studio import RECIPES,author,caption_graph,catalog,describe,example,read_graph
from studio_canvas import Graph
from studio_dependencies import requirements_text, workflow_requirements
from studio_settings import StudioSettings, show_settings
from responsive_controls import ControlFlow

def perform(parent,fn):
    try:return fn()
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,OverflowError) as e:
        messagebox.showerror('画像生成',str(e)[:1500],parent=parent)

def background(parent,fn,done,failed):
    result=Queue()
    root=parent._root()
    def run():
        try:result.put((True,fn()))
        except Exception as exc:result.put((False,str(exc)[:700]))
    def poll():
        if not parent.winfo_exists():return
        try:ok,data=result.get_nowait()
        except Empty:root.after(200,poll);return
        perform(parent,lambda:(done if ok else failed)(data))
    threading.Thread(target=run,daemon=True).start()
    root.after(200,poll)

def export(parent,data,name,label='ComfyUI ワークフロー JSON'):
    path=filedialog.asksaveasfilename(parent=parent,initialfile=name,defaultextension='.json',
                                      filetypes=[(tr(label),'*.json')])
    if path:atomic_json(path,data)

class Studio:
    def __init__(self,app):
        self.app=app
        self.page=page=ttk.Frame(app.tabs,padding=10)
        app.tabs.insert(3,page,text=tr('画像生成'))
        app.pages['studio']=app.page_hosts['studio']=page
        self.config=StudioSettings(app.engine.data)
        self.imports=set()
        self.drafts=set()
        self.loaded=False
        self.records={};self.key=None;self.computed={};self.windows={}
        self.saved_fields={}
        self.filter=tk.StringVar();self.detail=StatusVar()
        self.status=tk.StringVar();self.errors=[]
        self.active_queues=[]
        self.run_status=StatusVar(value='生成キューは空です。')
        self.pinned=None
        style=ttk.Style()
        style.configure('Studio.TButton',foreground='white',background='#15685c',padding=(13,7))
        style.map('Studio.TButton',background=[('active','#1e8274'),('disabled','#697882')])
        style.configure('Studio.Treeview',rowheight=30,font=('Yu Gothic UI',10))
        bar=ttk.Frame(page);bar.pack(fill='x',pady=(0,9))
        ttk.Label(bar,text='ワークフロー',font=('Yu Gothic UI',15,'bold')).pack(side='left')
        ttk.Button(bar,text='生成キュー',command=lambda:app.select_page(app.pages['generation_workflow'])).pack(side='right',padx=4)
        ttk.Button(bar,text='生成計画 JSON を開く…',command=self.reopen).pack(side='right')
        ttk.Label(bar,textvariable=self.status).pack(side='left',padx=14)
        monitor=ttk.Frame(page);monitor.pack(fill='x',pady=(0,6))
        ttk.Button(monitor,text='生成状況…',command=self.show_runs).pack(side='right')
        from ai_help_ui import add_ai_help
        add_ai_help(monitor,'Workflow Studio / Image Generation')
        ttk.Label(monitor,textvariable=self.run_status).pack(side='left',fill='x',expand=True)
        split=ttk.Panedwindow(page,orient='horizontal');split.pack(fill='both',expand=True)
        left=ttk.Frame(split,width=310);right=ttk.Frame(split,padding=(10,0,0,0))
        split.add(left,weight=0);split.add(right,weight=1)
        tools=ttk.Frame(left);tools.pack(fill='x',pady=(0,6))
        ttk.Label(tools,text='検索').pack(side='left')
        ttk.Entry(tools,textvariable=self.filter,width=16).pack(side='left',fill='x',expand=True,padx=6)
        ttk.Button(tools,text='更新',width=5,command=self.reload).pack(side='right')
        foot=ttk.Frame(left);foot.pack(side='bottom',fill='x',pady=5)
        ttk.Button(foot,text='Studio の設定',command=lambda:show_settings(self)).pack(side='left')
        ttk.Button(foot,text='JSON を開く…',command=self.open_graph).pack(side='left',padx=4)
        create=ttk.Button(left,text='ワークフローを作成…',command=self.recipe_menu)
        create.pack(side='bottom',fill='x',pady=(0,2))
        self.create=create
        self.tree=t=ttk.Treeview(left,show='tree',selectmode='browse',style='Studio.Treeview',height=8)
        t.column('#0',minwidth=222,width=306,stretch=True)
        scroll=ttk.Scrollbar(left,command=t.yview);scroll.pack(side='right',fill='y')
        t.configure(yscrollcommand=scroll.set);t.pack(fill='both',expand=True)
        t.tag_configure('heading',font=('Yu Gothic UI',10,'bold'))
        self.title=ttk.Label(right,font=('Yu Gothic UI',14,'bold'),anchor='w',width=1)
        self.title.pack(fill='x')
        self.summary=ttk.Label(right,width=1,anchor='w',wraplength=850);self.summary.pack(fill='x',pady=(2,6))
        self.info=ttk.Label(right,width=1,anchor='w');self.info.pack(fill='x',pady=(0,6))
        work=ControlFlow(right);work.pack(fill='x',pady=(0,7))
        self.configure=ttk.Button(work,style='Studio.TButton',command=self.action)
        self.configure.pack(side='left')
        self.copy=ttk.Button(work,text='ComfyUI ワークフロー JSON を保存…',command=lambda:perform(page,self.save));self.copy.pack(side='left',padx=5)
        self.check=ttk.Button(work,text='必要なノードとモデル…',command=lambda:perform(page,self.verify));self.check.pack(side='left')
        self.pin=ttk.Button(work,text='左右で比較',command=self.toggle_pin);self.pin.pack(side='left',padx=4)
        for label,cmd in [('全体表示',lambda:self.graph.fit()),('＋',lambda:self.graph.zoom(1.3)),('−',lambda:self.graph.zoom(1/1.3))]:
            ttk.Button(work,text=label,command=cmd).pack(side='right',padx=1)
        self.detail_label=ttk.Label(right,textvariable=self.detail,anchor='nw',width=1,wraplength=850)
        self.detail_label.pack(side='bottom',fill='x',pady=(5,0))
        self.legend=ttk.Label(right,text='ホイールで拡大  ·  ドラッグで移動  ·  ダブルクリックで注目    ｜    紫  モデル      緑  テキスト      橙  生成      青  出力',width=1)
        self.legend.pack(side='bottom',fill='x',pady=(5,0))
        actions=ControlFlow(right);actions.pack(side='bottom',fill='x',pady=(5,0))
        self.edit_selection=ttk.Button(actions,text='設定を編集…',command=self.edit_preview)
        self.edit_selection.pack(side='left')
        self.save_generation=ttk.Button(actions,text='MLO 生成計画 JSON を保存…',command=lambda:self.editor_action('save_plan'))
        self.save_generation.pack(side='left',padx=5)
        self.play=ttk.Button(actions,text='▶ 生成開始',command=lambda:self.editor_action('start_generation'))
        self.play.pack(side='left')
        self.views=ttk.Frame(right);self.views.pack(fill='both',expand=True)
        self.views.rowconfigure(0,weight=1)
        self.views.columnconfigure(1,weight=1,uniform='view')
        self.panel=ttk.Frame(self.views);self.panel.grid(row=0,column=1,sticky='nsew')
        self.caption=ttk.Label(self.panel,width=1)
        self.graph=Graph(self.panel,self.detail);self.graph.pack(fill='both',expand=True)
        self.graph.editable=self.can_edit_node
        self.graph.select_node=self.select_preview_node
        self.graph.bind('<Double-Button-1>',self.edit_node,add='+')
        right.bind('<Configure>',self.wrap)
        t.bind('<<TreeviewSelect>>',self.pick)
        t.bind('<Double-1>',lambda e:self.action() if t.identify_row(e.y) in self.records else None)
        self.filter.trace_add('write',lambda *_:self.populate())
        app.tabs.bind('<<NotebookTabChanged>>',self.on_tab,add='+')
        page.bind('<Map>',self.on_tab,add='+')

    def wrap(self,event):
        for obj in (self.detail_label,self.summary,self.title):
            obj.configure(wraplength=max(160,event.width-20))

    def on_tab(self,event=None):
        if self.page.winfo_ismapped() and not self.loaded:self.reload()

    def settings_changed(self):
        for key, editor in list(self.windows.items()):
            if editor.win.winfo_exists():
                editor.update_paths()
        self.reload()

    def open_graph(self):
        def choose():
            name=filedialog.askopenfilename(parent=self.page,initialdir=self.config.get('workflow_root') or None,
                                             filetypes=[('ComfyUI JSON','*.json')])
            if not name:return
            path=Path(name).resolve()
            if not read_graph(path):raise ValueError('ComfyUI のワークフロー JSON または API JSON を選択してください。')
            self.imports.add(path)
            self.key=str(path)
            self.filter.set('')
            self.reload()
        perform(self.page,choose)

    def recipe_menu(self):
        menu=tk.Menu(self.create,tearoff=False)
        for key,(title,_) in RECIPES.items():
            menu.add_command(label=tr(title),command=lambda k=key:self.new_draft(k))
        menu.tk_popup(self.create.winfo_rootx(),self.create.winfo_rooty()+self.create.winfo_height())

    def new_draft(self,key):
        self.drafts.add(key)
        self.key=key
        self.filter.set('')
        self.reload()
        self.action()

    def reload(self):
        self.loaded=True
        found,self.errors=catalog(self.config.get('workflow_root'))
        known={path.resolve() for _,path,_ in found}
        for path in sorted(self.imports-known):
            try:
                graph=read_graph(path)
                if graph:found.append(('Workflows',path,graph))
            except (OSError,ValueError,TypeError,RecursionError) as error:
                self.errors.append(f'{path.name} · {error}')
        previous=self.records
        self.records={k:(tr('作成中'),tr(t),None,caption_graph('PixAI') if k=='folder' else example(k),tr(desc))
                      for k,(t,desc) in RECIPES.items() if k in self.drafts}
        for section,path,g in found:
            path=path.resolve()
            kind,desc=describe(g)
            key=str(path)
            self.records[key]=(tr('ワークフロー') if section=='Workflows' else section,path.stem,path,g,tr(desc))
            if key in previous and previous[key][3]!=g:
                self.saved_fields.pop(key,None)
        self.saved_fields={key: editor for key,editor in self.saved_fields.items() if key in self.records}
        status=tr('保存済みワークフロー {count} 件').format(count=len(found))
        if self.errors:status+=' · '+tr('読み込めなかった JSON {count} 件').format(count=len(self.errors))
        self.status.set(status)
        self.populate()

    def populate(self):
        t=self.tree;old=self.key
        t.delete(*t.get_children())
        self.key=None
        q=self.filter.get().strip().casefold();heads={};keys=[]
        for k,(section,title,path,g,desc) in self.records.items():
            if q and q not in ' '.join([section,title,desc,describe(g)[0],*[n['type'] for n in g['nodes']]]).casefold():continue
            if section not in heads:heads[section]=t.insert('','end',text=section,open=True,tags=('heading',))
            t.insert(heads[section],'end',iid=k,text=title);keys.append(k)
        if keys:
            key=old if old in keys else keys[0];t.selection_set(key);t.see(key);self.pick()
        else:
            self.title.configure(text=tr('一致するワークフローがありません' if self.records else 'ワークフローはまだありません。'))
            self.summary.configure(text='' if self.records else tr('Studio の設定でフォルダーを指定するか、ComfyUI の JSON を開いてください。'))
            self.info.configure(text='');self.graph.show({});self.detail.set('\n'.join(self.errors[:3]))
            for button in (self.copy,self.configure,self.check,self.edit_selection,self.save_generation,self.play):button.configure(state='disabled')

    def pick(self,event=None):
        selected=self.tree.selection()
        if not selected or selected[0] not in self.records or self.key==selected[0]:return
        self.key=selected[0];self.display()

    def display(self):
        k=self.key
        section,title,path,g,desc=self.records[k]
        self.current=self.computed.get(k,g)
        graph=self.current;is_example=k in RECIPES and k!='folder' and k not in self.computed
        label='構成例' if is_example else ('設定済み' if k in self.computed else 'テンプレート' if not path else 'API 自動配置' if g.get('api') else describe(g)[0])
        self.title.configure(text=title)
        self.summary.configure(text=desc)
        self.info.configure(text=f"{tr(label)}  ·  "+tr('{nodes} ノード / {links} 接続').format(nodes=len(graph['nodes']),links=len(graph.get('links') or []))
                            +'  ·  '+tr('作成者')+'  '+(author(graph) or tr('記載なし') if path else 'MLO Studio'))
        editable=k in RECIPES or bool(self.saved_editor().nodes)
        label='解析・生成の設定' if k=='folder' else '比較条件を設定' if k in RECIPES else '画像解析の設定' if editable else '保存場所を開く'
        self.configure.configure(text=tr(label),state='normal')
        self.copy.configure(state='disabled' if is_example else 'normal')
        self.copy.configure(text=tr('ComfyUI API JSON のコピーを保存…' if graph.get('api') else
                                    '解析用 ComfyUI ワークフロー JSON を保存…' if k=='folder' else
                                    'ComfyUI ワークフロー JSON を保存…'))
        self.check.configure(state='normal')
        self.edit_selection.configure(state='normal' if editable else 'disabled')
        for button in (self.save_generation,self.play):
            button.configure(state='normal' if k in RECIPES else 'disabled')
        self.graph.show(graph)
        self.detail.set(str(path) if path else '設定を編集し、プレビューを更新できます。準備ができたら「生成開始」でキューに送ります。')

        if self.pinned:self.delta()

    def toggle_pin(self):
        if self.pinned:
            self.pinned=None
            self.fixed.destroy()
            self.views.columnconfigure(0,weight=0,uniform='')
            self.caption.pack_forget()
            self.pin.configure(text=tr('左右で比較'))
            if self.key:self.display()
            return
        if not self.key:return
        self.pinned=self.current
        self.fixed=ttk.Frame(self.views)
        self.views.columnconfigure(0,weight=1,uniform='view')
        self.fixed.grid(row=0,column=0,sticky='nsew',padx=(0,4))
        ttk.Label(self.fixed,text='A   /   '+self.records[self.key][1],width=1).pack(fill='x',pady=3)
        self.reference=Graph(self.fixed,self.detail)
        self.reference.pack(fill='both',expand=True);self.reference.show(self.pinned)
        self.caption.pack(before=self.graph,fill='x',pady=3)
        self.pin.configure(text=tr('比較を終了'))
        self.graph.fit();self.delta()

    def delta(self):
        self.caption.configure(text='B   /   '+self.records[self.key][1])
        a,b=[Counter(n['type'] for n in g['nodes']) for g in (self.pinned,self.current)]
        def names(c):
            return ', '.join(f'{k} × {v}' for k,v in c.most_common(4)) or '—'
        if a==b:self.detail.set('ノードの種類と数は同じです。左の A を固定中。別の項目を選ぶと右の B が切り替わります。')
        else:self.detail.set(tr('B で増加 {added} / B で減少 {removed}').format(added=names(b-a),removed=names(a-b)))

    def action(self):
        if not self.key:return
        if self.key in RECIPES:
            self.editor().show()
        elif self.saved_editor().nodes:
            self.show_saved_settings()
        else:
            perform(self.page,lambda:os.startfile(str(self.records[self.key][2].parent)))

    def saved_editor(self):
        from studio_fields import SavedFields
        key=self.key
        if key not in self.saved_fields:
            self.saved_fields[key]=SavedFields(self.page,self.records[key][3])
        return self.saved_fields[key]

    def can_edit_node(self,node):
        if not self.key:return False
        if self.key in RECIPES:
            return node['type'] in ('CheckpointLoaderSimple','LoraLoader') or (
                self.key=='folder' and node['type'] in ('OrganizerPixAICaptionBatch','OrganizerCaptionBatch')) or node['type']=='EmptyLatentImage'
        return str(node['id']) in self.saved_editor().nodes

    def select_preview_node(self,ident):
        from studio_fields import make_fields
        node=self.graph.data.get(ident)
        self.graph.clear_inline()
        if not node or not self.can_edit_node(node):return
        editor=self.editor() if self.key in RECIPES else self.saved_editor()
        if self.key in RECIPES:
            fields=editor.preview_fields(node)
        else:
            fields=editor.fields(node)
        # Compact the larger groups. Double-click opens every input in the settings window.
        frame=make_fields(self.graph,fields[:3],compact=True)
        if self.key in RECIPES and node['type'] in ('CheckpointLoaderSimple','LoraLoader'):
            editor.preview_model_row(frame,'checkpoint' if node['type']=='CheckpointLoaderSimple' else 'lora')
        ttk.Button(frame,text='すべての設定…',command=self.edit_preview).grid(
            row=frame.grid_size()[1],column=0,columnspan=3,sticky='w',pady=(4,0))
        self.graph.set_inline(ident,frame)
        frame.update_idletasks()
        _,_,width,height=self.graph.box[ident]
        dpi=max(1,self.graph.winfo_fpixels('1i')/96)
        needed=max((max(380,frame.winfo_reqwidth())+24)/width,(frame.winfo_reqheight()+80*dpi)/height)
        if self.graph.scale<needed:
            self.graph.focus_editor(ident,min(4,needed*1.05))

    def show_saved_settings(self):
        from studio_fields import make_fields
        from studio_canvas import clean_title
        editor=self.saved_editor()
        if not editor.nodes:return
        win=LocalizedToplevel(self.app.root)
        win.title(self.records[self.key][1]+' · '+tr('画像解析の設定'))
        win.transient(self.app.root)
        book=ttk.Notebook(win);book.pack(fill='both',expand=True,padx=9,pady=9)
        selected=self.graph.active
        for node in self.current['nodes']:
            fields=editor.fields(node)
            if fields:
                frame=make_fields(book,fields)
                book.add(frame,text=clean_title(node)[:22])
                if str(node['id'])==selected:book.select(frame)
        path=self.records[self.key][2]
        graph=self.current
        bar=ttk.Frame(win,padding=8);bar.pack(fill='x')
        ttk.Button(bar,text='保存場所を開く',command=lambda:perform(win,lambda:os.startfile(str(path.parent)))).pack(side='left')
        ttk.Button(bar,text='閉じる',command=win.destroy).pack(side='right')
        ttk.Button(bar,text='ComfyUI ワークフロー JSON を別名で保存…',
                   command=lambda:perform(win,lambda:self.save_saved(path,graph,editor,win))).pack(side='right',padx=5)
        win.geometry('740x420')

    def editor(self):
        from studio_editor import Editor
        editor=self.windows.get(self.key)
        if not editor or not editor.win.winfo_exists():
            editor=Editor(self,self.key);self.windows[self.key]=editor
            editor.win.withdraw()
        return editor

    def edit_preview(self):
        if not self.key:return
        if self.key not in RECIPES:
            self.show_saved_settings()
            return
        selected=self.graph.data.get(self.graph.active,{})
        analysis=self.key=='folder' and selected.get('type') in ('OrganizerPixAICaptionBatch','OrganizerCaptionBatch')
        self.editor().show(analysis=analysis)

    def edit_node(self,event):
        node=self.graph.data.get(self.graph.active)
        if node and self.can_edit_node(node):
            self.edit_preview()

    def editor_action(self, name):
        if self.key not in RECIPES:return
        editor=self.editor()
        editor.show()
        editor.do(getattr(editor,name))

    def reveal(self,mode,data):
        self.computed[mode]=data
        if not self.tree.exists(mode):self.filter.set('')
        self.tree.selection_set(mode);self.tree.see(mode)
        self.key=mode;self.display()
        self.app.select_page(self.page)

    def save(self):
        _,title,path,g,_=self.records[self.key]
        if path:
            self.save_saved(path,self.current,self.saved_editor(),self.page)
        else:self.editor_action('save')

    @staticmethod
    def save_saved(path,graph,editor,parent):
        from shutil import copyfile
        data=editor.apply(graph) if editor.nodes else None
        label='ComfyUI API JSON' if graph.get('api') else 'ComfyUI ワークフロー JSON'
        dest=filedialog.asksaveasfilename(parent=parent,initialfile=path.stem+' - edited.json',
                                          defaultextension='.json',filetypes=[(tr(label),'*.json')])
        if not dest:return
        if Path(dest).resolve()==path.resolve():raise ValueError('元のワークフローとは別の名前で保存してください。')
        if data is None:copyfile(path,dest)
        else:atomic_json(dest,data)

    def verify(self):
        from display import center_popup
        graph=self.current
        if self.key not in RECIPES:
            graph=self.saved_editor().apply(graph)
        elif self.key=='folder' and self.key in self.windows:
            graph=caption_graph(self.windows[self.key].model.get())
        prompt,canvas=workflow_requirements(graph)
        if self.key in RECIPES and self.key not in self.computed:
            for node in prompt.values():
                node['inputs'].clear()
        win=LocalizedToplevel(self.page)
        win.title('必要なノードとモデル…')
        win.transient(self.app.root)
        win.geometry('730x475')
        area=ttk.Frame(win,padding=10)
        area.pack(fill='both',expand=True)
        log=tk.Text(area,wrap='word',width=35,height=12)
        scroll=ttk.Scrollbar(area,command=log.yview)
        log.configure(yscrollcommand=scroll.set)
        log.pack(side='left',fill='both',expand=True)
        scroll.pack(side='right',fill='y')
        client=ComfyClient(self.config.get('url'))
        status=StatusVar(win,value='ローカル ComfyUI の登録ノードを照合中…')
        ttk.Label(win,textvariable=status,wraplength=620).pack(anchor='w',padx=10,pady=4)
        def render(info=None):
            log.configure(state='normal')
            log.delete('1.0','end')
            log.insert('1.0',requirements_text(prompt,canvas,info))
            log.configure(state='disabled')
        def done(info):
            try:
                render(info)
            except (TypeError,ValueError) as error:
                failed(str(error))
                return
            status.set('照合が完了しました。')
        def failed(error):
            status.set(tr('ComfyUI に接続できません。Studio の設定で URL を確認してください。')+'\n'+error)
        bar=ttk.Frame(win,padding=10)
        bar.pack(fill='x')
        ttk.Button(bar,text='Studio の設定',command=lambda:show_settings(self)).pack(side='left')
        ttk.Button(bar,text='閉じる',command=win.destroy).pack(side='right')
        render()
        center_popup(win,self.app.root)
        background(win,lambda:client.request('/object_info',timeout=15),done,failed)

    def reopen(self):
        home=self.app.engine.data/'studio-plans'
        path=filedialog.askopenfilename(parent=self.page,initialdir=home if home.exists() else home.parent,filetypes=[(tr('MLO 生成計画 JSON'),'*.json')])
        if path:perform(self.page,lambda:self.queue(Path(path)))

    def show_runs(self):
        self.active_queues=[q for q in self.active_queues if q.window.winfo_exists()]
        if not self.active_queues:
            messagebox.showinfo('生成状況','まだ生成計画を開いていません。',parent=self.page)
            return
        dialog=LocalizedToplevel(self.page)
        dialog.title('生成状況')
        for queue in reversed(self.active_queues):
            row=ttk.Frame(dialog,padding=8);row.pack(fill='x')
            ttk.Button(row,text=queue.plan_path.stem,command=queue.show).pack(side='left')
            ttk.Label(row,textvariable=queue.compact_status).pack(side='left',padx=6)

    def queue(self,path,show=True):
        from continuous_generation_ui import ContinuousGenerationWindow
        from continuous_generation import load_plan
        load_plan(path)
        studio=self
        class StudioQueue(ContinuousGenerationWindow):
            def __init__(self):
                self.compact_status=StatusVar(studio.page,value='準備中')
                super().__init__(studio.app,settings_name='studio-last-plan.json',default_plan='studio-plans/empty.json')

            def show(self):
                self.window.deiconify()
                self.window.lift()

            def model_root(self,field,family=''):
                if field=='lora' or (field=='checkpoint' and family!='anima'):
                    return studio.config.get(field+'_root')
                root=studio.config.get('models_root')
                return str(Path(root)/{'checkpoint':'diffusion_models','text_encoder':'text_encoders','vae':'vae'}[field]) if root else ''

            def update_status(self):
                super().update_status()
                worker=self.worker
                if worker and worker.poll() not in (None,0):
                    state=read_json(self.state_path,{}) or {}
                    if state.get('status') not in ('error','completed'):
                        label=tr('起動エラー')+' · '+self.log_path.name
                        self.compact_status.set(label)
                        if getattr(studio,'last_queue',None) is self:studio.run_status.set(label)

            def status_extension(self,state):
                complete=sum(job['count'] for job in self.jobs)
                saved=state.get('saved_total',0)
                overview=tr('{count} 枚保存').format(count=saved) if self.repeat.get() else f"{saved} / {complete}"
                if state.get('last_image_seconds') is not None:
                    overview+='  ·  '+tr('直前の生成 {seconds:.1f} 秒/枚').format(seconds=state['last_image_seconds'])
                elif state.get('last_image_wall_seconds') is not None:
                    overview+='  ·  '+tr('直前の待機込み {seconds:.1f} 秒/枚').format(seconds=state['last_image_wall_seconds'])
                labels={'completed':'完了','error':'エラー','running':'生成中','waiting':'待機中','stopping':'停止待ち','stopped':'停止'}
                overview=tr(labels.get(state.get('status'),'準備中'))+'  ·  '+overview
                self.compact_status.set(overview)
                if getattr(studio,'last_queue',None) is self:studio.run_status.set(overview)
                return overview

        window=StudioQueue()
        window.open_plan(path);window.window.title('画像生成  ·  計画の確認と実行')
        window.window.geometry('1080x690')
        window.window.protocol('WM_DELETE_WINDOW',window.window.withdraw)
        if show:window.show()
        else:window.window.withdraw()
        self.last_queue=window
        self.active_queues.append(window)
        self.run_status.set(tr('準備中')+f"  ·  0 / {sum(job['count'] for job in window.jobs)}")
        return window
