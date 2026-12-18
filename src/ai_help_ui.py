"""Copy or save the bundled guide without collecting application data."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk, filedialog

import i18n
from i18n import LocalizedToplevel

LABELS = {
    'ja': ('AIに使い方を聞く…', 'AIに貼り付ける', 'Markdownを保存…', 'コピーしました', '閉じる'),
    'en': ('Get help from AI…', 'Copy for AI', 'Save Markdown…', 'Copied', 'Close'),
    'pt-BR': ('Pedir ajuda à IA…', 'Copiar para a IA', 'Salvar Markdown…', 'Copiado', 'Fechar'),
    'zh-CN': ('咨询 AI…', '复制给 AI', '保存 Markdown…', '已复制', '关闭'),
    'zh-TW': ('詢問 AI…', '複製給 AI', '儲存 Markdown…', '已複製', '關閉'),
    'es': ('Pedir ayuda a la IA…', 'Copiar para la IA', 'Guardar Markdown…', 'Copiado', 'Cerrar'),
    'de': ('KI um Hilfe fragen…', 'Für KI kopieren', 'Markdown speichern…', 'Kopiert', 'Schließen'),
    'th': ('ขอความช่วยเหลือจาก AI…', 'คัดลอกสำหรับ AI', 'บันทึก Markdown…', 'คัดลอกแล้ว', 'ปิด'),
}


def guide_text(topic):
    from support import VERSION
    path = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1] / 'docs')) / 'AI-GUIDE.md'
    guide = path.read_text(encoding='utf-8-sig')
    language = i18n.LANGS[i18n.LANG]
    request = (f'Use the guide below to help me with {topic}. My MLO version is {VERSION}, '
               f'and my interface language is {language}. Answer in my language. '
               'My goal is [describe what you want to do].\n\n')
    return request + guide


def add_ai_help(parent, topic, *, side='right'):
    labels = LABELS[i18n.LANG]
    button = ttk.Button(parent, text=labels[0], command=lambda: show_ai_help(parent, topic))
    button.pack(side=side, padx=4)
    return button


def show_ai_help(parent, topic):
    from display import center_popup
    from i18n import messagebox
    labels = LABELS[i18n.LANG]
    try:
        text = guide_text(topic)
    except OSError as error:
        messagebox.showerror(labels[0], str(error), parent=parent)
        return
    root = parent.winfo_toplevel()
    win = LocalizedToplevel(root)
    win.title(labels[0])
    win.transient(root)
    win.geometry('760x540')
    footer = ttk.Frame(win, padding=8)
    footer.pack(side='bottom', fill='x')
    body = ttk.Frame(win, padding=(8,8,8,0))
    body.pack(fill='both', expand=True)
    box = tk.Text(body, wrap='word')
    scroll = ttk.Scrollbar(body, command=box.yview)
    box.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    box.pack(side='left', fill='both', expand=True)
    box.insert('1.0', text)
    box.configure(state='disabled')
    status = tk.StringVar(win)

    def copy():
        win.clipboard_clear()
        win.clipboard_append(text)
        status.set(labels[3])

    def save():
        path = filedialog.asksaveasfilename(parent=win, defaultextension='.md',
                                            initialfile='MLO-AI-Guide.md', filetypes=[('Markdown','*.md')])
        if path:
            try:
                Path(path).write_text(text, encoding='utf-8')
            except OSError as error:
                messagebox.showerror(labels[2], str(error), parent=win)

    ttk.Button(footer, text=labels[1], command=copy).pack(side='left')
    ttk.Button(footer, text=labels[2], command=save).pack(side='left', padx=5)
    ttk.Label(footer, textvariable=status).pack(side='left', padx=6)
    ttk.Button(footer, text=labels[4], command=win.destroy).pack(side='right')
    center_popup(win, root)
