"""Local model inventory and portable, standard-node comparison workflows."""
import math
import re
import uuid
from pathlib import Path


def inventory(folder, root):
    folder, root = Path(folder).resolve(strict=True), Path(root).resolve(strict=True)
    folder.relative_to(root)
    return sorted((p for p in folder.rglob('*') if p.is_file() and p.suffix.lower() in ('.safetensors', '.ckpt')
                   and p.resolve().is_relative_to(root)), key=lambda p: str(p).casefold())


def build_comparison(checkpoints, checkpoint_root, lora, lora_root, positive, negative,
                     width=896, height=896, seed=20261120, steps=22, cfg=5.0,
                     strength_model=.6, strength_clip=.6, sampler='euler', scheduler='karras',
                     output='Checkpoint Comparison'):
    root = Path(checkpoint_root).resolve(strict=True)
    names = [str(Path(p).resolve(strict=True).relative_to(root)) for p in checkpoints]
    lora = str(Path(lora).resolve(strict=True).relative_to(Path(lora_root).resolve(strict=True)))
    if len(names) < 2 or len(set(names)) != len(names):
        raise ValueError('異なるチェックポイントを2つ以上選択してください。')
    if not positive.strip():
        raise ValueError('ポジティブプロンプトを入力してください。')
    if not all(type(v) is int and 16 <= v <= 16384 and v % 8 == 0 for v in (width, height)):
        raise ValueError('幅・高さは16〜16384の8の倍数で指定してください。')
    if type(seed) is not int or not 0 <= seed <= 0xffffffffffffffff or type(steps) is not int or not 1 <= steps <= 10000:
        raise ValueError('シードまたはステップ数を確認してください。')
    if not all(math.isfinite(v) for v in (cfg, strength_model, strength_clip)) or not 0 <= cfg <= 100:
        raise ValueError('CFG・LoRA強度を確認してください。')
    if not all(-20 <= v <= 20 for v in (strength_model, strength_clip)):
        raise ValueError('LoRA強度は-20〜20で指定してください。')
    output = output.strip().replace('\\', '/')
    if not output or output.startswith('/') or ':' in output or '..' in output.split('/'):
        raise ValueError('画像保存先はComfyUI出力先からの相対フォルダーで指定してください。')
    rows = [dict(checkpoint=name,lora=lora,strength_model=strength_model,strength_clip=strength_clip,
                 sampler=sampler,scheduler=scheduler,steps=steps,cfg=cfg,seed=seed,name=name) for name in names]
    return render_rows(rows, positive, negative, width, height, output)


def render_rows(rows, positive, negative, width, height, output='MLO-Comparison'):
    nodes, links = [], []

    def node(kind, title, xy, size, values=(), inputs=(), outputs=()):
        idx = len(nodes)+1
        ports = []
        for name, typ, parent, slot in inputs:
            lid = len(links)+1
            links.append([lid, parent, slot, idx, len(ports), typ])
            nodes[parent-1]['outputs'][slot]['links'].append(lid)
            ports.append(dict(name=name, type=typ, link=lid))
        for name, typ, _ in values:
            ports.append(dict(name=name, type=typ, link=None, widget={'name':name}))
        widget_values = []
        for key, _, value in values:
            widget_values.append(value)
            if key == 'seed': widget_values.append('fixed')
        nodes.append(dict(id=idx, type=kind, title=title, pos=xy, size=size, flags={}, order=idx-1, mode=0,
                          inputs=ports, outputs=[dict(name=n, type=t, links=[]) for n,t in outputs],
                          properties={'Node name for S&R':kind}, widgets_values=widget_values))
        return idx

    pos = node('PrimitiveStringMultiline','共通 ＋ ポジティブ',[35,80],[410,150],[('value','STRING',positive)],outputs=[('STRING','STRING')])
    neg = node('PrimitiveStringMultiline','共通 − ネガティブ',[475,80],[410,150],[('value','STRING',negative)],outputs=[('STRING','STRING')])
    latent = node('EmptyLatentImage','共通サイズ',[920,80],[280,110],
                  [('width','INT',width),('height','INT',height),('batch_size','INT',1)],outputs=[('LATENT','LATENT')])
    groups = [dict(id=1,title='共通プロンプト・サイズ',bounding=[15,25,1220,240],color='#52799b',flags={})]
    for i, row in enumerate(rows,1):
        checkpoint, lora = row['checkpoint'], row['lora']
        sampler, scheduler, steps, cfg, seed = (row[k] for k in ('sampler','scheduler','steps','cfg','seed'))
        strength_model, strength_clip = row['strength_model'], row['strength_clip']
        y, tag = 355+(i-1)*420, f'{i:02}'
        ckpt = node('CheckpointLoaderSimple',checkpoint,[35,y],[340,90],[('ckpt_name','COMBO',checkpoint)],
                    outputs=[('MODEL','MODEL'),('CLIP','CLIP'),('VAE','VAE')])
        patch = ckpt if lora == '(base)' else node('LoraLoader','LoRA',[405,y],[330,135],
                     [('lora_name','COMBO',lora),('strength_model','FLOAT',strength_model),('strength_clip','FLOAT',strength_clip)],
                     [('model','MODEL',ckpt,0),('clip','CLIP',ckpt,1)],[('MODEL','MODEL'),('CLIP','CLIP')])
        encoders = []
        for text, title, dy in [(pos,'＋ 共通',0),(neg,'− 共通',135)]:
            enc = node('CLIPTextEncode',title,[775,y+dy],[245,90],inputs=[('clip','CLIP',patch,1),('text','STRING',text,0)],outputs=[('CONDITIONING','CONDITIONING')])
            nodes[enc-1]['inputs'][1]['widget']={'name':'text'}
            nodes[enc-1]['widgets_values']=['']
            encoders.append(enc)
        sample = node('KSampler','同条件で生成',[1060,y],[280,280],
                      [('seed','INT',seed),('steps','INT',steps),('cfg','FLOAT',cfg),('sampler_name','COMBO',sampler),('scheduler','COMBO',scheduler),('denoise','FLOAT',1.0)],
                      [('model','MODEL',patch,0),('positive','CONDITIONING',encoders[0],0),('negative','CONDITIONING',encoders[1],0),('latent_image','LATENT',latent,0)],[('LATENT','LATENT')])
        decode = node('VAEDecode','内蔵 VAE',[1380,y],[240,80],inputs=[('samples','LATENT',sample,0),('vae','VAE',ckpt,2)],outputs=[('IMAGE','IMAGE')])
        stem = re.sub(r'[<>:"/\\|?*%\x00-\x1f]', '_', Path(checkpoint).stem + '_' + row['name'])[:80]
        node('SaveImage',f'{tag} 保存',[1380,y+125],[280,190],[('filename_prefix','STRING',f'{output}/{tag}_{stem}')],
             [('images','IMAGE',decode,0)],[('images','IMAGE')])
        groups.append(dict(id=i+1,title=f"{tag}  {row['name']}",bounding=[15,y-50,1665,390],color='#4c7c70',flags={}))
    return dict(id=str(uuid.uuid4()),revision=0,last_node_id=len(nodes),last_link_id=len(links),nodes=nodes,links=links,
                groups=groups,config={},extra={'ds':{'scale':.72,'offset':[20,20]}},version=.4)
