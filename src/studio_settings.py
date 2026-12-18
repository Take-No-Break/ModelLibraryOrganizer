"""Machine-local settings for the Workflow Studio."""
from pathlib import Path
import sys
import tkinter as tk

from comfy_client import ComfyClient, base_url
from core import atomic_json, read_json
from display import center_popup
from i18n import LocalizedToplevel, StatusVar, filedialog, messagebox, tr, ttk
from responsive_controls import ControlFlow


DEFAULT_URL = 'http://127.0.0.1:8188'
PATH_FIELDS = {
    'comfy_root': 'ComfyUI のフォルダー',
    'workflow_root': 'ワークフロー JSON のフォルダー',
    'models_root': 'ComfyUI の models フォルダー',
    'checkpoint_root': 'チェックポイントのフォルダー',
    'lora_root': 'LoRA のフォルダー',
    'caption_root': '画像解析モデルのフォルダー',
    'output': 'ComfyUI の出力フォルダ',
    'launcher': 'ComfyUI ランチャー',
}


class StudioSettings:
    def __init__(self, data):
        self.path = data / 'studio-settings.json'
        saved = read_json(self.path, {})
        self.values = {key: value for key, value in (saved.items() if isinstance(saved, dict) else ())
                       if key in (*PATH_FIELDS, 'url') and isinstance(value, str)}

    def get(self, key):
        value = self.values.get(key, '')
        if value:
            return value
        if key == 'url':
            return DEFAULT_URL
        if key in ('models_root', 'output'):
            parent = self.values.get('comfy_root')
            child = 'models' if key == 'models_root' else 'output'
        elif key in ('checkpoint_root', 'lora_root'):
            parent = self.get('models_root')
            child = 'checkpoints' if key == 'checkpoint_root' else 'loras'
        else:
            return ''
        if parent and (Path(parent) / child).is_dir():
            return str(Path(parent) / child)
        return ''

    def save(self, fields):
        saved = {'url': base_url(fields.get('url', '').strip() or DEFAULT_URL)}
        for key, label in PATH_FIELDS.items():
            value = fields.get(key, '').strip()
            if not value:
                continue
            path = Path(value)
            error = tr('{label} の有効な絶対パスを選択してください。').format(label=tr(label))
            if not path.is_absolute():
                raise ValueError(error)
            if key == 'launcher':
                if not path.is_file() or path.suffix.casefold() not in ('.exe', '.bat', '.cmd', '.lnk'):
                    raise ValueError(error)
            elif not path.is_dir():
                raise ValueError(error)
            saved[key] = str(path.resolve())
        atomic_json(self.path, saved)
        self.values = saved


def show_settings(studio):
    from studio_ui import background, perform

    parent = studio.app.root
    win = LocalizedToplevel(parent)
    win.title('Studio の設定')
    win.transient(parent)
    win.geometry('820x565')
    win.minsize(565, 450)
    body = ttk.Frame(win, padding=12)
    body.pack(fill='both', expand=True)
    body.columnconfigure(1, weight=1)
    prefs = studio.config
    variables = {key: tk.StringVar(win, value=prefs.values.get(key, prefs.get('url') if key == 'url' else ''))
                 for key in ('url', *PATH_FIELDS)}

    def choose(key):
        initial = variables[key].get() or prefs.get(key)
        if key == 'launcher':
            path = filedialog.askopenfilename(parent=win, initialdir=Path(initial).parent if initial else None,
                                              filetypes=[('ComfyUI', '*.exe *.bat *.cmd *.lnk')])
        else:
            path = filedialog.askdirectory(parent=win, initialdir=initial or None, mustexist=True)
        if path:
            variables[key].set(path)

    for row, (key, label) in enumerate({'url': 'ローカル URL', **PATH_FIELDS}.items()):
        ttk.Label(body, text=label).grid(row=row, column=0, sticky='w', pady=4)
        ttk.Entry(body, textvariable=variables[key], width=10).grid(row=row, column=1, sticky='ew', padx=8)
        if key != 'url':
            ttk.Button(body, text='選択…', command=lambda k=key: choose(k)).grid(row=row, column=2)

    note = ttk.Label(body, text='共有 models を使う場合は ComfyUI 側にも登録してください。空欄のチェックポイント・LoRA・出力先は、既存の標準サブフォルダーから選びます。', wraplength=540)
    note.grid(row=9, column=0, columnspan=3, sticky='ew', pady=12)
    status = StatusVar(win)
    ttk.Label(body, textvariable=status, wraplength=540).grid(row=10, column=0, columnspan=3, sticky='w')

    def probe():
        client = ComfyClient(variables['url'].get().strip() or DEFAULT_URL)
        status.set('接続を確認中…')
        def check():
            stats = client.request('/system_stats', timeout=5)
            if not isinstance(stats, dict) or not isinstance(stats.get('system'), dict):
                raise ValueError('ComfyUI のサーバーを確認できませんでした。')
        background(win, check, lambda _: status.set('ComfyUI に接続できました。'), status.set)

    def install():
        from node_setup import install as install_nodes

        root = variables['comfy_root'].get().strip()
        if not root or not Path(root).is_absolute():
            raise ValueError('先に使用中の ComfyUI または custom_nodes のフォルダーを指定してください。')
        if not messagebox.askyesno('Organizer ノードを導入…',
                                   '選んだ ComfyUI の custom_nodes に Organizer ノードを導入しますか？',
                                   parent=win):
            return
        bundle = Path(getattr(sys, '_MEIPASS', Path(__file__).parent)) / 'comfy_bridge'
        installed = install_nodes(root, bundle)
        messagebox.showinfo('Organizer ノードを導入…',
                            'ノードを導入しました。ComfyUI を再起動し、必要な Python ライブラリを ComfyUI の環境に入れてください。'
                            + '\n\n' + installed, parent=win)

    def save():
        prefs.save({key: var.get() for key,var in variables.items()})
        studio.settings_changed()
        win.destroy()

    def fill_folders():
        raw=variables['comfy_root'].get().strip()
        if not raw or not Path(raw).is_absolute():
            raise ValueError('先に使用中の ComfyUI または custom_nodes のフォルダーを指定してください。')
        base=Path(raw)
        if base.name.casefold()=='custom_nodes':
            base=base.parent
        if (base/'ComfyUI'/'main.py').is_file():
            base=base/'ComfyUI'
        locations={'models_root':base/'models','output':base/'output'}
        model_base=Path(variables['models_root'].get()) if variables['models_root'].get() else base/'models'
        locations.update(checkpoint_root=model_base/'checkpoints',lora_root=model_base/'loras')
        for key,folder in locations.items():
            if not variables[key].get() and folder.is_dir():
                variables[key].set(str(folder))
        status.set('見つかった標準フォルダーを入力しました。保存前に確認してください。')

    bar = ControlFlow(win)
    bar.pack(fill='x')
    ttk.Button(bar, text='接続確認', command=lambda: perform(win, probe)).pack(side='left')
    ttk.Button(bar, text='Organizer ノードを導入…', command=lambda: perform(win, install)).pack(side='left', padx=5)
    ttk.Button(bar, text='標準フォルダーを入力', command=lambda: perform(win, fill_folders)).pack(side='left', padx=5)
    ttk.Button(bar, text='保存', command=lambda: perform(win, save)).pack(side='right')
    ttk.Button(bar, text='閉じる', command=win.destroy).pack(side='right', padx=5)
    center_popup(win, parent)
