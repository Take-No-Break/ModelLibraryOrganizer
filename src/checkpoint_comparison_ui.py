import tkinter as tk
from pathlib import Path
from i18n import ttk, filedialog, messagebox, LocalizedText, tr
import comparison_strings
from core import atomic_json, read_json
from checkpoint_comparison import inventory, build_comparison
from continuous_generation_ui import ContinuousGenerationWindow


class CheckpointComparisonUI:
    def init_checkpoint_comparison(self):
        page = self.pages['comparison']
        saved = read_json(self.engine.data/'comparison-settings.json', {}) or {}
        ttk.Label(page, text='複数のチェックポイントを、同じLoRA・プロンプト・シードで比較するComfyUI用JSONを保存します。', wraplength=980).pack(anchor='w', pady=8)
        paths = ttk.LabelFrame(page, text='モデルの場所', padding=8); paths.pack(fill='x')
        paths.columnconfigure(1, weight=1)
        self.comparison_vars = {}
        defaults = {
            'checkpoint_root': str(Path(self.target_dir.get())/'checkpoints') if self.target_dir.get() else '',
            'folder': '', 'lora_root': str(Path(self.target_dir.get())/'loras') if self.target_dir.get() else '',
            'lora': '', 'width':'896', 'height':'896', 'seed':'20261120', 'steps':'22', 'cfg':'5',
            'strength_model':'0.6', 'strength_clip':'0.6', 'sampler':'euler', 'scheduler':'karras',
            'output':'Checkpoint Comparison', 'export_folder':'',
        }
        for key,value in defaults.items(): self.comparison_vars[key] = tk.StringVar(value=saved.get(key,value))
        for i,(key,label,file) in enumerate([
            ('checkpoint_root','ComfyUIの checkpoints フォルダー',False),('folder','比較モデルを含むフォルダー',False),
            ('lora_root','ComfyUIの loras フォルダー',False),('lora','共通 LoRA ファイル',True),
        ]):
            var = self.comparison_vars[key]
            ttk.Label(paths,text=label).grid(row=i,column=0,sticky='w',pady=3)
            ttk.Entry(paths,textvariable=var).grid(row=i,column=1,sticky='ew',padx=8)
            def choose(v=var,is_file=file):
                p = filedialog.askopenfilename(parent=self.root,filetypes=[('モデル','*.safetensors *.ckpt')]) if is_file else filedialog.askdirectory(parent=self.root)
                if p: v.set(p)
            ttk.Button(paths,text='選択…',command=choose).grid(row=i,column=2)
        bar=ttk.Frame(page);bar.pack(fill='x',pady=6)
        ttk.Button(bar,text='フォルダーを読み込む',command=self.load_comparison_models).pack(side='left')
        def select_all():
            self.comparison_list.selection_set(0,'end')
            self.comparison_count.set(tr('{count}件選択').format(count=len(self.comparison_list.curselection())))
        def clear_selection():
            self.comparison_list.selection_clear(0,'end')
            self.comparison_count.set(tr('{count}件選択').format(count=0))
        ttk.Button(bar,text='全選択',command=select_all).pack(side='left',padx=6)
        ttk.Button(bar,text='選択をクリア',command=clear_selection).pack(side='left')
        self.comparison_count=tk.StringVar(value=tr('{count}件選択').format(count=0))
        ttk.Label(bar,textvariable=self.comparison_count).pack(side='left',padx=12)
        list_frame=ttk.Frame(page);list_frame.pack(fill='x')
        self.comparison_list=tk.Listbox(list_frame,selectmode='extended',exportselection=False,height=7)
        self.comparison_list.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(list_frame,command=self.comparison_list.yview);scroll.pack(side='right',fill='y')
        self.comparison_list.configure(yscrollcommand=scroll.set)
        self.comparison_list.bind('<<ListboxSelect>>',lambda _:self.comparison_count.set(tr('{count}件選択').format(count=len(self.comparison_list.curselection()))))
        self.comparison_models=[]
        ttk.Label(page,text='同じLoRAに対応するモデル同士を選択してください。互換性の保証や自動生成テストは行いません。',wraplength=980).pack(anchor='w',pady=4)
        prompts=ttk.Frame(page);prompts.pack(fill='x')
        prompts.columnconfigure(0,weight=1);prompts.columnconfigure(1,weight=1)
        self.comparison_positive=LocalizedText(prompts,height=4,wrap='word')
        self.comparison_negative=LocalizedText(prompts,height=4,wrap='word')
        for col,(label,widget,key,default) in enumerate([
            ('＋ 共通ポジティブ',self.comparison_positive,'positive','cute anime character, clean line art, pastel colors'),
            ('− 共通ネガティブ',self.comparison_negative,'negative','blurry, low quality, watermark, text'),
        ]):
            ttk.Label(prompts,text=label).grid(row=0,column=col,sticky='w')
            widget.grid(row=1,column=col,sticky='ew',padx=(0,8));widget.insert('1.0',saved.get(key,default))
        settings=ttk.LabelFrame(page,text='共通の生成条件',padding=8);settings.pack(fill='x',pady=8)
        specs=[('width','幅'),('height','高さ'),('seed','シード'),('steps','ステップ'),('cfg','CFG'),
               ('strength_model','LoRAモデル強度'),('strength_clip','LoRA CLIP強度'),('sampler','サンプラー'),('scheduler','スケジューラー')]
        for i,(key,label) in enumerate(specs):
            row,col=divmod(i,3)
            cell=ttk.Frame(settings);cell.grid(row=row,column=col,sticky='ew',padx=8,pady=3);settings.columnconfigure(col,weight=1)
            ttk.Label(cell,text=label).pack(side='left')
            var=self.comparison_vars[key]
            if key in ('sampler','scheduler'):
                options=['euler','euler_ancestral','dpmpp_2m','dpmpp_2m_sde','dpmpp_sde'] if key=='sampler' else ['normal','karras','simple','exponential']
                ttk.Combobox(cell,textvariable=var,values=options,state='readonly',width=16).pack(side='right')
            else: ttk.Entry(cell,textvariable=var,width=15).pack(side='right')
        ttk.Label(page,text='画像の保存先（ComfyUIの出力先からの相対フォルダー）').pack(anchor='w')
        ttk.Entry(page,textvariable=self.comparison_vars['output']).pack(fill='x')
        actions=ttk.Frame(page); actions.pack(fill='x',pady=12)
        ttk.Button(actions,text='連続生成キュー…',command=self.open_continuous_generation).pack(side='left')
        ttk.Button(actions,text='ComfyUIワークフローをJSONで保存…',command=self.export_checkpoint_comparison).pack(side='right')

    def open_continuous_generation(self):
        queue=getattr(self,'continuous_generation_window',None)
        if queue is None or not queue.window.winfo_exists():
            self.continuous_generation_window=ContinuousGenerationWindow(self)
        else:
            queue.window.deiconify()
            queue.window.lift()

    def load_comparison_models(self):
        try:
            v=self.comparison_vars
            folder=v['folder'].get().strip() or v['checkpoint_root'].get()
            models=inventory(folder,v['checkpoint_root'].get())
            self.comparison_models=models
            self.comparison_list.delete(0,'end')
            root=Path(v['checkpoint_root'].get()).resolve()
            for path in models:self.comparison_list.insert('end',str(path.relative_to(root)))
            self.comparison_list.selection_set(0,'end')
            self.comparison_count.set(tr('{count}件選択').format(count=len(models)))
        except (ValueError,OSError) as error:messagebox.showerror('モデル一覧',str(error),parent=self.root)

    def export_checkpoint_comparison(self):
        from datetime import datetime
        try:
            values={key:var.get().strip() for key,var in self.comparison_vars.items()}
            selected=[self.comparison_models[i] for i in self.comparison_list.curselection()]
            params={k:values[k] for k in ('checkpoint_root','lora','lora_root','sampler','scheduler','output')}
            params.update({k:int(values[k]) for k in ('width','height','seed','steps')})
            params.update({k:float(values[k]) for k in ('cfg','strength_model','strength_clip')})
            positive=self.comparison_positive.get('1.0','end-1c');negative=self.comparison_negative.get('1.0','end-1c')
            workflow=build_comparison(selected,positive=positive,negative=negative,**params)
            directory=Path(values['export_folder'])
            destination=filedialog.asksaveasfilename(parent=self.root,title='比較ワークフローを保存',
                initialdir=str(directory) if directory.is_dir() else str(Path.home()),
                initialfile='Checkpoint Comparison '+datetime.now().strftime('%Y-%m-%d %H-%M-%S')+'.json',
                defaultextension='.json',filetypes=[('ComfyUI workflow','*.json')])
            if not destination:return
            atomic_json(Path(destination),workflow)
            values.update(export_folder=str(Path(destination).parent),positive=positive,negative=negative)
            atomic_json(self.engine.data/'comparison-settings.json',values)
            messagebox.showinfo('ワークフローを保存しました',str(destination)+'\n\nComfyUIへドラッグ＆ドロップし、実行回数1で実行してください。\n各チェックポイントから同じ条件で1枚ずつ保存します。',parent=self.root)
        except (ValueError,OSError,IndexError) as error:messagebox.showerror('書き出し',str(error),parent=self.root)
