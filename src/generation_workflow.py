"""Comparison sessions and the on-disk history of managed generation runs."""

from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import re
import sqlite3
from statistics import mean


OPENING_COUNT = 10
FIXED_BLOCKS = 34
BLOCK_SIZE = 3
TRIAL_GROUPS = 4
BASE_COUNT = OPENING_COUNT + FIXED_BLOCKS * BLOCK_SIZE
SESSION_COUNT = BASE_COUNT + TRIAL_GROUPS * BLOCK_SIZE ** 2
TRIAL_FIELDS = ('strength', 'cfg', 'scheduler', 'steps')
RUN_ID = re.compile(r'[a-f0-9]{12}')
PRESET_KIND = 'mlo-fixed-prompts'
PRESET_SECTIONS = ('opening', 'fixed_blocks', 'comparison_prompts')

def opening_sampling_comparison():
    return [
        {'sampler': 'dpmpp_2m' if index % 2 == 0 else 'euler',
         'scheduler': 'simple' if index < OPENING_COUNT // 2 else 'karras'}
        for index in range(OPENING_COUNT)
    ]


def balanced_sampling_comparison():
    return [
        {'sampler': 'dpmpp_2m', 'scheduler': 'simple'},
        {'sampler': 'euler', 'scheduler': 'karras'},
        {'sampler': 'dpmpp_2m', 'scheduler': 'karras'},
        {'sampler': 'euler', 'scheduler': 'simple'},
    ]


def prompt_preset(opening, fixed, experiments):
    value = {'kind': PRESET_KIND, 'version': 1}
    value.update(zip(PRESET_SECTIONS, (opening, fixed, experiments)))
    read_prompt_preset(value)
    return value


def read_prompt_preset(value):
    if not isinstance(value, dict) or value.get('kind') != PRESET_KIND or type(value.get('version')) is not int or value['version'] != 1:
        raise ValueError('MLOの固定プロンプト設定（形式 version 1）を選んでください。')
    sections = [value.get(key) for key in PRESET_SECTIONS]
    for entries, count in zip(sections, (OPENING_COUNT, FIXED_BLOCKS, TRIAL_GROUPS), strict=True):
        if not isinstance(entries, list) or len(entries) != count or any(
            not isinstance(item, str) or not item.strip() or '\n' in item or '\r' in item for item in entries
        ):
            raise ValueError('先頭10行、固定34行、数値比較4行を入力してください。')
    if len({line.strip().casefold() for line in sections[0]}) != OPENING_COUNT:
        raise ValueError('先頭10枚には異なるプロンプトを指定してください。')
    return sections


def default_trials(job):
    model, clip = job['strength_model'], job['strength_clip']
    strength = [(value, clip * value / model if model else value) for value in (.2, .4)]
    if not model:
        strength = [(0, value) for value in (.2, .4)]
    strength.append((model, clip))
    return {
        'strength': strength,
        'cfg': [1.0, 1.25, 1.5] if job.get('diffusion_family') == 'anima' else [4.0, 5.0, 6.0],
        'scheduler': ['simple', 'normal', 'sgm_uniform'] if job.get('diffusion_family') == 'anima'
        else ['karras', 'normal', 'simple'],
        'steps': [8, 10, 12] if job.get('diffusion_family') == 'anima' else [18, 24, 30],
    }


def compose_session(job, opening, fixed, experiments, values):
    if (len(opening), len(fixed), len(experiments)) != (OPENING_COUNT, FIXED_BLOCKS, TRIAL_GROUPS):
        raise ValueError('先頭10行、固定34行、数値比較4行を入力してください。')
    if len({prompt.strip().casefold() for prompt in opening}) != OPENING_COUNT:
        raise ValueError('先頭10枚には異なるプロンプトを指定してください。')
    result = deepcopy(job)
    result['count'] = SESSION_COUNT
    result['variants'] = [*opening, *(prompt for prompt in fixed for _ in range(BLOCK_SIZE)),
                          *(prompt for prompt in experiments for _ in range(BLOCK_SIZE ** 2))]
    result.pop('variant_seed_stride', None)
    result['trial_blocks'] = []
    for group, field in enumerate(TRIAL_FIELDS):
        if len(values[field]) != BLOCK_SIZE or len(set(values[field])) != BLOCK_SIZE:
            raise ValueError('各数値比較には異なる3つの設定を指定してください。')
        offset = BASE_COUNT + group * BLOCK_SIZE ** 2
        for value in values[field]:
            setting = dict(zip(('strength_model', 'strength_clip'), value)) if field == 'strength' else {field: value}
            result['trial_blocks'].append({'seed_offset': offset, **setting})
    return result


def session_inputs(job):
    variants = job.get('variants', [])
    opening = variants[:OPENING_COUNT]
    fixed = variants[OPENING_COUNT:BASE_COUNT:BLOCK_SIZE]
    experiments = variants[BASE_COUNT::BLOCK_SIZE ** 2][:TRIAL_GROUPS]
    values = default_trials(job)
    trials = job.get('trial_blocks', [])
    if len(trials) == TRIAL_GROUPS * BLOCK_SIZE:
        for group, field in enumerate(TRIAL_FIELDS):
            blocks = trials[group * BLOCK_SIZE:(group + 1) * BLOCK_SIZE]
            if field == 'strength' and all({'strength_model', 'strength_clip'} <= block.keys() for block in blocks):
                values[field] = [(block['strength_model'], block['strength_clip']) for block in blocks]
            elif all(field in block for block in blocks):
                values[field] = [block[field] for block in blocks]
    return opening, fixed, experiments, values


def run_folder(output, run_id):
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise ValueError('Invalid generation run identifier.')
    return Path(output) / 'MLO-runs' / run_id


def record_output(output, state, filename, prompt_id, graph):
    folder = run_folder(output, state['run_id'])
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with closing(sqlite3.connect(folder / 'settings.sqlite3')) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS images (
                filename TEXT PRIMARY KEY, cycle INTEGER, job INTEGER, image INTEGER,
                prompt_id TEXT, graph TEXT, UNIQUE (cycle, job, image))''')
            db.execute('INSERT INTO images VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (filename) DO NOTHING',
                       (filename, state['cycle'], state['job_index'] + 1, state['image_index'] + 1,
                        prompt_id, json.dumps(graph, ensure_ascii=False)))
    except sqlite3.Error as error:
        raise RuntimeError(f'Could not record the generation settings: {error}') from error


def read_registry(folder, query, params):
    database = folder / 'settings.sqlite3'
    if not database.is_file():
        return []
    try:
        with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as db:
            return db.execute(query, params).fetchall()
    except sqlite3.Error as error:
        raise RuntimeError(f'Could not read the generation settings: {error}') from error


def lookup_output(output, filename):
    match = re.search(r'__run-([a-f0-9]{12})__c\d+_j\d+_i\d+_[a-f0-9]{8}_\d{5,}_\.png$', filename)
    if not match:
        return None
    rows = read_registry(run_folder(output, match[1]).resolve(),
                         'SELECT prompt_id, graph FROM images WHERE filename = ?', (filename,))
    if rows:
        prompt_id, graph = rows[0]
        return {'filename': filename, 'prompt_id': prompt_id, 'workflow': json.loads(graph)}
    return None


def generation_intervals(output, state, limit=20):
    """Measure consecutive saves in the current set using filenames and timestamps only."""
    run_id = state.get('run_id')
    if not run_id:
        return {}
    folder = run_folder(output, run_id).resolve()
    cycle, job = state['cycle'], state['job_index'] + 1
    last = state.get('last_file')
    if state.get('image_index', 0) < 2 and last:
        match = re.search(r'__c(\d+)_j(\d+)_i\d+_', Path(last).name)
        if match:
            cycle, job = map(int, match.groups())
    rows = read_registry(
        folder, 'SELECT image, filename, graph FROM images WHERE cycle = ? AND job = ? ORDER BY image DESC LIMIT ?',
        (cycle, job, limit + 1),
    )
    label = f'c{cycle:03d}_j{job:03d}'
    locations = (Path(output), folder / label, folder / f'.{label}.staging')
    intervals = {'overall': [], 'same': [], 'changed': []}
    previous = None
    for index, filename, graph_json in reversed(rows):
        if Path(filename).name != filename:
            continue
        for location in locations:
            try:
                stamp = (location / filename).stat().st_mtime_ns
                break
            except FileNotFoundError:
                continue
        else:
            previous = None
            continue
        graph = json.loads(graph_json)
        prompts = tuple(node['inputs']['text'] for node in graph.values()
                        if node.get('class_type') == 'CLIPTextEncode')
        if previous and index == previous[0] + 1 and stamp > previous[1]:
            seconds = (stamp - previous[1]) / 1_000_000_000
            intervals['overall'].append(seconds)
            category = 'same' if prompts == previous[2] else 'changed'
            intervals[category].append(seconds)
        previous = index, stamp, prompts
    return {name: (mean(values), len(values)) for name, values in intervals.items() if values}


def publish_output(output, state):
    folder = run_folder(output, state['run_id']).resolve()
    info = state['package_pending']
    cycle, job = info['cycle'], info['job']
    records = read_registry(folder, 'SELECT image, filename FROM images WHERE cycle = ? AND job = ? ORDER BY image',
                            (cycle, job))
    if [index for index, _ in records] != list(range(1, info['count'] + 1)):
        raise RuntimeError('The output folder cannot be finalized until all recorded images are present.')
    for index, name in records:
        marker = f"__run-{state['run_id']}__c{cycle:03d}_j{job:03d}_i{index:03d}_"
        if Path(name).name != name or marker not in name:
            raise ValueError('A recorded filename does not belong to this run and set.')
    name = f'c{cycle:03d}_j{job:03d}'
    staging = folder / f'.{name}.staging'
    finished = folder / name
    if finished.exists():
        if staging.exists() or not all((finished / name).is_file() for _, name in records):
            raise RuntimeError(f'The completed set conflicts with an existing folder: {finished}')
        return finished
    staging.mkdir(exist_ok=True)
    for _, name in records:
        original, destination = Path(output) / name, staging / name
        if original.is_file() == destination.is_file():
            raise RuntimeError(f'Expected exactly one copy of {name} before finalizing the set.')
    for _, name in records:
        original, destination = Path(output) / name, staging / name
        if not destination.exists():
            original.rename(destination)
    staging.rename(finished)
    return finished
