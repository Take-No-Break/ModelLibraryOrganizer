"""Edit a reusable generation plan and control its detached worker."""

import json
import os
from copy import deepcopy
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread
import tkinter as tk

from core import atomic_json, read_json
from i18n import LocalizedToplevel, filedialog, messagebox, tr, ttk
import continuous_generation_strings
from comfy_client import ComfyClient


JOB_DEFAULTS = {
    'name': '', 'checkpoint': '', 'lora': '', 'trigger': '', 'positive': '', 'negative': '',
    'count': 100, 'seed': 20261210, 'width': 832, 'height': 1040, 'steps': 24, 'cfg': 5.0,
    'sampler': 'dpmpp_2m', 'scheduler': 'karras', 'strength_model': .65, 'strength_clip': .65,
    'variants': [],
}

STATUS_LABELS = {
    'running': '生成中', 'waiting': '待機中', 'stopping': '停止処理中',
    'stopped': '停止済み', 'completed': '完了', 'error': 'エラー',
}


def runner_command(*args):
    command = [sys.executable]
    if not getattr(sys, 'frozen', False):
        command.append(str(Path(__file__).with_name('app.py')))
    return [*command, '--continuous-generation', *map(str, args)]


def registered_model(path, root):
    file = Path(path).resolve(strict=True)
    if not file.is_file():
        raise ValueError('モデルファイルを指定してください。')
    return str(file.relative_to(Path(root).resolve(strict=True)))


def model_info(rows, model_path):
    target = os.path.normcase(str(model_path.resolve()))
    for row in rows:
        if any(os.path.normcase(str(Path(row[key]).resolve())) == target
               for key in ('source', 'destination') if row.get(key)):
            return row.get('info') or {}
    return {}


def model_note(model_path):
    source_note = model_path.with_name(model_path.name + '.source.txt')
    try:
        return source_note.read_text(encoding='utf-8-sig')
    except (OSError, UnicodeError):
        return ''


def model_triggers(rows, model_path):
    value = model_info(rows, model_path).get('triggers')
    if value:
        return [value] if isinstance(value, str) else value
    note = model_note(model_path)
    if note.lstrip().startswith('{'):
        try:
            record, _ = json.JSONDecoder().raw_decode(note.lstrip())
            value = record.get('triggers')
            if value:
                return [value] if isinstance(value, str) else value
        except (AttributeError, ValueError):
            pass
    for line in note.splitlines():
        label, _, value = line.strip().replace('：', ':', 1).partition(':')
        if label.strip().casefold() in ('trigger words', 'トリガーワード'):
            value = value.strip()
            if value and value not in ('Not available / not retrieved', '公開情報なし／未取得'):
                return [tag.strip() for tag in value.split(',') if tag.strip()]
    return []


def generation_set_name(job):
    from pathlib import PureWindowsPath
    sampler = job.get('sampler', JOB_DEFAULTS['sampler'])
    scheduler = job.get('scheduler', JOB_DEFAULTS['scheduler'])
    final = [{'sampler': sampler, 'scheduler': row['scheduler']}
             for row in job.get('trial_blocks', []) if 'scheduler' in row]
    settings = job.get('sampling_cycle') or [
        {'sampler': sampler, 'scheduler': scheduler}, *job.get('opening_sampling', []), *final,
    ]
    sampler_names = {'dpmpp_2m': 'DPM++ 2M', 'euler': 'Euler', 'euler_ancestral': 'Euler a'}
    return ' / '.join((
        PureWindowsPath(job.get('checkpoint', '')).stem or tr('チェックポイント'),
        PureWindowsPath(job.get('lora', '')).stem or 'LoRA',
        '・'.join(dict.fromkeys(sampler_names.get(row['sampler'], row['sampler']) for row in settings)),
        '・'.join(dict.fromkeys(row['scheduler'] for row in settings)),
    ))


class ContinuousGenerationWindow:
    def __init__(self, app, parent=None, *, settings_name='continuous-generation-ui.json',
                 default_plan='continuous-generation-plan.json'):
        self.app = app
        self.window = parent if parent is not None else LocalizedToplevel(app.root)
        self.status_timer=None
        self.window.bind('<Destroy>',self.cancel_status_timer,add='+')
        if parent is None:
            self.window.title('連続生成キュー')
            self.window.geometry('1000x565')
            self.window.minsize(640, 420)
        self.settings_path = app.engine.data / settings_name
        remembered = read_json(self.settings_path, {}) or {}
        self.plan_path = Path(remembered.get('plan_path') or app.engine.data / default_plan)
        default_server = getattr(app, 'training_settings', {}).get('comfy_url', 'http://127.0.0.1:8188')
        self.server = tk.StringVar(self.window, value=default_server)
        self.output = tk.StringVar(self.window, value='')
        self.repeat = tk.BooleanVar(self.window, value=True)
        self.path_label = tk.StringVar(self.window, value=str(self.plan_path))
        self.status_label = tk.StringVar(self.window)
        self.last_file_label = tk.StringVar(self.window)
        self.jobs = []
        self.plan_fields = {}
        self.plan_version = 1
        self.saved_plan = None
        self.worker = None
        self.worker_state = None
        self.stop_worker = None
        self.stop_state = None
        self.build()
        if self.plan_path.is_file():
            self.perform(lambda: self.open_plan(self.plan_path))
        self.update_status()

    def build(self):
        frame = ttk.Frame(self.window, padding=12)
        frame.pack(fill='both', expand=True)
        self.build_extra(frame)
        paths = ttk.Frame(frame)
        paths.pack(fill='x')
        paths.columnconfigure(1, weight=1)
        for row, (label, variable) in enumerate((('ComfyUI URL', self.server), ('ComfyUIの画像出力先', self.output))):
            ttk.Label(paths, text=label).grid(row=row, column=0, sticky='w', pady=3)
            ttk.Entry(paths, textvariable=variable).grid(row=row, column=1, sticky='ew', padx=8)
        ttk.Button(paths, text='選択…', command=self.choose_output).grid(row=1, column=2)
        ttk.Button(paths, text='接続を確認', command=self.check_connection).grid(row=0, column=2)
        ttk.Label(paths, text='ComfyUIを先に起動し、表示されたローカルURLと画像出力先を指定します。',
                  wraplength=690).grid(row=2, column=1, columnspan=2, sticky='w', padx=8)
        ttk.Checkbutton(frame, text='最後の設定の後に先頭へ戻って繰り返す', variable=self.repeat).pack(anchor='w', pady=6)

        queue = ttk.Frame(frame)
        queue.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(queue, columns=('name', 'label', 'count'), show='headings', selectmode='browse')
        for key, label, width in (('name', '生成セット（チェックポイント / LoRA / サンプラー / スケジューラー）', 780),
                                  ('label', '設定の名前', 145), ('count', '枚数', 65)):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=40, stretch=key != 'count')
        scroll = ttk.Scrollbar(queue, orient='vertical', command=self.tree.yview)
        horizontal = ttk.Scrollbar(queue, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        scroll.grid(row=0, column=1, sticky='ns')
        horizontal.grid(row=1, column=0, sticky='ew')
        queue.rowconfigure(0, weight=1)
        queue.columnconfigure(0, weight=1)
        self.tree.bind('<Double-1>', lambda _event: self.edit_selected())
        self.tree.bind('<Return>', lambda _event: self.edit_selected())

        jobs_bar = ttk.Frame(frame)
        jobs_bar.pack(fill='x', pady=(6, 2))
        for label, command in (
            ('比較設定から追加', lambda: self.perform(self.add_comparison)),
            ('生成セットを追加…', lambda: self.edit_job()), ('生成セットを編集…', self.edit_selected),
            ('上へ', lambda: self.move(-1)), ('下へ', lambda: self.move(1)), ('削除', self.remove),
        ):
            ttk.Button(jobs_bar, text=label, command=command).pack(side='left', padx=(0, 4))

        storage = ttk.Frame(frame)
        storage.pack(fill='x', pady=4)
        for label, command in (
            ('計画を開く…', self.choose_plan), ('保存', lambda: self.perform(self.save_plan)),
            ('別名で保存…', self.save_plan_as), ('場所を開く', self.open_folder),
        ):
            ttk.Button(storage, text=label, command=command).pack(side='left', padx=(0, 4))
        ttk.Label(frame, textvariable=self.path_label, wraplength=900).pack(anchor='w')

        controls = ttk.Frame(frame)
        controls.pack(fill='x', pady=(8, 0))
        self.start_button = ttk.Button(controls, text='開始／再開', command=lambda: self.perform(self.start))
        self.start_button.pack(side='left', padx=(0, 6))
        self.stop_button = ttk.Button(controls, text='今の1枚で停止', command=lambda: self.perform(self.stop))
        self.stop_button.pack(side='left')
        ttk.Label(frame, textvariable=self.status_label, wraplength=900).pack(anchor='w', pady=(6, 0))
        ttk.Label(frame, textvariable=self.last_file_label, wraplength=900).pack(anchor='w')

    def build_extra(self, frame):
        pass

    @property
    def state_path(self):
        return self.plan_path.with_suffix('.state.json')

    @property
    def log_path(self):
        return self.plan_path.with_suffix('.worker.log')

    def plan(self):
        version = self.plan_version
        if any('seed_mode' in job for job in self.jobs):
            version = max(version, 4)
        elif any('sampling_cycle' in job for job in self.jobs):
            version = max(version, 3)
        elif any('opening_sampling' in job for job in self.jobs):
            version = max(version, 2)
        return {**self.plan_fields, 'version': version, 'server': self.server.get().strip(),
                'output_dir': self.output.get().strip(), 'repeat': self.repeat.get(), 'jobs': self.jobs}

    def perform(self, action):
        try:
            return action()
        except (IndexError, KeyError, OSError, RuntimeError, TypeError, ValueError) as error:
            messagebox.showerror('連続生成キュー', str(error), parent=self.window)

    def choose_output(self):
        folder = filedialog.askdirectory(parent=self.window, initialdir=self.output.get() or str(Path.home()), mustexist=True)
        if folder:
            self.output.set(folder)

    def probe_sampling(self, parent, done):
        """Read the choices from this ComfyUI server without blocking the editor."""
        result = Queue()
        url = self.server.get().strip()

        def request():
            try:
                client = ComfyClient(url)
                response = client.request('/object_info/KSampler', timeout=3)
                fields = response['KSampler']['input']['required']
                result.put({key: tuple(fields[field][0]) for key, field in
                            (('sampler', 'sampler_name'), ('scheduler', 'scheduler'))})
            except (KeyError, OSError, RuntimeError, TypeError, ValueError):
                result.put(None)

        def poll():
            if not parent.winfo_exists():
                return
            try:
                choices = result.get_nowait()
            except Empty:
                parent.after(100, poll)
                return
            done(choices if url == self.server.get().strip() else None)

        Thread(target=request, daemon=True).start()
        parent.after(100, poll)

    def check_connection(self):
        def show(choices):
            if choices:
                messagebox.showinfo('ComfyUIの接続', '接続できました。', parent=self.window)
            else:
                messagebox.showwarning(
                    'ComfyUIの接続',
                    '接続できません。ComfyUIを起動し、ブラウザーに表示されたローカルURLを確認してください。',
                    parent=self.window,
                )
        self.probe_sampling(self.window, show)

    def choose_plan(self):
        file = filedialog.askopenfilename(parent=self.window, initialdir=str(self.plan_path.parent),
                                          filetypes=[(tr('生成計画'), '*.json')])
        if file:
            self.perform(lambda: self.open_plan(Path(file)))

    def open_plan(self, file):
        from continuous_generation import PLAN_VERSIONS
        value = json.loads(file.read_text(encoding='utf-8-sig'))
        if (not isinstance(value, dict) or type(value.get('version')) is not int
                or value['version'] not in PLAN_VERSIONS or not isinstance(value.get('jobs'), list)
                or not all(isinstance(item, dict) for item in value['jobs'])):
            raise ValueError('version 1～4 の連続生成計画を選択してください。')
        self.plan_version = value['version']
        self.server.set(value.get('server', 'http://127.0.0.1:8188'))
        self.output.set(value.get('output_dir', ''))
        self.repeat.set(value.get('repeat', True))
        self.jobs = [dict(job) for job in value['jobs']]
        self.plan_fields = {key: setting for key, setting in value.items()
                            if key not in ('version', 'server', 'output_dir', 'repeat', 'jobs')}
        self.remember(file, value)
        self.refresh_list()

    def remember(self, file, plan):
        self.plan_path = file
        self.saved_plan = deepcopy(plan)
        self.path_label.set(str(file))
        atomic_json(self.settings_path, {'plan_path': str(file)})

    def save_plan(self, file=None):
        file = (file or self.plan_path).resolve()
        current = self.plan()
        existing = read_json(file, None)
        same_file = file == self.plan_path.resolve()
        if same_file and existing is not None and existing != self.saved_plan and existing != current:
            raise ValueError('計画が別のアプリで更新されました。「計画を開く」で再読み込みしてください。')
        if existing != current:
            if file.with_suffix('.state.json').exists():
                raise ValueError('この計画には実行履歴があります。編集した計画は別名で保存してください。')
            atomic_json(file, current)
        self.remember(file, current)

    def save_plan_as(self):
        file = filedialog.asksaveasfilename(parent=self.window, initialdir=str(self.plan_path.parent),
                                            initialfile=self.plan_path.name, defaultextension='.json',
                                            filetypes=[(tr('生成計画'), '*.json')])
        if file:
            self.perform(lambda: self.save_plan(Path(file)))

    def open_folder(self):
        def open_current():
            folder = self.plan_path.parent
            if not folder.is_dir():
                raise ValueError('計画を保存すると、その場所を開けます。')
            os.startfile(str(folder))
        self.perform(open_current)

    def add_comparison(self):
        app = self.app
        selected = app.comparison_list.curselection()
        if not selected:
            raise ValueError('チェックポイント比較で、追加するモデルを選択してください。')
        values = {key: variable.get().strip() for key, variable in app.comparison_vars.items()}
        if not values['lora']:
            raise ValueError('チェックポイント比較でLoRAファイルを指定してください。')
        lora_path = Path(values['lora']).resolve(strict=True)
        lora = registered_model(lora_path, values['lora_root'])
        positive = app.comparison_positive.get('1.0', 'end-1c')
        if not positive.strip():
            raise ValueError('ポジティブプロンプトを入力してください。')
        common = dict(lora=lora, positive=positive, negative=app.comparison_negative.get('1.0', 'end-1c'), count=100)
        common.update({key: int(values[key]) for key in ('width', 'height', 'steps', 'seed')})
        common.update({key: float(values[key]) for key in ('cfg', 'strength_model', 'strength_clip')})
        common.update({key: values[key] for key in ('sampler', 'scheduler')})
        lora_triggers = model_triggers(app.rows, lora_path)
        additions = []
        for index in selected:
            path = app.comparison_models[index].resolve(strict=True)
            checkpoint = registered_model(path, values['checkpoint_root'])
            triggers = dict.fromkeys([*lora_triggers, *model_triggers(app.rows, path)])
            job = dict(common, checkpoint=checkpoint, trigger=', '.join(triggers))
            job['name'] = generation_set_name(job)
            additions.append(job)
        self.jobs.extend(additions)
        self.refresh_list(len(self.jobs) - len(additions))

    def refresh_list(self, selected=None):
        self.tree.delete(*self.tree.get_children())
        for index, job in enumerate(self.jobs):
            title = generation_set_name(job)
            label = job.get('name','')
            self.tree.insert('', 'end', iid=str(index), values=(
                f'{index + 1}. {title}', '' if label == title else label, job.get('count', 100),
            ))
        if selected is not None and 0 <= selected < len(self.jobs):
            self.tree.selection_set(str(selected))
            self.tree.see(str(selected))

    def selected(self):
        items = self.tree.selection()
        return int(items[0]) if items else None

    def edit_selected(self):
        index = self.selected()
        if index is not None:
            self.edit_job(index)

    def move(self, offset):
        index = self.selected()
        if index is None or not 0 <= index + offset < len(self.jobs):
            return
        target = index + offset
        self.jobs[index], self.jobs[target] = self.jobs[target], self.jobs[index]
        self.refresh_list(target)

    def remove(self):
        index = self.selected()
        if index is not None:
            self.jobs.pop(index)
            self.refresh_list(min(index, len(self.jobs) - 1))

    def model_root(self, field, family=''):
        if field == 'lora' or (field == 'checkpoint' and family != 'anima'):
            return self.app.comparison_vars[f'{field}_root'].get()
        root = Path(self.app.comparison_vars['checkpoint_root'].get()).parent
        return str(root / {'checkpoint': 'diffusion_models', 'text_encoder': 'text_encoders', 'vae': 'vae'}[field])

    def edit_job(self, index=None):
        from generation_job_editor import GenerationJobEditor
        return GenerationJobEditor(self, index)

    def launch(self, *args):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open('ab') as log:
            return subprocess.Popen(
                runner_command(*args), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
            )

    def start(self):
        if self.worker and self.worker.poll() is None and self.worker_state == self.state_path:
            return
        if not self.jobs or not self.output.get().strip():
            raise ValueError('生成設定とComfyUIの画像出力先を指定してください。')
        self.save_plan()
        from continuous_generation import load_plan
        load_plan(self.plan_path)
        state = read_json(self.state_path, {}) or {}
        if state.get('status') == 'completed':
            raise ValueError('この計画は完了済みです。新しく実行する場合は別名で保存してください。')
        self.worker_state = self.state_path
        self.worker = self.launch('run', '--plan', self.plan_path, '--state', self.state_path)
        self.status_label.set(tr('連続生成を起動しています。'))

    def stop(self):
        if self.stop_worker and self.stop_worker.poll() is None and self.stop_state == self.state_path:
            return
        self.stop_state = self.state_path
        self.stop_worker = self.launch('stop', '--state', self.state_path)
        self.status_label.set(tr('停止を要求しました。実行中の画像が保存されたあとで止まります。'))

    def status_extension(self, state):
        return ''

    def cancel_status_timer(self,event=None):
        if self.status_timer is not None:
            self.app.root.after_cancel(self.status_timer)
            self.status_timer=None

    def update_status(self):
        self.cancel_status_timer()
        state = read_json(self.state_path, {}) or {}
        phase = state.get('status', '')
        launching = self.worker and self.worker.poll() is None and self.worker_state == self.state_path
        self.start_button.configure(state='disabled' if launching else 'normal')
        self.stop_button.configure(state='normal' if phase in {'running', 'waiting', 'stopping'} else 'disabled')
        if phase:
            index = state.get('job_index', 0)
            detail = ''
            if 0 <= index < len(self.jobs) and phase not in {'completed', 'error'}:
                job = self.jobs[index]
                name = state.get('job_name') or job.get('name', '')
                detail = '  ' + tr('第{cycle}周 / {index}. {name}  {image}/{count}枚').format(
                    cycle=state.get('cycle', 1), index=index + 1, name=name,
                    image=state.get('image_index', 0), count=job.get('count', 100),
                )
            notice = state.get('message', '')
            overview = tr('{status}  保存済み {count}枚').format(
                status=tr(STATUS_LABELS.get(phase, phase)), count=state.get('saved_total', 0),
            )
            extended = self.status_extension(state)
            self.status_label.set('\n'.join(line for line in (overview + detail, extended, notice) if line))
            self.last_file_label.set(state.get('last_file') or '')
        elif launching:
            self.status_label.set(tr('連続生成を起動しています。'))
        elif self.worker and self.worker_state == self.state_path and self.worker.poll():
            self.status_label.set(tr('起動エラー  {log}').format(log=self.log_path))
        else:
            self.status_label.set(tr('開始すると、Organizerを閉じたあとも順番に生成します。'))
            self.last_file_label.set('')
        self.status_timer=self.app.root.after(1000, self.update_status)
