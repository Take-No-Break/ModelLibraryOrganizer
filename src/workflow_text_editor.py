"""Shared prompt editing for MLO presets and generation plans."""
import json
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

from continuous_generation import PLAN_VERSIONS
from core import atomic_json
from generation_workflow import BLOCK_SIZE, PRESET_KIND, read_prompt_preset
from i18n import filedialog, messagebox, simpledialog, tr, ttk
from locales import CATALOG
from tag_dataset import split_tags
from tag_widgets import chip_flow
import tag_theme


TAB_TITLE = '生成ワークフロー用JSONテキスト編集'
for line in """生成ワークフロー用JSONテキスト編集|Workflow JSON editor|Editar JSON de generación|Editar JSON de geração
JSONを開く…|Open JSON…|Abrir JSON…|Abrir JSON…
上書き保存|Save|Guardar|Salvar
別名で保存…|Save as…|Guardar como…|Salvar como…
固定プロンプトまたは生成計画のJSONを開いてください。|Open a fixed prompt preset or generation plan.|Abra un ajuste de prompts o un plan de generación.|Abra um preset de prompts ou plano de geração.
先頭|Opening|Inicio|Início
固定ブロック|Fixed block|Bloque fijo|Bloco fixo
数値比較|Comparison|Comparación|Comparação
共通＋|Positive|Positivo|Positivo
共通−|Negative|Negativo|Negativo
トリガー|Trigger|Activador|Gatilho
追加＋|Variant|Variante|Variante
セット・区分|Set / section|Conjunto / sección|Conjunto / seção
画像番号|Image no.|N.º de imagen|Nº da imagem
プロンプトを検索|Search prompts|Buscar prompts|Buscar prompts
選択行に追加|Add to selected|Añadir a selección|Adicionar à seleção
選択行から削除|Remove from selected|Eliminar de selección|Remover da seleção
表示行をすべて選択|Select visible rows|Seleccionar visibles|Selecionar visíveis
タグをクリックして変更、×で削除|Click to edit a tag, × to remove|Clic para editar, × para quitar|Clique para editar, × para remover
未保存の変更を保存しますか？|Save unsaved changes?|¿Guardar cambios?|Salvar alterações?
別のアプリで変更されています。別名で保存してください。|File changed on disk. Save under a new name.|El archivo cambió. Guarde con otro nombre.|O arquivo mudou. Salve com outro nome.
進行履歴があります。別名で保存してください。|This plan has progress history. Save under a new name.|Hay progreso guardado. Use otro nombre.|Há progresso salvo. Use outro nome.
行を選択してください。|Select a row.|Seleccione una fila.|Selecione uma linha.
変更あり|Modified|Modificado|Modificado
選択行数|Selected rows|Filas seleccionadas|Linhas selecionadas""".splitlines():
    key, *translations = line.split('|')
    for language, value in zip(('en', 'es', 'pt-BR'), translations, strict=True):
        CATALOG[language].setdefault(key, value)


@dataclass
class PromptRow:
    section: str
    span: str
    container: dict | list
    key: str | int
    original: str
    draft: str


def prompt_rows(data):
    if not isinstance(data, dict):
        raise ValueError(tr('固定プロンプトまたは生成計画のJSONを開いてください。'))
    if data.get('kind') == PRESET_KIND:
        sections = read_prompt_preset(data)
        start = 1
        for label, prompts, size in zip(('先頭', '固定ブロック', '数値比較'), sections,
                                        (1, BLOCK_SIZE, BLOCK_SIZE ** 2), strict=True):
            for index, value in enumerate(prompts):
                span = str(start) if size == 1 else f'{start}–{start + size - 1}'
                yield PromptRow(f'{tr(label)} {index + 1}', span, prompts, index, value, value)
                start += size
        return

    jobs = data.get('jobs')
    if data.get('version') not in PLAN_VERSIONS or not isinstance(jobs, list) or not jobs:
        raise ValueError(tr('固定プロンプトまたは生成計画のJSONを開いてください。'))
    for number, job in enumerate(jobs, 1):
        if not isinstance(job, dict) or not isinstance(job.get('positive'), str):
            raise ValueError(f'jobs[{number - 1}].positive')
        name = f"{number}. {job.get('name', '')}"
        for field, label in [('trigger', 'トリガー'), ('positive', '共通＋'), ('negative', '共通−')]:
            value = job.get(field, '')
            if not isinstance(value, str):
                raise ValueError(f'{name} / {field}')
            yield PromptRow(f'{tr(label)} · {name}', '—', job, field, value, value)
        variants = job.get('variants', [])
        count = job.get('count', 100)
        if not isinstance(variants, list) or type(count) is not int or count < 1 or len(variants) > count:
            raise ValueError(f'{name} / variants, count')
        for index, value in enumerate(variants):
            if not isinstance(value, str):
                raise ValueError(f'{name} / variants[{index}]')
            size = len(variants)
            start = (index * count + size - 1) // size + 1
            end = ((index + 1) * count + size - 1) // size
            span = str(start) if start == end else f'{start}–{end}'
            yield PromptRow(f"{tr('追加＋')} · {name}", span, variants, index, value, value)


class WorkflowDocument:
    def __init__(self, root):
        self.root = root
        self.path = None
        self.rows = []
        self.selection = []
        self.query = ''
        self.status = tk.StringVar(root, tr('固定プロンプトまたは生成計画のJSONを開いてください。'))

    def changed(self):
        return [row for row in self.rows if row.original != row.draft]

    def update_status(self):
        if self.path:
            count = len(self.changed())
            suffix = f"  ·  {tr('変更あり')} {count}" if count else ''
            self.status.set(f'{self.path.name}{suffix}')

    def guard(self):
        if not self.changed():
            return True
        answer = messagebox.askyesnocancel(TAB_TITLE, '未保存の変更を保存しますか？', parent=self.root)
        if answer is None:
            return False
        return self.save() if answer else True

    def load(self, path):
        raw = path.read_bytes()
        data = json.loads(raw.decode('utf-8-sig'))
        rows = list(prompt_rows(data))
        self.path, self.raw, self.rows = path, raw, rows
        self.selection = ['0']
        self.query = ''
        self.update_status()

    def write(self, target):
        if target == self.path and self.path.read_bytes() != self.raw:
            raise ValueError(tr('別のアプリで変更されています。別名で保存してください。'))
        if target.with_suffix('.state.json').exists():
            raise ValueError(tr('進行履歴があります。別名で保存してください。'))
        # Build from the loaded bytes to keep omitted defaults and unknown settings intact.
        data = json.loads(self.raw.decode('utf-8-sig'))
        rows = list(prompt_rows(data))
        for current, row in zip(self.rows, rows, strict=True):
            if current.draft != current.original:
                if row.key == 'positive' and not current.draft.strip():
                    raise ValueError(f'{row.section} / positive')
                row.container[row.key] = current.draft
        if data.get('kind') == PRESET_KIND:
            read_prompt_preset(data)
        atomic_json(target, data)
        self.raw = target.read_bytes()
        self.path = target
        for row in self.rows:
            row.original = row.draft
        self.update_status()

    def save(self, as_new=False):
        if not self.path:
            return False
        target = self.path
        if as_new or target.with_suffix('.state.json').exists():
            name = filedialog.asksaveasfilename(parent=self.root, initialdir=str(target.parent),
                initialfile=target.stem + '-edited.json', defaultextension='.json',
                filetypes=[('JSON', '*.json')])
            if not name:
                return False
            target = Path(name)
        try:
            self.write(target)
            return True
        except (OSError, ValueError) as error:
            messagebox.showerror(TAB_TITLE, str(error), parent=self.root)
            return False

class WorkflowEditor(ttk.Frame):
    def __init__(self, parent, document, tags_first=False):
        super().__init__(parent, padding=6)
        self.doc = document
        self.current = None
        bar = ttk.Frame(self)
        bar.pack(fill='x')
        ttk.Button(bar, text='JSONを開く…', command=self.open_file).pack(side='left')
        ttk.Button(bar, text='上書き保存', command=document.save).pack(side='left', padx=4)
        ttk.Button(bar, text='別名で保存…', command=lambda: document.save(True)).pack(side='left')
        ttk.Label(bar, textvariable=document.status, width=28).pack(side='left', fill='x', expand=True, padx=8)

        search = ttk.Frame(self)
        search.pack(fill='x', pady=5)
        ttk.Label(search, text='プロンプトを検索').pack(side='left')
        self.query = tk.StringVar(self)
        ttk.Entry(search, textvariable=self.query).pack(side='left', fill='x', expand=True, padx=5)
        ttk.Button(search, text='表示行をすべて選択', command=self.select_all).pack(side='left')
        self.count = tk.StringVar(self)
        ttk.Label(search, textvariable=self.count).pack(side='left', padx=6)

        body = ttk.Panedwindow(self, orient='horizontal')
        body.pack(fill='both', expand=True)
        left = ttk.Frame(body)
        right = ttk.Frame(body, padding=(8, 0))
        body.add(left, weight=2)
        body.add(right, weight=3)
        self.table = ttk.Treeview(left, columns=('section', 'span', 'prompt'), show='headings', height=13)
        for key, label, width in [('section', 'セット・区分', 150), ('span', '画像番号', 90),
                                  ('prompt', 'プロンプト', 180)]:
            self.table.heading(key, text=label)
            self.table.column(key, width=width, stretch=key != 'span')
        self.scrollable(left, self.table)
        self.table.bind('<<TreeviewSelect>>', self.select)
        self.heading = tk.StringVar(self)
        ttk.Label(right, textvariable=self.heading, width=30).pack(fill='x', pady=4)

        text_box = ttk.LabelFrame(right, text='Edit Text', padding=4)
        self.text = tk.Text(text_box, width=40, height=6, wrap='word', undo=True)
        self.scrollable(text_box, self.text)
        self.text.bind('<<Modified>>', self.edited)
        tag_box = ttk.LabelFrame(right, text='Tag editor', padding=4)
        ttk.Label(tag_box, text='タグをクリックして変更、×で削除').pack(anchor='w')
        canvas_box = ttk.Frame(tag_box)
        canvas_box.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(canvas_box, width=240, height=120, bg=tag_theme.BG, highlightthickness=0)
        self.scrollable(canvas_box, self.canvas)
        self.canvas.bind('<Configure>', self.draw)
        self.canvas.bind('<MouseWheel>', self.scroll_tags)
        for panel in ([tag_box, text_box] if tags_first else [text_box, tag_box]):
            panel.pack(fill='both', expand=True, pady=3)

        bulk = ttk.Frame(self)
        bulk.pack(fill='x', pady=6)
        self.entry = ttk.Entry(bulk)
        self.entry.pack(side='left', fill='x', expand=True)
        ttk.Button(bulk, text='選択行に追加', command=self.bulk).pack(side='left', padx=4)
        ttk.Button(bulk, text='選択行から削除', command=lambda: self.bulk(True)).pack(side='left')
        self.entry.bind('<Return>', lambda event: self.bulk())
        self.query.trace_add('write', self.filter_rows)
        self.bind('<Map>', self.refresh)
        self.show_current()

    @staticmethod
    def scrollable(parent, widget):
        scroll = ttk.Scrollbar(parent, command=widget.yview)
        scroll.pack(side='right', fill='y')
        widget.configure(yscrollcommand=scroll.set)
        widget.pack(side='left', fill='both', expand=True)

    def scroll_tags(self, event):
        self.canvas.yview_scroll(-int(event.delta / 120), 'units')
        return 'break'

    def open_file(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[('JSON', '*.json')])
        if not path or not self.doc.guard():
            return
        try:
            self.doc.load(Path(path))
        except (OSError, ValueError) as error:
            messagebox.showerror(TAB_TITLE, str(error), parent=self)
            return
        self.refresh()

    def refresh(self, event=None):
        self.query.set(self.doc.query)

    def filter_rows(self, *_):
        self.doc.query = self.query.get()
        query = self.doc.query.strip().casefold()
        self.table.delete(*self.table.get_children())
        for index, row in enumerate(self.doc.rows):
            if query in f'{row.section} {row.span} {row.draft}'.casefold():
                self.table.insert('', 'end', iid=str(index), values=(row.section, row.span, row.draft))
        visible = self.table.get_children()
        selected = [key for key in self.doc.selection if self.table.exists(key)] or visible[:1]
        self.table.selection_set(selected)
        if selected:
            self.table.see(selected[0])
        self.select()

    def select_all(self):
        self.table.selection_set(self.table.get_children())

    def select(self, event=None):
        if event and not self.winfo_ismapped():
            return
        self.doc.selection = list(self.table.selection())
        self.current = self.doc.selection[0] if len(self.doc.selection) == 1 else None
        self.count.set(f"{tr('選択行数')} {len(self.doc.selection)} / {len(self.table.get_children())}")
        self.show_current()

    def show_current(self):
        self.text.configure(state='normal')
        self.text.delete('1.0', 'end')
        if self.current is not None:
            row = self.doc.rows[int(self.current)]
            self.heading.set(f'{row.section}   {row.span}')
            self.text.insert('1.0', row.draft)
        else:
            self.heading.set(tr('行を選択してください。') if not self.doc.selection else self.count.get())
            self.text.configure(state='disabled')
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.canvas.yview_moveto(0)
        self.draw()

    def edited(self, event=None):
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if self.current is not None:
            self.set_row(self.current, self.text.get('1.0', 'end-1c'))
            self.doc.update_status()
            self.draw()

    def set_row(self, key, value):
        self.doc.rows[int(key)].draft = value
        self.table.set(key, 'prompt', value)

    def draw(self, event=None):
        tags = split_tags(self.text.get('1.0', 'end-1c'))
        chip_flow(self.canvas, [(tag, None) for tag in tags], self.rename, self.remove, by_index=True)

    def rename(self, index, event):
        tag = split_tags(self.doc.rows[int(self.current)].draft)[index]
        value = simpledialog.askstring(tr('タグを変更'), tag, initialvalue=tag, parent=self)
        if value and value.strip():
            self.replace_tag(index, split_tags(value))

    def remove(self, index):
        self.replace_tag(index, [])

    def replace_tag(self, index, replacement):
        tags = split_tags(self.doc.rows[int(self.current)].draft)
        tags[index:index + 1] = replacement
        self.set_row(self.current, ', '.join(tags))
        self.doc.update_status()
        self.show_current()

    def bulk(self, remove=False):
        requested = split_tags(self.entry.get())
        if not requested or not self.doc.selection:
            return
        for key in self.doc.selection:
            original = split_tags(self.doc.rows[int(key)].draft)
            if remove:
                updated = [tag for tag in original if tag not in requested]
            else:
                updated = original + [tag for tag in dict.fromkeys(requested) if tag not in original]
            if updated != original:
                self.set_row(key, ', '.join(updated))
        self.entry.delete(0, 'end')
        self.doc.update_status()
        self.show_current()
