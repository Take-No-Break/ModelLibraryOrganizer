"""Validate a user-selected destination without changing any model files."""
from pathlib import Path
from core import CATEGORIES, safe_tree, snapshot, header, digest


def manual_destination(row, root, folder, kind, links=(), url=''):
    root = Path(root).resolve()
    source = Path(row['source'])
    if row.get('decision') == '実行済み':
        raise ValueError('実行済み項目は再調査してください。')
    if not row.get('snapshot') or not safe_tree(source) or snapshot(source) != row['snapshot']:
        raise ValueError('調査後に変更されています。再調査してください: ' + source.name)
    if kind not in CATEGORIES:
        raise ValueError('モデルの種類を選択してください。')
    if not str(folder).strip():
        raise ValueError('保存先フォルダーを選択してください。')
    destination = (Path(folder).resolve() / source.name).resolve()
    if not destination.is_relative_to(root) or destination == root:
        raise ValueError('保存先はmodels内を指定してください')
    if destination != source.resolve() and destination.is_relative_to(source.resolve()):
        raise ValueError('フォルダー自身の内部へ移動できません')
    if destination.exists() and destination != source.resolve():
        raise ValueError('保存先は既に存在します')
    targets = []
    for value in links:
        if not value.strip():
            continue
        target = (root / value.strip() / source.name).resolve()
        if not target.is_relative_to(root) or target == root:
            raise ValueError('リンク先はmodels内を指定してください')
        if target in targets or target in (destination, source.resolve()):
            raise ValueError('リンク先が重複しています')
        if target.exists():
            raise ValueError('リンク先は既に存在します')
        targets.append(target)
    if row.get('bundle') and targets:
        raise ValueError('フォルダーのハードリンクは作成できません')
    if url and not url.startswith(('https://', 'http://')):
        raise ValueError('配布元URLはhttps:// または http://で入力してください')
    # Recovery from lookup/destination errors must not bypass local file validation.
    sha = row.get('sha', '')
    if row.get('blocked') and not row.get('bundle'):
        if source.suffix.lower() in {'.safetensors', '.sft'}:
            header(source)
        actual = digest(source)
        if sha and sha != actual:
            raise ValueError('調査後に変更されています。再調査してください: ' + source.name)
        sha = actual
    if snapshot(source) != row['snapshot']:
        raise ValueError('調査後に変更されています。再調査してください: ' + source.name)
    evidence = row.get('evidence', '')
    if row.get('blocked'):
        evidence = 'Previous scan error: ' + evidence
    evidence += ' / User-selected destination; source identification is unchanged.'
    return dict(destination=str(destination), links=[str(p) for p in targets], kind=kind,
                url=url, sha=sha, blocked=False, confidence='ユーザー指定', evidence=evidence,
                decision='保留' if destination != source.resolve() or targets else '変更なし')

from locales import CATALOG
CATALOG['en'].update({
    '保存先未設定（行をダブルクリック）': 'Destination not set (double-click the row)',
    'モデルの種類を選択してください。': 'Select the model type.',
    '保存先フォルダーを選択してください。': 'Choose a destination folder.',
    'リンク先が重複しています': 'Duplicate hard-link destination.',
    'リンク先は既に存在します': 'The hard-link destination already exists.',
    '実行済み項目は再調査してください。': 'Scan completed items again before editing.',
    '調査エラー: ': 'Scan error: ',
    '保存先を手動設定できます。ファイルの安全性を確認してから移動案に戻します。': 'You can choose a destination manually. Local file validation must pass before this becomes a move proposal.',
    '保存先の設定が必要です': 'Choose a destination first',
    '行を選択して「保存先・リンクを変更…」、または行をダブルクリックして保存先を設定できます。設定後、移動案を確認して整理します。': 'Select a row and click Edit destination / links, or double-click the row. Set the destination, then review and approve the move.',
    '保存先未設定またはエラーの行があります。行を1つ選択し、「保存先・リンクを変更…」またはダブルクリックで保存先を設定してください。': 'Some rows have no destination or a scan error. Select one row, then click Edit destination / links or double-click it to choose a destination.',
})
CATALOG['pt-BR'].update({
    '保存先未設定（行をダブルクリック）': 'Destino não definido (clique duas vezes no item)',
    'モデルの種類を選択してください。': 'Selecione o tipo de modelo.',
    '保存先フォルダーを選択してください。': 'Selecione a pasta de destino.',
    'リンク先が重複しています': 'O destino do link está duplicado.',
    'リンク先は既に存在します': 'O destino do link já existe.',
    '実行済み項目は再調査してください。': 'Verifique novamente os itens já processados antes de editá-los.',
    '調査エラー: ': 'Erro de verificação: ',
    '保存先を手動設定できます。ファイルの安全性を確認してから移動案に戻します。': 'Você pode escolher o destino manualmente. O arquivo precisa passar pela validação para voltar à lista de propostas.',
    '保存先の設定が必要です': 'Defina a pasta de destino',
    '行を選択して「保存先・リンクを変更…」、または行をダブルクリックして保存先を設定できます。設定後、移動案を確認して整理します。': 'Selecione um item e clique em Editar destino e links, ou clique duas vezes no item. Defina o destino e revise a proposta antes de organizar.',
    '保存先未設定またはエラーの行があります。行を1つ選択し、「保存先・リンクを変更…」またはダブルクリックで保存先を設定してください。': 'Há itens com erro ou sem destino. Selecione um item e use Editar destino e links, ou clique duas vezes no item para definir o destino.',
})
