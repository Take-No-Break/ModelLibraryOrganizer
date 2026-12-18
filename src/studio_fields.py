"""Editable inputs for Studio nodes with known widget order."""
import json
import math
from dataclasses import dataclass
from pathlib import Path
from i18n import ChoiceVar, filedialog, tr, ttk

from caption_output import collect_images


@dataclass(frozen=True)
class Field:
    label: str
    variable: object
    choices: tuple = ()
    action: object = None
    button: str = '選択…'


def choose_folder(parent, var):
    folder = filedialog.askdirectory(parent=parent, mustexist=True)
    if folder:
        var.set(folder)


def make_fields(parent, fields, compact=False):
    frame = ttk.Frame(parent, padding=3 if compact else 8)
    frame.columnconfigure(1, weight=1)
    for row, field in enumerate(fields):
        ttk.Label(frame, text=field.label).grid(row=row,column=0,sticky='w',padx=(0,5),pady=2)
        if field.choices:
            control = ttk.Combobox(frame,textvariable=field.variable,values=field.choices,
                                   state='readonly',width=8)
        else:
            control = ttk.Entry(frame,textvariable=field.variable,width=8)
        control.grid(row=row,column=1,sticky='ew',pady=2)
        if field.action:
            ttk.Button(frame,text=field.button,command=lambda f=field:f.action(parent)).grid(
                row=row,column=2,padx=(4,0))
    return frame


PIXAI_THRESHOLDS = ('一般', 'キャラクター', 'スタイル', '作品', 'メタ', 'レーティング')
PIXAI_MODEL = (('モデルフォルダー','folder'), ('デバイス',('auto','cpu')))
OTHER_MODEL = (('解析モデル',('JoyCaption','CL Tagger','Taggerine')), *PIXAI_MODEL)
IMAGE_LIST = (('画像フォルダー','images'),)
OTHER_SETTINGS = (('CL Tagger 閾値','float'), ('Taggerine 閾値','float'),
                  ('JoyCaption 指示','text'), ('最大トークン数','int'))
WIDGETS = {
    'OrganizerPixAICaptionBatch': (*IMAGE_LIST,*PIXAI_MODEL,*[(k,'float') for k in PIXAI_THRESHOLDS]),
    'OrganizerImagePaths': IMAGE_LIST,
    'OrganizerPixAIModel': PIXAI_MODEL,
    'OrganizerPixAIThresholds': tuple((k,'float') for k in PIXAI_THRESHOLDS),
    'OrganizerCaptionBatch': (*IMAGE_LIST,*OTHER_MODEL,*OTHER_SETTINGS),
    'OrganizerCaptionModel': OTHER_MODEL,
    'OrganizerCaptionSettings': OTHER_SETTINGS,
    'OrganizerSaveCaptionTXT': (('TXT を保存',('オン','オフ')), ('保存フォルダー','folder')),
    'LocalCaptionModel': (('解析モデル','text'), ('デバイス',('auto','cpu'))),
    'CaptionModelSelect': (('解析モデル','text'), ('デバイス','text'), ('保存サブフォルダー','text')),
    'PixAIListFiles': (('画像フォルダー','folder'),),
    'PixAITaggerFolder': (('画像フォルダー','folder'),),
    'PixAITaggerV1Local': (('モデルフォルダー','folder'),),
    'CaptionFolderHardlinks': (('画像フォルダー','folder'),),
    'CaptionModelSpecificControls': (*[(k,'float') for k in PIXAI_THRESHOLDS],('JoyCaption 指示','text'),('最大トークン数','int')),
    'CaptionExplicitSettings': (*[(k,'float') for k in PIXAI_THRESHOLDS],*OTHER_SETTINGS),
}


class SavedFields:
    """Keep original JSON untouched and stage only changes to supported widgets."""
    def __init__(self, parent, graph):
        import tkinter as tk
        self.parent = parent
        self.graph = graph
        self.nodes = {}
        if graph.get('api'):
            return
        for node in graph['nodes']:
            values = node.get('widgets_values')
            schema = WIDGETS.get(node['type'])
            if not schema or not isinstance(values,list):
                continue
            fields = []
            for index, (label, kind) in enumerate(schema[:len(values)]):
                original = values[index]
                value = self.display_value(original, kind)
                variable=ChoiceVar if isinstance(original,bool) else tk.StringVar
                fields.append((index,kind,variable(parent,value=value),value,label))
            if fields:
                self.nodes[str(node['id'])] = fields

    @staticmethod
    def display_value(value, kind):
        if kind == 'images':
            try:
                paths = json.loads(value)
                if isinstance(paths,list) and paths and all(isinstance(p,str) for p in paths):
                    folders = {str(Path(p).parent) for p in paths}
                    return folders.pop() if len(folders)==1 else ''
            except (TypeError, ValueError):
                pass
            return ''
        if isinstance(value,bool):
            return 'オン' if value else 'オフ'
        return str(value)

    def fields(self, node):
        result = []
        for _,kind,var,_,label in self.nodes.get(str(node['id']),[]):
            action = None
            if kind in ('images','folder'):
                action = lambda parent,v=var:choose_folder(parent,v)
            result.append(Field(label,var,kind if isinstance(kind,tuple) else (),action))
        return result

    def apply(self, graph):
        import copy
        draft = copy.deepcopy(graph)
        for node in draft['nodes']:
            for index,kind,var,initial,label in self.nodes.get(str(node['id']),[]):
                value = var.get()
                if value == initial:
                    continue
                if kind=='images':
                    folder = Path(value.strip())
                    if not folder.is_absolute() or not folder.is_dir():
                        raise ValueError('画像フォルダーの絶対パスを指定してください。')
                    images = collect_images(folder)
                    if not images:
                        raise ValueError('画像フォルダーに対象画像がありません。')
                    value = json.dumps(images,ensure_ascii=False)
                elif isinstance(node['widgets_values'][index],bool):
                    value = value=='オン'
                elif kind=='float':
                    value = float(value)
                    if not math.isfinite(value) or not 0<=value<=1:
                        raise ValueError(f'{label}の値は 0～1 で指定してください。')
                elif kind=='int':
                    value = int(value)
                    if not 1<=value<=4096:
                        raise ValueError(f'{label}は 1～4096 で指定してください。')
                node['widgets_values'][index] = value
        return draft
