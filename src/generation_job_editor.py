"""Edit one generation set and inspect local model information in the same window."""

from pathlib import Path
import tkinter as tk

from continuous_generation import MAX_SEED, SEED_MODES
from continuous_generation_ui import JOB_DEFAULTS, generation_set_name, model_info, model_note, model_triggers, registered_model
from i18n import LocalizedToplevel, filedialog, messagebox, tr, ttk
from note_format import plain


SAMPLERS = ('dpmpp_2m', 'euler', 'euler_ancestral', 'dpmpp_2m_sde', 'dpmpp_sde', 'heun', 'ddim', 'uni_pc')
SCHEDULERS = ('simple', 'karras', 'normal', 'sgm_uniform', 'exponential', 'beta')
SIZE_PRESETS = (
    ('手動で入力', None),
    ('正方形 1024 × 1024', (1024, 1024)),
    ('縦長 832 × 1216', (832, 1216)),
    ('横長 1216 × 832', (1216, 832)),
)
SEED_LABELS = ('固定', '増加', '減少', 'ランダム')
MODELS = (('checkpoint', 'チェックポイント'), ('lora', 'LoRA'),
          ('text_encoder', 'テキストエンコーダー'), ('vae', 'VAE'))


def cached_details(app, model_path):
    cache = getattr(app.engine, 'cache', {})
    catalog = cache.get('catalog', {})
    record = catalog.get(str(model_path))
    if record is None:
        record = next((row for row in catalog.values()
                       if any(row.get(key) and Path(row[key]) == model_path
                              for key in ('source', 'destination'))), {})
    details = cache.get('details', {}).get(record.get('sha')) or {}
    return {**details, **(record.get('info') or {}), **model_info(app.rows, model_path)}, record


class GenerationJobEditor:
    def __init__(self, owner, index):
        self.owner = owner
        self.index = index
        self.saved = owner.jobs[index] if index is not None else {}
        self.job = {**JOB_DEFAULTS, **self.saved}
        self.window = LocalizedToplevel(owner.window)
        self.window.title('生成セットを編集…' if index is not None else '生成セットを追加…')
        scale = max(1, self.window.winfo_fpixels('1i') / 96)
        width = min(1080, int(self.window.winfo_screenwidth() / scale) - 36)
        height = min(710, int(self.window.winfo_screenheight() / scale) - 80)
        self.window.geometry(f'{width}x{height}')
        self.window.minsize(round(min(width,760)*scale),round(min(height,530)*scale))
        self.window.transient(owner.window.winfo_toplevel())
        self.window.grab_set()
        self.variables = {}
        self.texts = {}
        self.combos = {}
        self.extra_widgets = []
        self.available_tags = []
        self.family = tk.StringVar(self.window, value='Anima' if self.job.get('diffusion_family') == 'anima' else 'Checkpoint')
        self.preview_name = tk.StringVar(self.window, value=generation_set_name(self.job))
        self.preview_kind = 'triggers'
        self.build()
        self.refresh_family()
        self.refresh_info()
        self.owner.probe_sampling(self.window, self.set_sampling_choices)

    def build(self):
        outer = ttk.Frame(self.window, padding=12)
        outer.pack(fill='both', expand=True)
        footer = ttk.Frame(outer)
        footer.pack(side='bottom', fill='x', pady=(10, 0))
        ttk.Button(footer, text='適用', command=self.accept).pack(side='right')
        ttk.Button(footer, text='キャンセル', command=self.window.destroy).pack(side='right', padx=8)
        panes = ttk.Panedwindow(outer, orient='horizontal')
        panes.pack(fill='both', expand=True)
        tabs = ttk.Notebook(panes, width=655)
        side = ttk.LabelFrame(panes, text='選択中のモデル情報', padding=8, width=345)
        panes.add(tabs, weight=3)
        panes.add(side, weight=2)
        basic = ttk.Frame(tabs, padding=10)
        prompts = ttk.Frame(tabs, padding=10)
        tabs.add(basic, text=tr('モデル・生成条件'))
        tabs.add(prompts, text=tr('プロンプト'))
        self.build_basic(basic)
        self.build_prompts(prompts)
        self.build_details(side)
        ttk.Button(self.trigger_actions, text='トリガーワードを確認', command=lambda: self.refresh_info('triggers')).pack(side='left')
        ttk.Button(self.trigger_actions, text='モデル説明を表示', command=lambda: self.refresh_info('description')).pack(side='left', padx=5)

    def variable(self, key):
        value = tk.StringVar(self.window, value=str(self.job.get(key, '')))
        self.variables[key] = value
        return value

    def build_basic(self, frame):
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text='設定の名前').grid(row=0, column=0, sticky='w', pady=2)
        ttk.Entry(frame, textvariable=self.variable('name')).grid(row=0, column=1, sticky='ew', padx=6)
        ttk.Button(frame, text='組み合わせ名を使う',
                   command=lambda: self.variables['name'].set(self.preview_name.get())).grid(row=0, column=2, sticky='e')
        ttk.Label(frame, textvariable=self.preview_name, wraplength=515).grid(row=1, column=0, columnspan=3, sticky='ew', pady=(1, 6))
        ttk.Label(frame, text='モデル形式').grid(row=2, column=0, sticky='w')
        family_box = ttk.Combobox(frame, textvariable=self.family, values=('Checkpoint', 'Anima'), state='readonly')
        family_box.grid(row=2, column=1, sticky='w', padx=6)
        family_box.bind('<<ComboboxSelected>>', self.refresh_family)
        for row, (field, label) in enumerate(MODELS, 3):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky='w', pady=2)
            entry = ttk.Entry(frame, textvariable=self.variable(field))
            entry.grid(row=row, column=1, sticky='ew', padx=6)
            ttk.Button(frame, text='選択…', command=lambda key=field: self.choose_model(key)).grid(row=row, column=2, sticky='e')
            if field in ('text_encoder', 'vae'):
                self.extra_widgets.extend(frame.grid_slaves(row=row))
            else:
                entry.bind('<FocusOut>', lambda _: self.refresh_info())

        panel = ttk.Frame(frame)
        panel.grid(row=7, column=0, columnspan=3, sticky='ew', pady=(10, 0))
        panel.columnconfigure(1, weight=1)
        panel.columnconfigure(3, weight=1)
        settings = (
            ('count', '枚数'), ('seed', 'シード値'), ('width', '幅'), ('height', '高さ'),
            ('steps', 'ステップ'), ('cfg', 'CFG'), ('sampler', 'サンプラー'),
            ('scheduler', 'スケジューラー'), ('strength_model', 'LoRAモデル強度'), ('strength_clip', 'LoRA CLIP強度'),
        )
        for i, (key, label) in enumerate(settings):
            row, col = divmod(i, 2)
            ttk.Label(panel, text=label).grid(row=row, column=col * 2, sticky='w', padx=(0, 5))
            var = self.variable(key)
            if key in ('sampler', 'scheduler'):
                choices = SAMPLERS if key == 'sampler' else SCHEDULERS
                widget = ttk.Combobox(panel, textvariable=var, width=17, state='readonly',
                                      values=tuple(dict.fromkeys((*choices, var.get()))))
                self.combos[key] = widget
            else:
                widget = ttk.Entry(panel, textvariable=var, width=12)
            widget.grid(row=row, column=col * 2 + 1, sticky='ew', padx=(0, 12), pady=2)
        ttk.Label(panel, text='シード方式').grid(row=5, column=0, sticky='w', pady=3)
        self.seed_style = ttk.Combobox(panel, state='readonly', width=17, values=tuple(map(tr, SEED_LABELS)))
        self.seed_style.grid(row=5, column=1, sticky='ew', padx=(0,12))
        self.seed_style.current(SEED_MODES.index(self.job.get('seed_mode','increase')))
        ttk.Label(panel, text='サイズの候補').grid(row=5, column=2, sticky='w')
        self.size_box = ttk.Combobox(panel, state='readonly', width=17,
                                     values=tuple(tr(label) for label, _ in SIZE_PRESETS))
        self.size_box.grid(row=5, column=3, sticky='ew', padx=(0,12))
        self.size_box.bind('<<ComboboxSelected>>', self.apply_size)
        for key in ('width','height'):
            self.variables[key].trace_add('write', self.sync_size)
        self.sync_size()
        ttk.Label(panel, text='サイズの候補を選んだあとも、幅と高さを直接変更できます。',
                  wraplength=500).grid(row=6, column=0, columnspan=4, sticky='w', pady=4)
        for key in ('checkpoint','lora','sampler','scheduler'):
            self.variables[key].trace_add('write', self.update_name)

    def build_prompts(self, frame):
        ttk.Label(frame, text='＋の先頭に入れるトリガーワード').pack(anchor='w')
        ttk.Entry(frame, textvariable=self.variable('trigger')).pack(fill='x', pady=3)
        self.trigger_actions = ttk.Frame(frame)
        self.trigger_actions.pack(fill='x', pady=(0,5))
        ttk.Label(frame, text='送信順はトリガーワード → 共通の＋ → 画像ごとの＋追加です。',
                  wraplength=500).pack(anchor='w', pady=(0,6))
        for key, label, height in (('positive','全画像に使う＋プロンプト',3),
                                   ('negative','全画像に使う−プロンプト',3),
                                   ('variants','画像ごとの＋追加プロンプト（1行に1パターン）',8)):
            ttk.Label(frame, text=label).pack(anchor='w')
            if key == 'variants':
                ttk.Label(frame, text='空欄なら共通の＋だけを使用。1行ずつ順番に使い、行数が少なければ複数枚に配分します。',
                          wraplength=500).pack(anchor='w')
            box = ttk.Frame(frame)
            box.pack(fill='both', expand=True, pady=(2,6))
            field = tk.Text(box, height=height, wrap='word', undo=True)
            scroll = ttk.Scrollbar(box, orient='vertical', command=field.yview)
            field.configure(yscrollcommand=scroll.set)
            scroll.pack(side='right', fill='y')
            field.pack(fill='both', expand=True)
            value = self.job[key]
            field.insert('1.0', '\n'.join(value) if key == 'variants' else value)
            self.texts[key] = field

    def build_details(self, frame):
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill='x', pady=(0,6))
        ttk.Button(toolbar, text='トリガーワード', command=lambda: self.refresh_info('triggers')).pack(side='left')
        ttk.Button(toolbar, text='モデル説明を表示', command=lambda: self.refresh_info('description')).pack(side='left', padx=4)
        footer = ttk.Frame(frame)
        footer.pack(side='bottom', fill='x', pady=(6,0))
        self.add_triggers = ttk.Button(footer,text='確認した語を＋の先頭に追加', command=self.insert_triggers)
        self.add_triggers.pack(side='left')
        self.model_text = tk.Text(frame, wrap='word', width=32, state='disabled')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=self.model_text.yview)
        self.model_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        self.model_text.pack(fill='both',expand=True)

    def apply_size(self, _event=None):
        selected = SIZE_PRESETS[self.size_box.current()][1]
        if selected:
            for key, size in zip(('width','height'),selected):
                self.variables[key].set(str(size))

    def sync_size(self, *_):
        size = tuple(self.variables[key].get().strip() for key in ('width','height'))
        index = next((i for i, (_, pair) in enumerate(SIZE_PRESETS) if pair and tuple(map(str,pair)) == size),0)
        self.size_box.current(index)

    def set_sampling_choices(self, choices):
        if choices:
            for key, options in choices.items():
                value = self.variables[key].get()
                self.combos[key].configure(values=tuple(dict.fromkeys((*options,value))))

    def update_name(self, *_):
        config = dict(self.job)
        config.update({key: self.variables[key].get().strip() for key in ('checkpoint','lora','sampler','scheduler')})
        self.preview_name.set(generation_set_name(config))

    def refresh_family(self, event=None):
        anima = self.family.get() == 'Anima'
        for widget in self.extra_widgets:
            widget.grid() if anima else widget.grid_remove()
        if event is not None and self.index is None:
            values = {'sampler':'euler','scheduler':'simple','steps':8,'cfg':1.0,'strength_clip':0}
            for key,value in values.items():
                self.variables[key].set(str(value if anima else JOB_DEFAULTS[key]))
        self.refresh_info()

    def path_for(self, field):
        root = self.owner.model_root(field,self.family.get().lower())
        name = self.variables[field].get().strip()
        if not (root and name):
            return None
        directory = Path(root).resolve()
        path = (directory/name).resolve()
        return path if path.is_relative_to(directory) and path.is_file() else None

    def choose_model(self, field):
        root = self.owner.model_root(field,self.family.get().lower())
        file = filedialog.askopenfilename(parent=self.window, initialdir=root,
                                          filetypes=[(tr('モデル'), '*.safetensors *.ckpt *.sft')])
        if not file:
            return
        try:
            self.variables[field].set(registered_model(file,root))
            self.refresh_info()
        except (OSError,ValueError) as error:
            messagebox.showerror('生成設定', str(error), parent=self.window)

    def refresh_info(self, mode=None):
        if mode is not None:
            self.preview_kind = mode
        rows = []
        self.available_tags = []
        for field,label in MODELS[:2]:
            rows.append(tr(label))
            path = self.path_for(field)
            if path is None:
                rows.extend([tr('モデルファイルを選択してください。'),''])
                continue
            info, record = cached_details(self.owner.app,path)
            tags = model_triggers([{'source':str(path),'info':info}],path)
            self.available_tags.extend(tags)
            rows.extend((path.name,tr('トリガーワード')+'  '+(', '.join(tags) or tr('登録なし'))))
            if self.preview_kind == 'description':
                source = info.get('page') or info.get('source') or record.get('url')
                note = model_note(path)
                description = [plain(info.get(key)) for key in ('model_description','description') if info.get(key)]
                if source:
                    rows.append(str(source))
                rows.extend(description)
                if note:
                    rows.append(note)
                if not (note or description):
                    rows.append(tr('MLOに配布元の説明が保存されていません。'))
            rows.append('')
        self.model_text.configure(state='normal')
        self.model_text.delete('1.0','end')
        self.model_text.insert('1.0','\n'.join(rows))
        self.model_text.configure(state='disabled')
        self.add_triggers.configure(state='normal' if self.available_tags else 'disabled')

    def insert_triggers(self):
        current = [tag.strip() for tag in self.variables['trigger'].get().split(',') if tag.strip()]
        self.variables['trigger'].set(', '.join(dict.fromkeys([*self.available_tags,*current])))

    def accept(self):
        try:
            updated = {**self.job, **{key:value.get().strip() for key,value in self.variables.items()}}
            for key in ('count','seed','width','height','steps'):
                updated[key] = int(updated[key])
            for key in ('cfg','strength_model','strength_clip'):
                updated[key] = float(updated[key])
            for key,field in self.texts.items():
                text = field.get('1.0','end-1c')
                if key == 'variants':
                    if text != '\n'.join(self.job[key]):
                        updated[key] = [line.strip() for line in text.split('\n')] if text else []
                else:
                    updated[key] = text.strip()
            if not all(updated[key] for key in ('checkpoint','lora','positive')) or updated['count'] < 1:
                raise ValueError('チェックポイント、LoRA、ポジティブプロンプト、枚数を確認してください。')
            if not 0 <= updated['seed'] <= MAX_SEED:
                raise ValueError('シード値は0以上の有効な64ビット整数を指定してください。')
            if len(updated['variants']) > updated['count']:
                raise ValueError('＋追加プロンプトの行数は枚数以下にしてください。')
            seed_mode = SEED_MODES[self.seed_style.current()]
            if self.index is None or 'seed_mode' in self.saved or seed_mode != 'increase':
                updated['seed_mode'] = seed_mode
            if self.family.get() == 'Anima':
                if not updated['text_encoder'] or not updated['vae']:
                    raise ValueError('AnimaのテキストエンコーダーとVAEを指定してください。')
                updated['diffusion_family'] = 'anima'
            else:
                for key in ('diffusion_family','vae','text_encoder'):
                    updated.pop(key,None)
            updated['name'] = updated['name'] or generation_set_name(updated)
        except ValueError as error:
            messagebox.showerror('生成設定',str(error),parent=self.window)
            return
        index = len(self.owner.jobs) if self.index is None else self.index
        self.owner.jobs[index:index+1] = [updated]
        self.owner.refresh_list(index)
        self.window.destroy()
