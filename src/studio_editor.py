"""Comparison and caption review dialog, with local-only queue handoff."""
import json
import re
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from datetime import datetime
from i18n import ChoiceVar, LocalizedToplevel, StatusVar, filedialog, messagebox, tr, ttk
from uuid import uuid4
from core import atomic_json,read_json
from comfy_client import ComfyClient
from continuous_generation import GenerationClient, build_prompt, load_plan
from continuous_generation_ui import registered_model
from studio import RECIPES,SIZES,DEFAULT_SERIES,rows_for,diagram,caption_graph,caption_inputs,caption_report,caption_request,report_rows
from studio_dependencies import check_prompts
from studio_settings import show_settings
from studio_ui import perform,background,export

MODELS=('PixAI','CL Tagger','JoyCaption','Taggerine')
class Editor:
    def __init__(self,studio,mode):
        self.studio=studio;self.app=studio.app;self.mode=mode;self.report=None
        self.win=w=LocalizedToplevel(self.app.root);w.title(tr('画像生成')+'   /   '+tr(RECIPES[mode][0]))
        w.geometry('900x650')
        w.minsize(650,470);w.protocol('WM_DELETE_WINDOW',w.withdraw)
        self.ck=[];self.lr=[];self.code=0
        self.status=StatusVar(value='各条件につき 1 枚。比較では同一シードを使います。' if mode!='folder' else 'フォルダ直下の全画像を解析し、確認後にキューを作成します。')
        self.control=tk.BooleanVar(value=mode=='lora')
        self.series=tk.StringVar(value=DEFAULT_SERIES.get(mode,''))
        self.url=tk.StringVar(value=studio.config.get('url'))
        self.output=tk.StringVar(value=studio.config.get('output'))
        self.folder=tk.StringVar();self.model=tk.StringVar(value=MODELS[0])
        self.model_root=tk.StringVar(value=studio.config.get('caption_root'))
        self.connection_settings=self.app.engine.data/'studio-connection.json'
        connection=read_json(self.connection_settings,{}) or {}
        self.run_mode=ChoiceVar(value=connection.get('mode','ブラウザーを開く'))
        self.launcher=tk.StringVar(value=studio.config.get('launcher'))
        self.starting=False
        self.v={k:tk.StringVar(value=self.app.comparison_vars[k].get()) for k in ('seed','width','height','steps','cfg','sampler','scheduler','strength_model','strength_clip')}
        self.size=tk.StringVar(value=self.v['width'].get()+' × '+self.v['height'].get())
        footer=ttk.Frame(w,padding=9);footer.pack(side='bottom',fill='x')
        ttk.Label(footer,textvariable=self.status,wraplength=780).pack(anchor='w',pady=4)
        self.send=ttk.Button(footer,text='計画を作成 → キューで確認',style='Studio.TButton',command=lambda:self.do(self.submit))
        self.send.pack(side='right')
        self.play=ttk.Button(footer,text=tr('▶ 生成開始'),command=lambda:self.do(self.start_generation))
        self.play.pack(side='right',padx=5)
        if mode=='folder':self.send.configure(state='disabled')
        ttk.Button(footer,text='配線をプレビュー',command=lambda:self.do(self.preview)).pack(side='left')
        ttk.Button(footer,text='解析用 ComfyUI ワークフロー JSON を保存…' if mode=='folder' else 'ComfyUI ワークフロー JSON を保存…',command=lambda:self.do(self.save)).pack(side='left',padx=7)
        ttk.Button(footer,text='閉じる',command=w.withdraw).pack(side='left')
        body=ttk.Frame(w,padding=(12,8));body.pack(fill='both',expand=True)
        ttk.Label(body,text=RECIPES[mode][0],font=('Yu Gothic UI',14,'bold')).pack(anchor='w')
        ttk.Label(body,text=RECIPES[mode][1],wraplength=860).pack(anchor='w',pady=(0,7))
        self.nb=ttk.Notebook(body);self.nb.pack(fill='both',expand=True)
        if mode=='folder':self.caption_page()
        main=ttk.Frame(self.nb,padding=10);self.nb.add(main,text=tr('モデルと生成条件'))
        self.paths={}
        for kind,label,values,plural in [('checkpoint','Checkpoint',self.ck,mode=='ckpt'),('lora','LoRA',self.lr,mode=='lora')]:
            row=ttk.Frame(main);row.pack(fill='x',pady=3)
            ttk.Label(row,text=label+'  ·  '+tr('複数' if plural else '固定'),width=19).pack(side='left')
            box=tk.Listbox(row,height=4 if plural else 1,exportselection=False,selectmode='extended',font=('Yu Gothic UI',10))
            box.pack(side='left',fill='x',expand=True,padx=6)
            self.paths[kind]=box
            ttk.Button(row,text='追加…' if plural else '選択…',width=8,command=lambda k=kind,p=plural:self.do(lambda:self.choose(k,p))).pack(side='left')
            ttk.Button(row,text='外す',width=6,command=lambda k=kind:self.remove(k)).pack(side='left',padx=3)
        self.prefill()
        if mode=='lora':ttk.Checkbutton(main,text='LoRA なしの基準画像を先頭に加える',variable=self.control).pack(anchor='w')
        if mode in DEFAULT_SERIES:
            pane=ttk.LabelFrame(main,text='変更する値  ·  カンマ区切り',padding=6);pane.pack(fill='x',pady=4)
            ttk.Entry(pane,textvariable=self.series).pack(fill='x')
        if mode!='folder':
            fields=ttk.Frame(main);fields.pack(fill='both',expand=True,pady=5)
            fields.rowconfigure(1,weight=1)
            for i,(k,title) in enumerate([('positive','＋ 共通ポジティブ'),('negative','− 共通ネガティブ')]):
                fields.columnconfigure(i,weight=1,uniform='prompt')
                ttk.Label(fields,text=title).grid(row=0,column=i,sticky='w')
                box=tk.Text(fields,height=3,width=20,wrap='word',undo=True)
                box.grid(row=1,column=i,sticky='nsew',padx=(0,6))
                box.insert('1.0',getattr(self.app,'comparison_'+k).get('1.0','end-1c'))
                setattr(self,k,box)
        else:
            ttk.Label(main,text='ポジティブは解析結果から自動設定。先頭シードから1件ずつ加算します。').pack(anchor='w',pady=(9,3))
            ttk.Label(main,text='− 共通ネガティブ').pack(anchor='w')
            self.negative=tk.Text(main,height=3,wrap='word',undo=True)
            self.negative.pack(fill='x');self.negative.insert('1.0',self.app.comparison_negative.get('1.0','end-1c'))
        grid=ttk.LabelFrame(main,text='共通設定  ·  LoRA 欄が空ならベースモデルのみ',padding=6);grid.pack(fill='x',pady=(6,0))
        opts={'size':SIZES,'sampler':['euler','euler_ancestral','dpmpp_2m','dpmpp_2m_sde','dpmpp_sde','heun','uni_pc'],'scheduler':['karras','simple','normal','exponential','sgm_uniform','beta']}
        for i,(k,title) in enumerate([('size','解像度'),('seed','Seed'),('steps','Steps'),('cfg','CFG'),('sampler','Sampler'),('scheduler','Scheduler'),('strength_model','MODEL 強度'),('strength_clip','CLIP 強度')]):
            row,col=divmod(i,3);grid.columnconfigure(col*2+1,weight=1)
            ttk.Label(grid,text=title).grid(row=row,column=col*2,sticky='w',padx=4)
            var=self.size if k=='size' else self.v[k]
            entry=ttk.Combobox(grid,textvariable=var,values=opts[k],width=14) if k in opts else ttk.Entry(grid,textvariable=var,width=14)
            entry.grid(row=row,column=col*2+1,sticky='ew',padx=(0,7),pady=3)
            if mode==k or (mode=='strength' and k.startswith('strength')):entry.configure(state='disabled')
        link=ttk.Frame(self.nb,padding=14);self.nb.add(link,text=tr('ComfyUI 接続・保存先'))
        self.entry(link,'ローカル URL',self.url)
        self.entry(link,'ComfyUI の出力フォルダ',self.output,True)
        row=ttk.Frame(link);row.pack(fill='x',pady=4)
        ttk.Label(row,text='開始時の表示',width=22).pack(side='left')
        ttk.Combobox(row,textvariable=self.run_mode,state='readonly',
                     values=['ブラウザーを開く','デスクトップを起動','バックグラウンド'],width=26).pack(side='left')
        row=ttk.Frame(link);row.pack(fill='x',pady=4)
        ttk.Label(row,text='ComfyUI ランチャー',width=22).pack(side='left')
        ttk.Entry(row,textvariable=self.launcher).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='選択…',command=self.choose_launcher).pack(side='left',padx=3)
        ttk.Label(link,text='ローカルの ComfyUI が停止中なら、登録したランチャーで起動します。デスクトップを表示する場合は ComfyUI Desktop の EXE を選択します。',wraplength=650).pack(anchor='w',pady=4)
        ttk.Button(link,text='Studio の設定',command=lambda:show_settings(studio)).pack(anchor='w')
        ttk.Label(link,text='現在の ComfyUI が使用する出力先を指定します。各計画の繰り返しは初期状態でオフです。\n比較時にトリガーワードは自動追加しません。対象モデルの互換性はご自身で確認してください。',wraplength=600).pack(anchor='w',pady=12)
        self.report_dir=self.app.engine.data/'studio-reports'
        self.plans=self.app.engine.data/'studio-plans'

    def do(self,fn):return perform(self.win,fn)

    def show(self,analysis=None):
        if analysis is not None:
            self.nb.select(self.nb.tabs()[0 if analysis or self.mode!='folder' else 1])
        self.win.deiconify()
        self.win.lift()

    def update_paths(self):
        self.url.set(self.studio.config.get('url'))
        self.output.set(self.studio.config.get('output'))
        self.launcher.set(self.studio.config.get('launcher'))
        model_root=self.studio.config.get('caption_root')
        if self.model_root.get()!=model_root:
            self.model_root.set(model_root)

    def preview_fields(self,node):
        from studio_fields import Field,choose_folder
        if self.mode=='folder' and node['type'] in ('OrganizerPixAICaptionBatch','OrganizerCaptionBatch'):
            return [Field('解析モデル',self.model,MODELS),
                    Field('画像フォルダー',self.folder,action=lambda p:choose_folder(p,self.folder)),
                    Field('画像解析モデルのフォルダー',self.model_root,action=lambda p:choose_folder(p,self.model_root))]
        if node['type']=='EmptyLatentImage':
            return [Field('解像度',self.size,tuple(SIZES))]
        return []

    def preview_model_row(self,frame,kind):
        values=self.ck if kind=='checkpoint' else self.lr
        plural=(kind=='checkpoint' and self.mode=='ckpt') or (kind=='lora' and self.mode=='lora')
        shown=tk.StringVar(frame)
        def refresh():
            shown.set(' / '.join(values) or tr('未指定'))
        def choose():
            self.do(lambda:self.choose(kind,plural,parent=frame))
            refresh()
        def clear():
            values.clear()
            self.refresh()
            refresh()
        refresh()
        frame.columnconfigure(0,weight=1)
        row=frame.grid_size()[1]
        ttk.Entry(frame,textvariable=shown,state='readonly',width=12).grid(row=row,column=0,columnspan=2,sticky='ew')
        ttk.Button(frame,text='追加…' if plural else '選択…',command=choose).grid(row=row,column=2,padx=3)
        ttk.Button(frame,text='外す',command=clear).grid(row=row,column=3)

    def choose_launcher(self):
        from desktop_comfy import find_desktop_apps
        detected=find_desktop_apps()
        file=filedialog.askopenfilename(parent=self.win,
            initialdir=Path(detected[0]).parent if detected else None,
            filetypes=[('ComfyUI Launcher','*.exe *.bat *.cmd *.lnk')])
        if file:self.launcher.set(file)

    def connection(self):
        client=ComfyClient(self.url.get())
        mode=self.run_mode.get()
        launcher=self.launcher.get().strip()
        if mode=='デスクトップを起動':
            if not launcher:
                from desktop_comfy import find_desktop_apps
                detected=find_desktop_apps()
                if len(detected)==1:
                    launcher=detected[0]
                    self.launcher.set(launcher)
            if not Path(launcher).is_file() or Path(launcher).suffix.lower()!='.exe':
                self.nb.select(self.nb.tabs()[-1])
                raise ValueError('ComfyUI Desktop の EXE を指定してください。')
        atomic_json(self.connection_settings,{'mode':mode})
        return client,mode,launcher

    @staticmethod
    def ensure_connection(client,mode,launcher,stop=None):
        if mode=='デスクトップを起動':
            from desktop_comfy import open_desktop
            open_desktop(launcher)
            Editor.wait_desktop(client,stop)
        else:
            client.ensure(launcher,auto_start=bool(launcher),stop=stop,require_caption_node=False)

    @staticmethod
    def wait_desktop(client,stop):
        import time
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            if stop and stop.is_set():raise RuntimeError('ComfyUIの起動待ちを停止しました。')
            try:
                client.request('/system_stats',timeout=2)
                return
            except (OSError,RuntimeError):
                time.sleep(1)
        raise RuntimeError('ComfyUI Desktopの接続先URLを確認してください。')

    def prefill(self):
        v=self.app.comparison_vars
        chosen=[self.app.comparison_models[i] for i in self.app.comparison_list.curselection()]
        root=self.studio.config.get('checkpoint_root')
        if root:
            for file in (chosen if self.mode=='ckpt' else chosen[:1]):
                try:self.ck.append(registered_model(file,root))
                except (OSError,ValueError):pass
        if v['lora'].get() and Path(v['lora'].get()).is_file():
            try:
                root=self.studio.config.get('lora_root')
                if root:self.lr.append(registered_model(v['lora'].get(),root))
            except (ValueError,OSError):pass
        self.refresh()

    def entry(self,parent,name,var,browse=False):
        row=ttk.Frame(parent);row.pack(fill='x',pady=4)
        ttk.Label(row,text=name,width=22).pack(side='left')
        ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
        if browse:
            def choose():
                p=filedialog.askdirectory(parent=self.win,mustexist=True)
                if p:var.set(p)
            ttk.Button(row,text='選択…',command=choose).pack(side='left',padx=3)

    def choose(self,kind,multi,parent=None):
        parent=parent or self.win
        root=self.studio.config.get(kind+'_root')
        if not root:
            raise ValueError('Studio の設定でチェックポイントまたは LoRA のフォルダーを指定してください。')
        paths=filedialog.askopenfilenames(parent=parent,initialdir=root,filetypes=[('モデル','*.safetensors *.ckpt')]) if multi else [filedialog.askopenfilename(parent=parent,initialdir=root,filetypes=[('モデル','*.safetensors *.ckpt')])]
        files=[registered_model(p,root) for p in paths if p]
        if not files:return
        values=self.ck if kind=='checkpoint' else self.lr
        values[:]=list(dict.fromkeys((values if multi else [])+files));self.refresh()

    def remove(self,kind):
        values=self.ck if kind=='checkpoint' else self.lr
        sel=self.paths[kind].curselection()
        if len(values)==1:values.clear()
        else:
            for i in reversed(sel):values.pop(i)
        self.refresh()

    def refresh(self):
        for k,items in [('checkpoint',self.ck),('lora',self.lr)]:
            box=self.paths[k];box.delete(0,'end')
            for v in items:box.insert('end',v)
        if self.mode!='folder':
            self.status.set(tr('チェックポイント {checkpoints} 件 / LoRA {loras} 件。プロンプトとシードは全条件で共通です。').format(checkpoints=len(self.ck),loras=len(self.lr)))

    def caption_page(self):
        pane=ttk.Frame(self.nb,padding=9);self.nb.add(pane,text=tr('① 画像解析・確認'))
        self.entry(pane,'画像フォルダ',self.folder,True)
        self.entry(pane,'画像解析モデルのフォルダー',self.model_root,True)
        row=ttk.Frame(pane);row.pack(fill='x',pady=4)
        ttk.Combobox(row,textvariable=self.model,values=MODELS,state='readonly',width=33).pack(side='left',fill='x',expand=True)
        self.analyze_button=ttk.Button(row,text='解析のみ実行',command=lambda:self.do(self.analyze))
        self.analyze_button.pack(side='left',padx=4)
        self.cancel=ttk.Button(row,text='待機停止',state='disabled',command=lambda:self.stop.set())
        self.cancel.pack(side='left')
        ttk.Button(row,text='解析レポート JSON を開く…',command=lambda:self.do(self.load_report)).pack(side='left',padx=4)
        ttk.Button(row,text='解析レポート JSON を保存…',command=lambda:self.do(self.save_report)).pack(side='left')
        self.files=ttk.Treeview(pane,columns=('n','src'),show='headings',height=6,selectmode='browse')
        self.files.heading('n',text='No.');self.files.heading('src',text='元画像')
        self.files.column('n',width=60,stretch=False);self.files.column('src',width=400)
        area=ttk.Frame(pane);area.pack(fill='both',expand=True,pady=6)
        scroll=ttk.Scrollbar(area,command=self.files.yview);scroll.pack(side='right',fill='y')
        self.files.configure(yscrollcommand=scroll.set);self.files.pack(in_=area,side='left',fill='both',expand=True)
        ttk.Label(pane,text='選択行のポジティブ  ·  編集は行の切り替え時と計画作成時に反映').pack(anchor='w')
        self.caption=tk.Text(pane,width=25,height=6,wrap='word',undo=True);self.caption.pack(fill='both',expand=True)
        self.index=None
        self.files.bind('<<TreeviewSelect>>',self.select)
        self.folder.trace_add('write',lambda *_:self.invalidate())
        self.model.trace_add('write',lambda *_:self.invalidate())
        self.model_root.trace_add('write',lambda *_:self.invalidate())
        self.running=False

    def invalidate(self):
        self.code+=1
        self.report=None;self.index=None;self.files.delete(*self.files.get_children())
        self.caption.delete('1.0','end');self.send.configure(state='disabled')
        self.status.set('再解析するか、保存済みレポートを読み込んでください。')

    def commit(self):
        if self.index is not None and self.report:
            self.report['items'][self.index]['positive']=self.caption.get('1.0','end-1c').strip()

    def select(self,event=None):
        selected=self.files.selection()
        if not selected or not self.report:return
        self.commit();self.index=int(selected[0]);self.caption.delete('1.0','end')
        self.caption.insert('1.0',self.report['items'][self.index]['positive']);self.caption.edit_reset()

    def review(self,report):
        rows=report_rows(report);self.invalidate();self.report=report
        for i,row in enumerate(rows):self.files.insert('','end',iid=str(i),values=(i+1,row['source']))
        self.files.selection_set('0');self.select()
        self.status.set(tr('{count} 件を解析しました。次に「モデルと生成条件」を設定してください。').format(count=len(rows)))
        self.send.configure(state='normal')

    def save_report(self):
        self.commit();report_rows(self.report)
        export(self.win,self.report,'caption-report.json','解析レポート JSON')

    def load_report(self):
        if self.running:raise ValueError('解析結果を待機中です。')
        f=filedialog.askopenfilename(parent=self.win,initialdir=self.report_dir if self.report_dir.exists() else Path.home(),filetypes=[(tr('解析レポート JSON'),'*.json')])
        if f:self.review(json.loads(Path(f).read_text(encoding='utf-8-sig')))

    def analyze(self):
        if self.running:return
        model=self.model.get()
        images,path=caption_inputs(self.folder.get(),model,self.model_root.get())
        graph=caption_request(model,images,path)
        client,mode,launcher=self.connection()
        self.invalidate();code=self.code;self.running=True
        self.stop=threading.Event();self.cancel.configure(state='normal');self.analyze_button.configure(state='disabled')
        self.status.set('解析中  ·  全画像の解析が終わるまで生成は開始しません。')
        def finish():
            self.running=False;self.cancel.configure(state='disabled');self.analyze_button.configure(state='normal')
        def done(result):
            finish()
            if self.code!=code:self.status.set('入力先が変わったため解析結果を破棄しました。');return
            self.review(result)
            atomic_json(self.report_dir/self.filename('captions'),result)
        def fail(e):
            finish();self.status.set('解析を終了しました。 '+e[:230])
        def work():
            self.ensure_connection(client,mode,launcher,self.stop)
            check_prompts(client,[graph])
            return caption_report(client.run(graph,self.stop),images,model)
        background(self.win,work,done,fail)

    def filename(self,label):
        return datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+label+'-'+uuid4().hex[:6]+'.json'

    def settings(self):
        s={k:v.get().strip() for k,v in self.v.items()}
        size=re.fullmatch(r'\s*(\d+)\s*[xX×]\s*(\d+)\s*',self.size.get())
        if not size:raise ValueError('例  896 × 896')
        s.update(width=size[1],height=size[2],negative=self.negative.get('1.0','end-1c').strip(),
                 positive='' if self.mode=='folder' else self.positive.get('1.0','end-1c').strip())
        return s

    def jobs(self):
        if self.mode=='folder':self.commit()
        for key,models in [('checkpoint',self.ck),('lora',self.lr)]:
            root=self.studio.config.get(key+'_root')
            if models and not root:
                raise ValueError('Studio の設定でチェックポイントまたは LoRA のフォルダーを指定してください。')
            root=Path(root)
            for value in models:registered_model(root/value,root)
        return rows_for(self.mode,self.settings(),self.ck,self.lr,self.series.get(),self.control.get(),self.report)

    def workflow(self):
        if self.mode!='folder':return diagram(self.jobs())
        model=self.model.get()
        images,path=caption_inputs(self.folder.get(),model,self.model_root.get())
        return caption_graph(model,images,path)

    def preview(self):
        self.studio.reveal(self.mode,self.workflow());self.win.withdraw()

    def save(self):
        if self.mode=='folder' and self.report:
            messagebox.showinfo('画像生成','ComfyUI 版はフォルダを再解析します。編集を反映するには MLO のキューを使ってください。',parent=self.win)
        export(self.win,self.workflow(),self.mode+'-workflow.json')

    def plan(self):
        jobs=self.jobs()
        if not Path(self.output.get()).is_absolute() or not Path(self.output.get()).is_dir():
            self.nb.select(self.nb.tabs()[-1]);raise ValueError('ComfyUI の出力フォルダを指定してください。')
        return dict(version=4,server=self.url.get().strip(),output_dir=self.output.get(),repeat=False,jobs=jobs)

    def save_plan(self):
        if self.mode=='folder' and self.report is None:
            self.nb.select(self.nb.tabs()[0])
            raise ValueError('生成計画を保存するには、画像を解析してプロンプトを確認してください。')
        plan=self.plan()
        path=filedialog.asksaveasfilename(parent=self.win,initialfile=self.mode+'-generation-plan.json',
                                         defaultextension='.json',filetypes=[(tr('MLO 生成計画 JSON'),'*.json')])
        if not path:return
        path=Path(path)
        if path.with_suffix('.state.json').exists():
            raise ValueError('この計画には実行履歴があります。別名で保存してください。')
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            draft=Path(temp)/'plan.json'
            atomic_json(draft,plan)
            load_plan(draft)
        atomic_json(path,plan)
        self.status.set('生成計画を保存しました。')

    def submit(self):
        plan=self.plan()
        jobs=plan['jobs']
        path=self.plans/self.filename(self.mode)
        atomic_json(path,plan)
        load_plan(path)
        if self.mode!='folder':self.studio.reveal(self.mode,diagram(jobs))
        self.studio.queue(path);self.win.withdraw()

    def start_generation(self):
        if self.starting:return
        if self.mode=='folder' and self.report is None:
            self.nb.select(self.nb.tabs()[0])
            if not self.running:self.analyze()
            return
        plan=self.plan()
        total=sum(job['count'] for job in plan['jobs'])
        path=self.plans/self.filename(self.mode)
        atomic_json(path,plan)
        loaded_plan=load_plan(path)
        client,mode,launcher=self.connection()
        self.starting=True
        self.play.configure(state='disabled')
        self.status.set(tr('ComfyUI 接続待ち。{count} 枚の計画を保存しました。').format(count=total))
        def reset():
            self.starting=False
            self.play.configure(state='normal')
        def done(_):
            reset()
            try:
                self.studio.queue(path,show=False).start()
                self.status.set(tr('生成キューを開始しました。{count} 枚。').format(count=total))
                if mode=='ブラウザーを開く':webbrowser.open(client.url)
                self.win.withdraw()
            except (OSError,RuntimeError,ValueError) as error:
                fail(str(error))
        def fail(error):
            reset()
            self.status.set('生成を開始できませんでした。')
            messagebox.showerror('画像生成',error,parent=self.win)
        def preflight():
            self.ensure_connection(client,mode,launcher)
            check_prompts(client,[build_prompt(job,job['seed'],0,'MLO') for job in loaded_plan['jobs']])
            GenerationClient(client.url).check_output_dir(Path(plan['output_dir']).resolve())
        background(self.win,preflight,done,fail)
