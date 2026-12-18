"""Workflow catalog and controlled one-variable experiments. No image access."""
import json
import math
import os
import re
from pathlib import Path
from checkpoint_comparison import render_rows
from continuous_generation import MAX_SEED

BASE = '(base)'
RECIPES = {
    'ckpt': ('チェックポイント比較','同じプロンプト・シード・LoRAで、チェックポイントごとの描写を比べます。'),
    'lora': ('LoRA 比較','ベースモデルと強度を固定し、LoRAだけを交換。比較用に未適用の1枚も加えられます。'),
    'strength': ('LoRA 強度比較','同じ組み合わせで MODEL と CLIP の強度を段階的に変更。0 で未適用の状態を確認できます。'),
    'sampler': ('サンプラー比較','シード・ステップ・スケジューラーを固定してサンプリング方式を比べます。'),
    'cfg': ('CFG 比較','プロンプトへの追従の強さを変え、構図や色への影響を確認します。'),
    'steps': ('ステップ数比較','ステップ数だけを変え、細部の変化と処理時間のバランスを調べます。'),
    'folder': ('フォルダ解析 → 一括生成','直下の画像を自然順に一括解析。結果を確認してから、1件ずつ生成キューへ渡します。'),
}
DEFAULT_SERIES={'strength':'0, 0.3, 0.6, 0.9','sampler':'euler, dpmpp_2m, dpmpp_2m_sde','cfg':'3, 5, 7','steps':'12, 22, 32'}
SIZES=['896 × 896','1024 × 1024','1280 × 720','720 × 1280','1152 × 864','864 × 1152','1216 × 832','832 × 1216','832 × 1040']
def read_graph(path):
    if path.stat().st_size > 32*1024*1024:
        raise ValueError('32 MB を超えています')
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(obj,dict):return None
    if isinstance(obj.get('nodes'),list) and obj['nodes'] and all(isinstance(n,dict) and 'id' in n and isinstance(n.get('type'),str) for n in obj['nodes']):
        return obj
    api=obj.get('prompt',obj)
    if not isinstance(api,dict) or not api or not all(isinstance(n,dict) and 'class_type' in n and isinstance(n.get('inputs'),dict) for n in api.values()):return None
    nodes=[];links=[];depth={};level={}
    for key,n in api.items():
        ports=[]
        for name,v in n['inputs'].items():
            if isinstance(v,list) and len(v)==2 and str(v[0]) in api and type(v[1])==int:
                links.append([len(links)+1,str(v[0]),v[1],key,len(ports),'*'])
                ports.append({'name':name,'link':len(links)})
        nodes.append(dict(id=key,type=n['class_type'],inputs=ports))
    for _ in range(min(len(nodes),64)):
        before=dict(depth)
        for _,src,_,dst,_,_ in links:depth[dst]=max(depth.get(dst,0),1+depth.get(src,0))
        if before==depth:break
    for n in nodes:
        k=depth.get(n['id'],0)
        n['pos']=[k*355,level.get(k,0)*195];level[k]=level.get(k,0)+1
    return dict(nodes=nodes,links=links,api=True,prompt=api)

def catalog(*sources):
    found=[];errors=[]
    for base in dict.fromkeys(Path(s) for s in sources if s):
        if not base.is_dir():continue
        for here,sub,names in os.walk(base):
            sub[:]=sorted(n for n in sub if not (Path(here)/n).is_symlink() and not (Path(here)/n).is_junction())
            for name in sorted(names):
                path=Path(here)/name
                if path.suffix.lower()!='.json' or '.bak.' in name.lower() or path.is_symlink():continue
                try:
                    graph=read_graph(path)
                    if graph:
                        folder=str(path.parent.relative_to(base))
                        found.append((folder if folder!='.' else 'Workflows',path,graph))
                except (OSError,ValueError,TypeError,RecursionError) as e:errors.append(f'{path.name}  {e}')
    return found,errors

def describe(graph):
    types={n['type'] for n in graph['nodes']}
    def has(s):return any(s.lower() in t.lower() for t in types)
    if has('ComparisonCheckpoint'):return '比較','1つのプロンプトを複数のチェックポイントに分岐。各モデルの最新・前回・前々回を表示します。'
    if any('local_checkpoint_comparison_builder' in (n.get('properties') or {}) for n in graph['nodes']):return '比較','選択したモデルから比較用のワークフローを作成します。'
    if has('QwenImageEdit'):return '画像編集','参照画像と指示文を使って衣装やディテールを編集します。'
    if has('ControlNet') or has('ControlImage'):return '画像編集','参照画像の構造や輪郭を条件に加えて生成します。'
    cap=any(has(k) for k in ['Caption','PixAI','Tagger'])
    gen=has('Sampler') or has('SaveImage')
    if cap and gen:return '解析＋生成','画像からテキストを抽出し、生成用のプロンプトとして使用します。'
    if cap:
        batch=any(has(k) for k in ('Folder','ListFiles','Batch','ImagePaths'))
        return ('一括解析','複数の画像からタグや説明文を抽出します。') if batch else ('画像解析','参照画像を解析し、タグや説明文を確認します。')
    if has('Batch') or has('promptLine') or sum(n['type']=='KSampler' for n in graph['nodes'])>1:return '一括生成','複数のプロンプトや生成条件をまとめて処理します。'
    if has('LoadImage') and gen:return '画像編集','画像とテキストを入力にして、画像を生成・加工します。'
    if gen:return '画像生成','モデル、プロンプト、サンプリング条件を使って画像を生成します。'
    return '補助','処理の内容はノードを選択して確認できます。'

def author(graph):
    for obj in (graph,graph.get('extra'),graph.get('metadata')):
        if isinstance(obj,dict):
            for k in ('author','creator','by'):
                v=obj.get(k)
                if isinstance(v,str) and v.strip():return v.strip()[:70]
    return ''

def report_rows(report):
    rows=report.get('items') if isinstance(report,dict) else None
    if not rows or not isinstance(rows,list) or report.get('count')!=len(rows):raise ValueError('解析レポートの件数が一致しません。')
    for i,row in enumerate(rows,1):
        if not isinstance(row,dict) or not all(isinstance(row.get(k),str) and row[k].strip() for k in ('source','positive')):
            raise ValueError(f'{i} 件目の元画像名またはプロンプトが空です。')
    return rows

def caption_inputs(folder, backend, model_root):
    from caption_output import collect_images
    from template_generator import resolve_model_folder
    if not folder.strip() or not Path(folder).is_absolute() or not Path(folder).is_dir():
        raise ValueError('画像フォルダの絶対パスを指定してください。')
    if not model_root or not Path(model_root).is_absolute():
        raise ValueError('Studio の設定で画像解析モデルフォルダーを指定してください。')
    images=collect_images(folder)
    if not images:
        raise ValueError('画像フォルダーに対象画像がありません。')
    def natural(path):
        return [int(x) if x.isdigit() else x.casefold() for x in re.split(r'(\d+)', str(Path(path).name))]
    return sorted(images,key=natural),resolve_model_folder(model_root,backend)


def caption_graph(backend, images=(), model_path=''):
    from comfy_bridge import OrganizerPixAICaptionBatch
    from template_generator import build_template
    thresholds={key.removesuffix('_threshold'): definition[1]['default']
                for key,definition in OrganizerPixAICaptionBatch.INPUT_TYPES()['required'].items()
                if key.endswith('_threshold')}
    return build_template(images,model_path,backend,False,thresholds)


def caption_request(backend, images, model_path):
    from comfy_bridge import OrganizerPixAICaptionBatch
    from comfy_bridge.other_models import OrganizerCaptionSettings
    from comfy_client import build_prompt
    if backend=='PixAI':
        fields=OrganizerPixAICaptionBatch.INPUT_TYPES()['required']
        thresholds={key.removesuffix('_threshold'): definition[1]['default']
                    for key,definition in fields.items() if key.endswith('_threshold')}
        return build_prompt(images,model_path,thresholds)
    settings={key: definition[1]['default'] for key,definition in OrganizerCaptionSettings.INPUT_TYPES()['required'].items()}
    return {'1': {'class_type': 'OrganizerCaptionBatch', 'inputs': {
        'image_paths_json': json.dumps(images,ensure_ascii=False),
        'backend': backend,'model_path':model_path,'device':'auto',**settings}}}


def caption_report(records, images, backend):
    if not isinstance(records,list) or any(not isinstance(r,dict) for r in records):
        raise ValueError('ComfyUI から有効な解析結果が返りませんでした。')
    by_image={r.get('image'):r.get('caption') for r in records if isinstance(r.get('image'),str)}
    if len(records)!=len(images) or set(by_image)!=set(images):
        raise ValueError('ComfyUI から全画像の解析結果が返りませんでした。')
    report={'model':backend,'count':len(images),'items':[
        {'source':Path(image).name,'positive':by_image[image]} for image in images]}
    report_rows(report)
    return report

def rows_for(mode,settings,checkpoints,loras,series='',control=False,report=None):
    s=dict(settings)
    if not checkpoints or (mode!='ckpt' and len(checkpoints)!=1):raise ValueError('固定するチェックポイントを1つ選択してください。')
    if mode!='lora' and len(loras)>1:raise ValueError('共通の LoRA は1つまでです。')
    if mode=='strength' and not loras:raise ValueError('強度を比較する LoRA を選択してください。')
    for k in ('width','height','seed','steps'):s[k]=int(s[k])
    for k in ('cfg','strength_model','strength_clip'):s[k]=float(s[k])
    if any(not 16<=s[k]<=16384 or s[k]%8 for k in ('width','height')):raise ValueError('幅・高さは16～16384の8の倍数で指定します。')
    if not 0<=s['seed']<=MAX_SEED:raise ValueError('シードが範囲外です。')
    if not s['sampler'].strip() or not s['scheduler'].strip():raise ValueError('サンプラーとスケジューラーを指定してください。')
    if mode!='folder' and not s['positive'].strip():raise ValueError('共通ポジティブを入力してください。')
    s.update(checkpoint=checkpoints[0],lora=loras[0] if loras else BASE,count=1,seed_mode='fixed',variants=[],trigger='')
    if mode=='folder':
        options=report_rows(report)
    elif mode=='ckpt':options=checkpoints
    elif mode=='lora':options=([BASE] if control else [])+loras
    else:options=[x.strip() for x in re.split(r'[,、\n，]',series) if x.strip()]
    result=[];seen=set()
    for i,val in enumerate(options):
        job=dict(s)
        if mode=='folder':
            job.update(name=f"{i+1:04}  {val['source']}",positive=val['positive'].strip(),seed=(s['seed']+i)%(MAX_SEED+1))
        elif mode in ('ckpt','lora'):
            job['checkpoint' if mode=='ckpt' else 'lora']=val
            job['name']='LoRA なし' if val==BASE else Path(val).stem
        elif mode=='strength':
            job['strength_model']=job['strength_clip']=float(val)
            job['name']=f'LoRA × {val}'
        else:
            job[mode]={'steps':int,'cfg':float,'sampler':str}[mode](val)
            job['name']=f'{mode.upper()}  {val}'
        if not 0<=job['cfg']<=100 or not 1<=job['steps']<=10000 or not all(-20<=job[k]<=20 for k in ('strength_model','strength_clip')):
            raise ValueError('CFG は0～100、steps は1～10000、強度は−20～20で指定してください。')
        if job['lora']==BASE or job['strength_model']==job['strength_clip']==0:
            job.update(lora=BASE,strength_model=0.,strength_clip=0.)
        if mode!='folder':
            key=tuple(job[k] for k in ('checkpoint','lora','strength_model','strength_clip','steps','cfg','sampler'))
            if key in seen:raise ValueError('同じ条件が重複しています。値や LoRA 強度を確認してください。')
            seen.add(key)
        result.append(job)
    if mode!='folder' and len(result)<2:raise ValueError('比較対象を2つ以上指定してください。')
    return result

def diagram(rows):
    j=rows[0]
    return render_rows(rows,j['positive'],j['negative'],j['width'],j['height'])

def example(mode):
    base=dict(width=896,height=896,steps=22,seed=42,cfg=5,sampler='euler',scheduler='karras',
              strength_model=.6,strength_clip=.6,positive='Example',negative='')
    return diagram(rows_for(mode,base,['Checkpoint A','Checkpoint B'] if mode=='ckpt' else ['Checkpoint A'],
                            ['LoRA A','LoRA B'] if mode=='lora' else ['LoRA A'],DEFAULT_SERIES.get(mode,'')))
