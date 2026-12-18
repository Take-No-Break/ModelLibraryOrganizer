"""Compare workflow requirements with a running local ComfyUI instance."""
from pathlib import PureWindowsPath

from comfy_bridge import NODE_CLASS_MAPPINGS


CANVAS_TYPES = {'Note', 'MarkdownNote', 'Reroute', 'PrimitiveNode',
                'Fast Groups Muter (rgthree)', 'Label (rgthree)'}
MODEL_INPUTS = {
    'CheckpointLoaderSimple': 'ckpt_name', 'CheckpointLoader': 'ckpt_name',
    'LoraLoader': 'lora_name', 'LoraLoaderModelOnly': 'lora_name',
    'VAELoader': 'vae_name', 'UNETLoader': 'unet_name',
    'CLIPLoader': 'clip_name', 'CLIPVisionLoader': 'clip_name',
    'ControlNetLoader': 'control_net_name', 'UpscaleModelLoader': 'model_name',
    'DualCLIPLoader': ('clip_name1', 'clip_name2'),
}


def model_id(value):
    return str(PureWindowsPath(value)).casefold()


def compare_prompts(info, prompts):
    """Validate API prompts and read the loader combo choices from the server."""
    if not isinstance(info, dict) or not info:
        raise ValueError('ComfyUI のノード一覧を取得できませんでした。')
    missing_nodes, missing_models = set(), set()
    for prompt in prompts:
        for node in prompt.values():
            kind = node['class_type']
            if kind not in info:
                missing_nodes.add(kind)
                continue
            fields = MODEL_INPUTS.get(kind, ())
            if isinstance(fields, str):
                fields = (fields,)
            meta = info[kind]
            if not isinstance(meta,dict):
                continue
            schema = meta.get('input', {})
            for field in fields:
                value = node['inputs'].get(field)
                if not isinstance(value, str) or not value:
                    continue
                definition = schema.get('required', {}).get(field) or schema.get('optional', {}).get(field)
                if definition and isinstance(definition[0], list):
                    available = {model_id(name) for name in definition[0] if isinstance(name, str)}
                    if model_id(value) not in available:
                        missing_models.add((kind, value))
    return missing_nodes, missing_models


def workflow_requirements(graph):
    if graph.get('api'):
        return graph['prompt'], set()
    prompt, canvas = {}, set()
    definitions = graph.get('definitions')
    subgraphs = {str(g.get('id')): g for g in definitions.get('subgraphs', ())
                 if isinstance(g, dict)} if isinstance(definitions, dict) else {}
    pending = list(graph.get('nodes', ()))
    visited = set()
    for node in pending:
        if not isinstance(node, dict):
            continue
        kind = node.get('type')
        if not isinstance(kind, str) or node.get('mode') in (2, 4):
            continue
        if kind in subgraphs:
            if kind not in visited:
                visited.add(kind)
                pending.extend(subgraphs[kind].get('nodes') or ())
            continue
        if kind in CANVAS_TYPES:
            canvas.add(kind)
            continue
        fields = MODEL_INPUTS.get(kind, ())
        if isinstance(fields, str):
            fields = (fields,)
        values = node.get('widgets_values') or ()
        if isinstance(values,dict):
            values = [values.get(field) for field in fields]
        ports = {p.get('name'): p for p in node.get('inputs') or () if isinstance(p, dict)}
        inputs = {field: value for field, value in zip(fields, values)
                  if not ports.get(field, {}).get('link')}
        prompt[len(prompt)] = {'class_type': kind, 'inputs': inputs}
    return prompt, canvas


def requirements_text(prompt, canvas, info=None):
    from i18n import tr

    required = sorted({node['class_type'] for node in prompt.values()})
    missing, models = compare_prompts(info, [prompt]) if info is not None else (set(), set())
    lines = [tr('必要な処理ノード ({count})').format(count=len(required))]
    for name in required:
        if info is None:
            status = tr('未照合')
        else:
            status = tr('未登録' if name in missing else '登録済み')
        meta = info.get(name) if info is not None else None
        package = meta.get('python_module', '') if isinstance(meta,dict) else ''
        if not package and name in NODE_CLASS_MAPPINGS:
            package = 'Model Library Organizer bridge'
        lines.append(f'• {name}  [{status}]' + (f'  ·  {package}' if package else ''))
    if canvas:
        lines.extend(['', tr('画面専用ノード（ComfyUI の画面で確認）'), *sorted(canvas)])
    if models:
        lines.extend(['', tr('ComfyUI の一覧にないモデル'),
                      *(f'• {value}  ({kind})' for kind,value in sorted(models))])
    if missing.intersection(NODE_CLASS_MAPPINGS):
        lines.extend(['', tr('Studio の設定から Organizer ノードを導入し、ComfyUI を再起動してください。')])
    if missing - NODE_CLASS_MAPPINGS.keys():
        lines.extend(['', tr('その他の未登録ノードは、ComfyUI Manager の不足ノード一覧や配布元で確認してください。')])
    return '\n'.join(lines)


def check_prompts(client, prompts):
    from i18n import tr

    missing, models = compare_prompts(client.request('/object_info',timeout=15), prompts)
    messages = []
    if missing:
        messages.append(tr('未登録の処理ノード')+'\n'+'\n'.join(sorted(missing)))
    if models:
        messages.append(tr('ComfyUI の一覧にないモデル')+'\n'+
                        '\n'.join(f'{name} ({kind})' for kind,name in sorted(models)))
    if missing.intersection(NODE_CLASS_MAPPINGS):
        messages.append(tr('Studio の設定から Organizer ノードを導入し、ComfyUI を再起動してください。'))
    if messages:
        raise ValueError('\n\n'.join(messages))
