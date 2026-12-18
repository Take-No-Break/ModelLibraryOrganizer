"""Generation workflow authoring inside the Organizer."""

import json
from pathlib import Path
import tkinter as tk

from continuous_generation_ui import ContinuousGenerationWindow, JOB_DEFAULTS
from core import atomic_json
from generation_plan_guide import AI_GENERATION_PLAN_PROMPT
from generation_workflow import (TRIAL_FIELDS, balanced_sampling_comparison, compose_session, generation_intervals,
                                 opening_sampling_comparison, prompt_preset, read_prompt_preset, session_inputs)
from i18n import LocalizedToplevel, filedialog, messagebox, tr, ttk
from locales import CATALOG


for line in '''生成ワークフロー|Generation workflow|Flujo de generación|Fluxo de geração
148枚の構成…|148-image session…|Sesión de 148 imágenes…|Sessão de 148 imagens…
AI用JSON作成ガイド…|AI guide for creating JSON…|Guía de JSON para la IA…|Guia de JSON para IA…
この文章をコピーしてAIに貼り付け、希望する生成設定を伝えてください。|Copy this text into an AI chat and give it your generation settings.|Copia este texto en un chat con la IA y comparte tus ajustes de generación.|Copie este texto em uma conversa com a IA e informe suas configurações de geração.
AI用の文章をコピー|Copy instructions for AI|Copiar instrucciones para la IA|Copiar instruções para IA
クリップボードにコピーしました。|Copied to the clipboard.|Copiado al portapapeles.|Copiado para a área de transferência.
先頭10行|First 10 lines|Primeras 10 líneas|Primeiras 10 linhas
固定34行 × 3枚|34 fixed prompts × 3 images|34 prompts fijos × 3 imágenes|34 prompts fixos × 3 imagens
数値比較4行 × 9枚|4 comparison prompts × 9 images|4 prompts de prueba × 9 imágenes|4 prompts de teste × 9 imagens
同じプロンプトを全設定に適用|Apply the same prompts to all jobs|Aplicar los mismos prompts a todos los trabajos|Aplicar os mesmos prompts a todas as tarefas
LoRAモデル強度 / CLIP強度|LoRA model / CLIP strength|Intensidad LoRA modelo / CLIP|Intensidade LoRA modelo / CLIP
モデル形式|Model format|Formato del modelo|Formato do modelo
テキストエンコーダー|Text encoder|Codificador de texto|Codificador de texto
固定プロンプト設定|Fixed prompt preset|Ajustes de prompts fijos|Predefinição de prompts fixos
生成計画をインポート…|Import generation plan…|Importar plan de generación…|Importar plano de geração…
固定プロンプトを読み込む…|Import fixed prompts…|Importar prompts fijos…|Importar prompts fixos…
固定プロンプトを書き出す…|Export fixed prompts…|Exportar prompts fijos…|Exportar prompts fixos…
保存間隔・直近の平均|Recent average between saves|Promedio reciente entre guardados|Média recente entre salvamentos
全体|Overall|Total|Geral
プロンプト同じ|Same prompt|Mismo prompt|Mesmo prompt
プロンプト変更|Prompt changed|Cambio de prompt|Prompt alterado
{label} {seconds:.1f}秒/枚（{count}間隔）|{label} {seconds:.1f}s/image ({count} intervals)|{label} {seconds:.1f}s/imagen ({count} intervalos)|{label} {seconds:.1f}s/imagem ({count} intervalos)
保存間隔は画像が2枚揃うと表示します。|The save interval appears after two images have been saved.|El intervalo aparece tras guardar dos imágenes.|O intervalo aparece depois de salvar duas imagens.
先頭10枚で比較（DPM++ 2MとEuler、simpleとkarrasを各5枚）|Compare the first 10 (5 each for DPM++ 2M and Euler, simple and karras)|Comparar las primeras 10 (5 por cada muestreador y planificador)|Comparar as primeiras 10 (5 por amostrador e agendador)
version 1～4 の連続生成計画を選択してください。|Select a continuous generation plan, version 1–4.|Elige un plan de generación de versión 1 a 4.|Selecione um plano de geração da versão 1 a 4.
サンプラーとスケジューラーの比較|Sampler and scheduler comparison|Comparación de muestreador y planificador|Comparação de amostrador e agendador
通常の設定を使う|Use standard settings|Usar ajustes habituales|Usar configurações padrão
148枚で4通りを各37枚|148 images, 37 per combination|148 imágenes, 37 por combinación|148 imagens, 37 por combinação
4通りを使う場合、末尾のスケジューラー指定は上書きされます。|The four-way comparison overrides the scheduler in the final comparison blocks.|Las cuatro combinaciones sustituyen el planificador de los bloques finales.|As quatro combinações substituem o agendador nos blocos finais.'''.splitlines():
    key, *translations = line.split('|')
    for language, value in zip(('en', 'es', 'pt-BR'), translations):
        CATALOG[language].setdefault(key, value)


class GenerationWorkflowTab(ContinuousGenerationWindow):
    def __init__(self, app, parent):
        self.timing_key = None
        self.timing_summary = ''
        super().__init__(app, parent, settings_name='generation-workflow-ui.json',
                         default_plan='continuous-generation/workflow-plan.json')

    def status_extension(self, state):
        if not state.get('run_id') or not state.get('output_dir'):
            return ''
        key = tuple(state.get(field) for field in ('output_dir','run_id','saved_total','cycle','job_index','last_file'))
        if key != self.timing_key:
            try:
                timings = generation_intervals(state['output_dir'], state)
            except (KeyError, OSError, RuntimeError, ValueError):
                return ''
            labels = {'overall':'全体','same':'プロンプト同じ','changed':'プロンプト変更'}
            parts = [tr('{label} {seconds:.1f}秒/枚（{count}間隔）').format(
                label=tr(labels[item]), seconds=seconds, count=count,
            ) for item, (seconds, count) in timings.items()]
            self.timing_summary = (tr('保存間隔・直近の平均') + ' ｜ ' + ' ｜ '.join(parts)
                                   if parts else tr('保存間隔は画像が2枚揃うと表示します。'))
            self.timing_key = key
        return self.timing_summary

    def build_extra(self, frame):
        bar = ttk.Frame(frame)
        bar.pack(fill='x', pady=(0, 8))
        for label, action in (
            ('生成計画をインポート…', self.choose_plan),
            ('固定プロンプトを読み込む…', self.import_selected_prompts),
            ('148枚の構成…', self.edit_session),
            ('AI用JSON作成ガイド…', self.show_json_guide),
        ):
            ttk.Button(bar, text=label, command=lambda fn=action: self.perform(fn)).pack(side='left', padx=(0, 5))

    def save_plan(self, file=None):
        destination = (file or self.plan_path).resolve()
        previous = self.plan_fields
        if not destination.with_suffix('.state.json').exists():
            self.plan_fields = {**previous, 'managed_output': True}
        try:
            super().save_plan(destination)
        except Exception:
            self.plan_fields = previous
            raise

    def selected_job(self):
        index = self.selected()
        if index is None:
            raise ValueError('一覧から生成設定を選択してください。')
        return index, self.jobs[index]

    def choose_prompt_preset(self, parent):
        path = filedialog.askopenfilename(parent=parent, filetypes=[(tr('固定プロンプト設定'), '*.json')])
        if path:
            return read_prompt_preset(json.loads(Path(path).read_text(encoding='utf-8-sig')))
        return None

    def import_selected_prompts(self):
        index, job = self.selected_job()
        prompts = self.choose_prompt_preset(self.window)
        if prompts is None:
            return
        _, _, _, settings = session_inputs({**JOB_DEFAULTS, **job})
        updated = compose_session(job, *prompts, settings)
        count = job.get('count', 100)
        if count != updated['count']:
            if not 1 <= count <= 148:
                raise ValueError('このプリセットを読み込むには、枚数を1～148枚に設定してください。')
            updated['count'] = count
            updated['variants'] = updated['variants'][:count]
            updated.pop('trial_blocks', None)
        self.jobs[index] = updated
        self.refresh_list(index)

    def dialog(self, title, width, height):
        window = LocalizedToplevel(self.window)
        window.title(title)
        scale = max(1, window.winfo_fpixels('1i') / 96)
        width = min(width, int(window.winfo_screenwidth() / scale) - 36)
        height = min(height, int(window.winfo_screenheight() / scale) - 80)
        window.geometry(f'{width}x{height}')
        window.minsize(round(min(width, 740) * scale), round(min(height, 490) * scale))
        window.transient(self.window.winfo_toplevel())
        window.grab_set()
        return window

    def show_json_guide(self):
        window = self.dialog('AI用JSON作成ガイド…', 850, 620)
        body = ttk.Frame(window, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='この文章をコピーしてAIに貼り付け、希望する生成設定を伝えてください。',
                  wraplength=690).pack(fill='x', anchor='w', pady=(0, 8))
        footer = ttk.Frame(body)
        footer.pack(side='bottom', fill='x', pady=(8, 0))
        status = tk.StringVar(window)

        def copy():
            window.clipboard_clear()
            window.clipboard_append(AI_GENERATION_PLAN_PROMPT)
            status.set(tr('クリップボードにコピーしました。'))

        ttk.Button(footer, text='AI用の文章をコピー', command=copy).pack(side='left')
        ttk.Label(footer, textvariable=status).pack(side='left', padx=8)
        ttk.Button(footer, text='閉じる', command=window.destroy).pack(side='right')
        page = ttk.Frame(body)
        page.pack(fill='both', expand=True)
        field = self.text_field(page, AI_GENERATION_PLAN_PROMPT)
        field.configure(state='disabled')

    @staticmethod
    def text_field(parent, value):
        field = tk.Text(parent, width=1, height=1, wrap='word', undo=True)
        scroll = ttk.Scrollbar(parent, orient='vertical', command=field.yview)
        field.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        field.pack(side='left', fill='both', expand=True)
        field.insert('1.0', value)
        return field

    def edit_session(self):
        index, job = self.selected_job()
        opening, fixed, experiments, defaults = session_inputs({**JOB_DEFAULTS, **job})
        window = self.dialog('148枚の構成…', 1120, 680)
        body = ttk.Frame(window, padding=10)
        body.pack(fill='both', expand=True)
        actions = ttk.Frame(body)
        actions.pack(side='bottom', fill='x', pady=(8, 0))
        panes = ttk.Frame(body)
        panes.pack(fill='both', expand=True, pady=(0, 8))
        panes.rowconfigure(0, weight=1)
        fields = []
        sections = (('先頭10行', opening), ('固定34行 × 3枚', fixed), ('数値比較4行 × 9枚', experiments))
        for column, (title, prompts) in enumerate(sections):
            panes.columnconfigure(column, weight=1, uniform='prompt')
            pane = ttk.LabelFrame(panes, text=title, padding=6)
            pane.grid(row=0, column=column, sticky='nsew', padx=3)
            fields.append(self.text_field(pane, '\n'.join(prompts)))
        values = {}
        grid = ttk.Frame(body)
        grid.pack(fill='x')
        labels = ('LoRAモデル強度 / CLIP強度', 'CFG', 'スケジューラー', 'ステップ')
        for row, (key, label) in enumerate(zip(TRIAL_FIELDS, labels)):
            ttk.Label(grid, text=label).grid(row=row, column=0, sticky='w')
            values[key] = []
            for column, value in enumerate(defaults[key], 1):
                display = ' / '.join(map(str, value)) if key == 'strength' else str(value)
                entry = ttk.Entry(grid, width=16)
                entry.insert(0, display)
                entry.grid(row=row, column=column, padx=4, pady=2)
                values[key].append(entry)
        copy_prompts = tk.BooleanVar(window)
        ttk.Checkbutton(body, text='同じプロンプトを全設定に適用', variable=copy_prompts).pack(anchor='w', pady=5)
        modes = tuple(map(tr, ('通常の設定を使う', '先頭10枚で比較（DPM++ 2MとEuler、simpleとkarrasを各5枚）',
                               '148枚で4通りを各37枚')))
        mode = 2 if job.get('sampling_cycle') else 1 if job.get('opening_sampling') else 0
        options = ttk.Frame(body)
        options.pack(fill='x', pady=(0,5))
        ttk.Label(options, text='サンプラーとスケジューラーの比較').pack(side='left', padx=(0,6))
        sampling_mode = ttk.Combobox(options, values=modes, state='readonly', width=43)
        sampling_mode.pack(side='left')
        sampling_mode.current(mode)
        sampling_notice = ttk.Label(body, wraplength=760)
        sampling_notice.pack(anchor='w')

        def update_sampling_options(_event=None):
            balanced = sampling_mode.current() == 2
            sampling_notice.configure(text=tr('4通りを使う場合、末尾のスケジューラー指定は上書きされます。') if balanced else '')
            for entry in values['scheduler']:
                entry.configure(state='disabled' if balanced else 'normal')

        sampling_mode.bind('<<ComboboxSelected>>', update_sampling_options)
        update_sampling_options()

        def prompt_lines():
            return [[line.strip() for line in field.get('1.0', 'end-1c').splitlines() if line.strip()]
                    for field in fields]

        def import_preset():
            sections = self.choose_prompt_preset(window)
            if sections is not None:
                for field, lines in zip(fields, sections, strict=True):
                    field.replace('1.0', 'end-1c', '\n'.join(lines))

        def export_preset():
            value = prompt_preset(*prompt_lines())
            path = filedialog.asksaveasfilename(
                parent=window, defaultextension='.json', initialfile='fixed-prompts.json',
                filetypes=[(tr('固定プロンプト設定'), '*.json')],
            )
            if path:
                atomic_json(Path(path), value)

        def handle_preset(action):
            try:
                action()
            except (OSError, ValueError) as error:
                messagebox.showerror('固定プロンプト設定', str(error), parent=window)

        def apply():
            try:
                prompts = prompt_lines()
                cast = {'strength': lambda s: tuple(map(float, s.split('/'))), 'cfg': float,
                        'scheduler': str, 'steps': int}
                settings = {key: [cast[key](entry.get().strip()) for entry in entries]
                            for key, entries in values.items()}
                if any(len(pair) != 2 for pair in settings['strength']) or not all(settings['scheduler']):
                    raise ValueError('LoRAモデル強度、CLIP強度、スケジューラーを確認してください。')
                jobs = list(self.jobs)
                jobs[index] = compose_session(job, *prompts, settings)
                mode = sampling_mode.current()
                if mode == 1:
                    jobs[index].setdefault('opening_sampling', opening_sampling_comparison())
                else:
                    jobs[index].pop('opening_sampling', None)
                if mode == 2:
                    jobs[index].setdefault('sampling_cycle', balanced_sampling_comparison())
                else:
                    jobs[index].pop('sampling_cycle', None)
                if copy_prompts.get():
                    for target, other in enumerate(jobs):
                        if target != index:
                            _, _, _, other_settings = session_inputs({**JOB_DEFAULTS, **other})
                            jobs[target] = compose_session(other, *prompts, other_settings)
            except (TypeError, ValueError) as error:
                messagebox.showerror('生成ワークフロー', str(error), parent=window)
                return
            self.jobs = jobs
            self.refresh_list(index)
            window.destroy()

        ttk.Button(actions, text='固定プロンプトを読み込む…',
                   command=lambda: handle_preset(import_preset)).pack(side='left', padx=(0, 5))
        ttk.Button(actions, text='固定プロンプトを書き出す…',
                   command=lambda: handle_preset(export_preset)).pack(side='left')
        ttk.Button(actions, text='適用', command=apply).pack(side='right')
