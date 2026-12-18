"""Send one local ComfyUI generation at a time and persist its queue position."""

import argparse
import errno
import hashlib
import json
import math
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from glob import escape as escape_glob
from http.client import HTTPException
from pathlib import Path, PureWindowsPath
import re
from secrets import token_bytes
import shutil
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

from comfy_client import NoRedirect, base_url


VERSION = 1
PLAN_VERSIONS = (1, 2, 3, 4)
SEED_MODES = ('fixed', 'increase', 'decrease', 'randomize')
MAX_SEED = 2**64 - 1
POLL_SECONDS = 1
UNKNOWN_SECONDS = 60
DISK_RESERVE = 256 * 1024**2
DEFAULTS = {
    'count': 100, 'seed': 20261210, 'width': 832, 'height': 1040, 'steps': 24,
    'cfg': 5.0, 'sampler': 'dpmpp_2m', 'scheduler': 'karras',
    'strength_model': 0.65, 'strength_clip': 0.65, 'negative': '',
    'trigger': '', 'variants': [],
}


def _integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{field} must be an integer from {low} to {high}.')
    return value


def _number(value, low, high, field):
    if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
        raise ValueError(f'{field} must be a number from {low} to {high}.')
    return float(value)


def _text(value, field, allow_empty=False):
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f'{field} must be text.' if allow_empty else f'{field} cannot be blank.')
    return value.strip()


def _model_name(value, field):
    raw = _text(value, field)
    name = PureWindowsPath(raw)
    if not name.name or name.drive or name.root or '..' in name.parts or ':' in raw:
        raise ValueError(f'{field} must be a registered path relative to the models folder.')
    return os.sep.join(name.parts)


def _variant_index(job, image_index):
    return image_index * len(job['variants']) // job['count']


def _variant_seed_span(job, stride):
    variants = len(job['variants'])
    largest_block = (job['count'] + variants - 1) // variants
    return max(job['count'], (variants - 1) * stride + largest_block)


def _validate_sampling_choices(settings, size, field):
    if not isinstance(settings, list) or len(settings) != size:
        raise ValueError(f'{field} requires {size} sampler and scheduler pairs.')
    for entry in settings:
        if not isinstance(entry, dict) or entry.keys() != {'sampler', 'scheduler'}:
            raise ValueError(f'{field} requires a sampler and scheduler for each entry.')
        for key in ('sampler', 'scheduler'):
            entry[key] = _text(entry[key], f'{field} {key}')


def load_plan(path):
    """Read and normalize a plan, without starting ComfyUI or opening images."""
    plan = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(plan, dict) or type(plan.get('version')) is not int or plan['version'] not in PLAN_VERSIONS:
        raise ValueError('Unsupported continuous generation plan version.')
    server = base_url(_text(plan.get('server'), 'server'))
    output = Path(_text(plan.get('output_dir'), 'output_dir'))
    if not output.is_absolute() or not output.is_dir():
        raise ValueError('output_dir must be an existing absolute local folder used by ComfyUI.')
    repeat = plan.get('repeat', False)
    if type(repeat) is not bool:
        raise ValueError('repeat must be true or false.')
    if not isinstance(plan.get('jobs'), list) or not plan['jobs']:
        raise ValueError('Add at least one job to the generation plan.')

    jobs = []
    for index, raw in enumerate(plan['jobs'], 1):
        if not isinstance(raw, dict):
            raise ValueError(f'Job {index} must be a JSON object.')
        job = {**DEFAULTS, **raw}
        for field in ('name', 'positive', 'sampler', 'scheduler'):
            job[field] = _text(job.get(field), f'Job {index} {field}')
        for field in ('negative', 'trigger'):
            job[field] = _text(job[field], f'Job {index} {field}', allow_empty=True)
        for field in ('checkpoint', 'lora'):
            job[field] = _model_name(job.get(field), f'Job {index} {field}')
        if 'diffusion_family' in job:
            if job['diffusion_family'] != 'anima':
                raise ValueError(f'Job {index} has an unsupported diffusion family.')
            for field in ('text_encoder', 'vae'):
                job[field] = _model_name(job.get(field), f'Job {index} {field}')
        for field, low, high in (('count', 1, 1000000), ('seed', 0, MAX_SEED), ('steps', 1, 10000)):
            job[field] = _integer(job[field], low, high, f'Job {index} {field}')
        if 'seed_mode' in job:
            if plan['version'] < 4:
                raise ValueError(f'Job {index} seed_mode requires plan version 4.')
            if job['seed_mode'] not in SEED_MODES:
                raise ValueError(f'Job {index} seed_mode must be fixed, increase, decrease, or randomize.')
        for field in ('width', 'height'):
            if _integer(job[field], 16, 16384, f'Job {index} {field}') % 8:
                raise ValueError(f'Job {index} {field} must be a multiple of 8.')
        for field, low, high in (('cfg', 0, 100), ('strength_model', -20, 20), ('strength_clip', -20, 20)):
            job[field] = _number(job[field], low, high, f'Job {index} {field}')
        if job['lora']=='(base)' and (job['strength_model'] or job['strength_clip']):
            raise ValueError('Base model requires zero LoRA strength.')
        if job['strength_model'] == job['strength_clip'] == 0 and job['lora'] != '(base)':
            raise ValueError(f'Job {index} LoRA strength must be nonzero in at least one channel.')
        if not isinstance(job['variants'], list) or len(job['variants']) > job['count']:
            raise ValueError(f'Job {index} variants must be a list with at most count entries.')
        job['variants'] = [_text(v, f'Job {index} variant', allow_empty=True) for v in job['variants']]
        if 'opening_sampling' in job:
            if plan['version'] < 2 or job['count'] < 10:
                raise ValueError(f'Job {index} opening_sampling requires ten images and plan version 2.')
            if job.get('trial_blocks') and job['count'] < 46:
                raise ValueError(f'Job {index} opening and final sampling comparisons overlap.')
            _validate_sampling_choices(job['opening_sampling'], 10, f'Job {index} opening sampling')
        if 'sampling_cycle' in job:
            if plan['version'] < 3 or job['count'] % 4 or 'opening_sampling' in job:
                raise ValueError(f'Job {index} sampling_cycle requires plan version 3, a multiple of four images, and no opening override.')
            cycle = job['sampling_cycle']
            _validate_sampling_choices(cycle, 4, f'Job {index} sampling cycle')
            samplers = {entry['sampler'] for entry in cycle}
            schedulers = {entry['scheduler'] for entry in cycle}
            pairs = {(entry['sampler'], entry['scheduler']) for entry in cycle}
            if (len(samplers), len(schedulers), len(pairs)) != (2, 2, 4):
                raise ValueError(f'Job {index} sampling_cycle must cover every pairing of two samplers and two schedulers.')
        if 'trial_blocks' in job:
            trials = job['trial_blocks']
            if not isinstance(trials, list) or len(trials) != 12 or job['count'] < 36:
                raise ValueError(f'Job {index} trial_blocks must describe the final 12 three-image blocks.')
            for trial in trials:
                ranges = {'steps': (1, 10000), 'cfg': (0, 100),
                          'strength_model': (-20, 20), 'strength_clip': (-20, 20),
                          'seed_offset': (0, job['count'] - 3)}
                if not isinstance(trial, dict) or set(trial) - (ranges.keys() | {'scheduler'}):
                    raise ValueError(f'Job {index} has an invalid trial block.')
                if 'seed_offset' not in trial:
                    raise ValueError(f'Job {index} trial blocks require a seed_offset.')
                for key, value in trial.items():
                    if key == 'scheduler':
                        _text(value, f'Job {index} trial scheduler')
                    else:
                        validator = _integer if key in ('steps', 'seed_offset') else _number
                        validator(value, *ranges[key], f'Job {index} trial {key}')
        if 'output_size' in job:
            size = job['output_size']
            if not isinstance(size, list) or len(size) != 2:
                raise ValueError(f'Job {index} output_size must be [width, height].')
            job['output_size'] = [_integer(v, 16, 16384, f'Job {index} output_size') for v in size]
        stride = _integer(job.get('variant_seed_stride', 0), 0, MAX_SEED, f'Job {index} variant_seed_stride')
        if stride:
            variants = len(job['variants'])
            if not variants or stride < (job['count'] + variants - 1) // variants:
                raise ValueError(f'Job {index} variant_seed_stride must cover the largest variant block.')
            if _variant_seed_span(job, stride) > MAX_SEED + 1:
                raise ValueError(f'Job {index} variant_seed_stride exceeds the available seed range.')
        else:
            # Keep old plan digests unchanged when the optional behavior is off.
            job.pop('variant_seed_stride', None)
        jobs.append(job)
    managed = plan.get('managed_output', False)
    if type(managed) is not bool:
        raise ValueError('managed_output must be true or false.')
    result = {'version': plan['version'], 'server': server, 'output_dir': str(output.resolve()), 'repeat': repeat, 'jobs': jobs}
    if managed:
        result['managed_output'] = True
    return result


def _trial_for(job, image_index):
    trials = job.get('trial_blocks')
    if not trials or image_index < job['count'] - 36:
        return {}
    return trials[(image_index - (job['count'] - 36)) // 3]


def _effective_settings(job, image_index):
    opening = job.get('opening_sampling', [])
    settings = opening[image_index] if 0 <= image_index < len(opening) else _trial_for(job, image_index)
    cycle = job.get('sampling_cycle')
    sampling = cycle[image_index % len(cycle)] if cycle else {}
    return {**job, **settings, **sampling}


def build_prompt(job, seed, image_index, filename_prefix):
    job = _effective_settings(job, image_index)
    variants = job['variants']
    suffix = variants[_variant_index(job, image_index)] if variants else ''
    positive = ', '.join(text for text in (job['trigger'], job['positive'], suffix) if text)
    graph = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': job['checkpoint']}},
        '2': {'class_type': 'LoraLoader', 'inputs': {
            'model': ['1', 0], 'clip': ['1', 1], 'lora_name': job['lora'],
            'strength_model': job['strength_model'], 'strength_clip': job['strength_clip'],
        }},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 1], 'text': positive}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 1], 'text': job['negative']}},
        '5': {'class_type': 'EmptyLatentImage', 'inputs': {
            'width': job['width'], 'height': job['height'], 'batch_size': 1,
        }},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['2', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0],
            'seed': seed, 'steps': job['steps'], 'cfg': job['cfg'], 'sampler_name': job['sampler'],
            'scheduler': job['scheduler'], 'denoise': 1.0,
        }},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
        '8': {'class_type': 'SaveImage', 'inputs': {'images': ['7', 0], 'filename_prefix': filename_prefix}},
    }
    if 'output_size' in job:
        width, height = job['output_size']
        graph['9'] = {'class_type': 'ImageScale', 'inputs': {
            'image': ['7', 0], 'upscale_method': 'lanczos', 'width': width,
            'height': height, 'crop': 'disabled',
        }}
        graph['8']['inputs']['images'] = ['9', 0]
    if job.get('diffusion_family') == 'anima':
        graph['1'] = {'class_type': 'UNETLoader', 'inputs': {
            'unet_name': job['checkpoint'], 'weight_dtype': 'default',
        }}
        graph['10'] = {'class_type': 'CLIPLoader', 'inputs': {
            'clip_name': job['text_encoder'], 'type': 'stable_diffusion', 'device': 'default',
        }}
        graph['11'] = {'class_type': 'VAELoader', 'inputs': {'vae_name': job['vae']}}
        graph['2']['inputs']['clip'] = ['10', 0]
        graph['5']['class_type'] = 'EmptySD3LatentImage'
        graph['7']['inputs']['vae'] = ['11', 0]
    if job['lora'] == '(base)':
        loader = graph.pop('2')['inputs']
        graph['6']['inputs']['model'] = loader['model']
        for key in ('3','4'):
            graph[key]['inputs']['clip'] = loader['clip']
    return graph


class ComfyUnavailable(RuntimeError):
    pass


class ComfyNotConnected(ComfyUnavailable):
    pass


class ComfyRejected(RuntimeError):
    pass


class GenerationClient:
    def __init__(self, url):
        self.url = base_url(url)
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(self, route, payload=None):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
        req = Request(self.url + route, data=data, headers={'Content-Type': 'application/json'})
        try:
            with self.opener.open(req, timeout=8 if data is None else 20) as response:
                result = json.load(response)
                if not isinstance(result, dict):
                    raise ComfyUnavailable(f'Unexpected response from ComfyUI {route}.')
                return result
        except HTTPError as exc:
            try:
                with exc:
                    detail = exc.read(4096).decode('utf-8', errors='replace')
            except (OSError, HTTPException):
                detail = str(exc.reason)
            kind = ComfyUnavailable if exc.code >= 500 or exc.code in (408, 409, 429) else ComfyRejected
            raise kind(f'ComfyUI HTTP {exc.code}: {detail}') from exc
        except URLError as exc:
            reason = exc.reason
            refused = isinstance(reason, ConnectionRefusedError) or getattr(reason, 'errno', None) in (
                errno.ECONNREFUSED, 10061,
            )
            kind = ComfyNotConnected if refused else ComfyUnavailable
            raise kind(f'ComfyUI connection failed: {reason}') from exc
        except (OSError, HTTPException, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ComfyUnavailable(f'ComfyUI response lost: {exc}') from exc

    def check_output_dir(self, output_dir):
        args = self.request('/system_stats').get('system', {}).get('argv', [])
        configured = None
        for index, arg in enumerate(args):
            if arg == '--output-directory' and index + 1 < len(args):
                configured = args[index + 1]
            elif arg.startswith('--output-directory='):
                configured = arg.split('=', 1)[1]
        if configured and Path(configured).is_absolute() and Path(configured).resolve() != output_dir:
            raise ValueError(f'ComfyUI is configured to save in {configured}, but the plan sets {output_dir}.')

    def queued(self, prompt_id):
        queue = self.request('/queue')
        return any(
            len(item) > 1 and item[1] == prompt_id
            for field in ('queue_running', 'queue_pending') for item in queue.get(field, [])
        )


def _sidecar(path, suffix):
    return path.with_name(path.name + suffix)


@contextmanager
def _run_lock(path):
    """Let the OS release the runner lock even if its process is killed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with _sidecar(path, '.lock').open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt

            def acquire():
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            acquire()
        except OSError as exc:
            raise ValueError('This generation plan already has a running worker.') from exc
        yield


def _write_state(path, value):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(5):
            try:
                os.replace(temp, path)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.04)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _read_state(path):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return {'status': 'idle', 'message': 'There is no saved run yet.'}


def _safe_stem(model):
    stem = PureWindowsPath(model).stem
    cleaned = re.sub(r'[<>:"/\\|?*%\x00-\x1f]', '_', stem).strip(' .')
    return cleaned.encode('utf-16-le')[:136].decode('utf-16-le', errors='ignore') or 'model'


def _seed_for(job, state):
    mode = job.get('seed_mode', 'increase')
    if mode == 'fixed':
        return job['seed']
    ordinal = state['image_index']
    cycle = state['cycle']
    stride = job.get('variant_seed_stride', 0)
    span, offset = job['count'], ordinal
    if stride:
        variant = _variant_index(job, ordinal)
        variants = len(job['variants'])
        start = (variant * job['count'] + variants - 1) // variants
        offset = variant * stride + ordinal - start
        span = _variant_seed_span(job, stride)
    trial = _trial_for(job, ordinal)
    if trial:
        offset = trial['seed_offset'] + (ordinal - (job['count'] - 36)) % 3
    if mode == 'randomize':
        if 'seed_salt' not in state:
            state['seed_salt'] = token_bytes(16).hex()
        # Paired trials share their logical offset. A saved run salt also keeps
        # a retry reproducible if the server rejects and clears a pending request.
        position = f"{state['job_index']}:{cycle}:{offset}".encode('ascii')
        value = hashlib.blake2b(position, key=bytes.fromhex(state['seed_salt']), digest_size=8).digest()
        return int.from_bytes(value, 'big')
    distance = (cycle - 1) * span + offset
    return (job['seed'] - distance if mode == 'decrease' else job['seed'] + distance) & MAX_SEED


def _new_pending(job, state):
    prompt_id = str(uuid4())
    ordinal = state['image_index']
    cycle = state['cycle']
    seed = _seed_for(job, state)
    prefix = f"{_safe_stem(job['checkpoint'])}__{_safe_stem(job['lora'])}"
    if state.get('run_id'):
        settings = _effective_settings(job, ordinal)
        sampler = re.sub(r'[^A-Za-z0-9_]+', '_', settings['sampler'])[:32]
        scheduler = re.sub(r'[^A-Za-z0-9_]+', '_', settings['scheduler'])[:20]
        prefix += f'_{sampler}_{scheduler}'
        prefix += f"__run-{state['run_id']}"
    prefix += f"__c{cycle:03d}_j{state['job_index'] + 1:03d}_i{ordinal + 1:03d}_{prompt_id[:8]}"
    return {'prompt_id': prompt_id, 'filename_prefix': prefix, 'seed': seed, 'attempted': False, 'submitted': False}


def _file_matches(filename, prefix):
    return bool(re.fullmatch(re.escape(prefix) + r'_\d{5,}_\.png', filename))


def _file_state(path):
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return (stat.st_size, stat.st_mtime_ns) if stat.st_size > 0 and path.is_file() else None


class ContinuousGeneration:
    def __init__(self, plan, state_path, started_ns=None):
        self.plan = plan
        self.path = state_path
        self.stop_path = _sidecar(state_path, '.stop')
        self.started_ns = time.time_ns() if started_ns is None else started_ns
        self.output_dir = Path(plan['output_dir'])
        self.client = GenerationClient(plan['server'])
        plan_bytes = json.dumps(plan, sort_keys=True, ensure_ascii=False).encode('utf-8')
        digest = hashlib.sha256(plan_bytes).hexdigest()
        state = _read_state(state_path)
        if state['status'] == 'idle':
            state = {
                'version': VERSION, 'plan_digest': digest, 'server': plan['server'], 'output_dir': plan['output_dir'],
                'status': 'idle', 'message': '', 'cycle': 1, 'job_index': 0, 'image_index': 0,
                'saved_total': 0, 'pending': None, 'last_file': None, 'job_name': None,
            }
        elif state.get('version') != VERSION or state.get('plan_digest') != digest:
            raise ValueError('This state belongs to another plan revision. Use a separate state path for changes.')
        if plan.get('managed_output'):
            state.setdefault('run_id', uuid4().hex[:12])
        self.state = state

    def save(self, status, message):
        self.state['status'] = status
        self.state['message'] = message
        self.state['updated_at'] = datetime.now(timezone.utc).isoformat()
        _write_state(self.path, self.state)

    def _stop_requested(self):
        try:
            return self.stop_path.stat().st_mtime_ns >= self.started_ns
        except FileNotFoundError:
            return False

    def _waiting(self, message):
        status = 'stopping' if self._stop_requested() else 'waiting'
        if (self.state['status'], self.state['message']) != (status, message):
            self.save(status, message)
        time.sleep(POLL_SECONDS)

    def _queue(self, job, pending):
        prompt = build_prompt(job, pending['seed'], self.state['image_index'], pending['filename_prefix'])
        payload = {'prompt_id': pending['prompt_id'], 'client_id': pending['prompt_id'], 'prompt': prompt}
        pending['attempted'] = True
        pending['queued_at'] = time.time()
        self.save('running', f"Submitting {job['name']} to ComfyUI.")
        try:
            result = self.client.request('/prompt', payload)
        except ComfyNotConnected as exc:
            pending['attempted'] = False
            self._waiting(str(exc))
            return
        except ComfyUnavailable as exc:
            self._waiting(str(exc))
            return
        except ComfyRejected:
            self.state['pending'] = None
            raise
        if not result.get('prompt_id'):
            self.state['pending'] = None
            raise ComfyRejected(f"ComfyUI did not accept the workflow: {result.get('node_errors', result)}")
        pending['prompt_id'] = result['prompt_id']
        pending['submitted'] = True
        self.save('running', f"Waiting for {job['name']} to finish.")

    def _history_file(self, item, pending):
        status = item.get('status', {})
        if status.get('status_str') == 'error':
            matches = self._saved_names(pending['filename_prefix'])
            if not matches:
                self.state['pending'] = None
            message = str(status.get('messages', []))[-2000:]
            raise ComfyRejected(f'ComfyUI generation failed: {message}')
        images = item.get('outputs', {}).get('8', {}).get('images', [])
        if len(images) != 1:
            raise ComfyRejected('ComfyUI reported completion without exactly one saved image.')
        record = images[0]
        name = record.get('filename', '')
        if record.get('type') != 'output' or record.get('subfolder') or not _file_matches(name, pending['filename_prefix']):
            raise ComfyRejected('ComfyUI reported an unexpected output filename or folder.')
        path = self.output_dir / name
        if _file_state(path) is None:
            raise ComfyRejected(f'ComfyUI reports a save, but the file is missing from the configured folder: {path}')
        timestamps = {}
        for message in status.get('messages', []):
            if isinstance(message, (list, tuple)) and len(message) == 2 and isinstance(message[1], dict):
                if type(message[1].get('timestamp')) in (int, float):
                    timestamps[message[0]] = message[1]['timestamp']
        start, end = timestamps.get('execution_start'), timestamps.get('execution_success')
        if start is not None and end is not None and end >= start:
            pending['execution_seconds'] = (end - start) / 1000
        return path

    def _saved_names(self, prefix):
        return [p for p in self.output_dir.glob(f'{escape_glob(prefix)}_*.png') if _file_matches(p.name, prefix)]

    def _wait_for_image(self, pending):
        unknown_since = None
        last_stat = None
        prompt_id = pending['prompt_id']
        while True:
            try:
                item = self.client.request('/history/' + prompt_id).get(prompt_id)
                if item is not None:
                    return self._history_file(item, pending)
                if self.client.queued(prompt_id):
                    unknown_since = last_stat = None
                    self._waiting(f'ComfyUI is processing or holding {prompt_id[:8]} in its queue.')
                    continue
            except ComfyUnavailable as exc:
                unknown_since = last_stat = None
                self._waiting(str(exc))
                continue

            # History can disappear after a backend restart. Reconcile only this request's exact filename.
            matches = self._saved_names(pending['filename_prefix'])
            if len(matches) > 1:
                raise ComfyRejected(f'More than one output matches request {prompt_id[:8]}.')
            if matches:
                path = matches[0]
                stat = _file_state(path)
                if stat is not None and stat == last_stat:
                    return path
                last_stat = stat
            else:
                last_stat = None
            now = time.monotonic()
            if unknown_since is None:
                unknown_since = now
            if now - unknown_since >= UNKNOWN_SECONDS:
                raise ComfyRejected(
                    f'No queue entry, history, or saved file for {prompt_id}. '
                    'The request may have been accepted. It has not been submitted again.'
                )
            self._waiting(f'Checking whether ComfyUI accepted request {prompt_id[:8]}.')

    def _advance(self, saved):
        state = self.state
        job = self.plan['jobs'][state['job_index']]
        if state.get('run_id'):
            from generation_workflow import record_output
            pending = state['pending']
            graph = build_prompt(job, pending['seed'], state['image_index'], pending['filename_prefix'])
            record_output(self.output_dir, state, saved.name, pending['prompt_id'], graph)
        state['saved_total'] += 1
        state['last_file'] = str(saved)
        pending = state['pending']
        state['last_image_seconds'] = pending.get('execution_seconds')
        state['last_image_wall_seconds'] = (max(0, time.time() - pending['queued_at'])
                                             if pending.get('queued_at') else None)
        state['pending'] = None
        state['image_index'] += 1
        if state['image_index'] >= job['count']:
            if state.get('run_id'):
                state['package_pending'] = {'cycle': state['cycle'], 'job': state['job_index'] + 1,
                                            'count': job['count']}
            state['job_index'] += 1
            state['image_index'] = 0
        if state['job_index'] >= len(self.plan['jobs']):
            if not self.plan['repeat']:
                self.save('completed', f"Saved {state['saved_total']} images.")
                return
            state['cycle'] += 1
            state['job_index'] = 0
        state['job_name'] = self.plan['jobs'][state['job_index']]['name']
        self.save('running', f"Saved {state['saved_total']} images; last: {saved.name}")

    def _finish_package(self):
        if self.state.get('package_pending'):
            from generation_workflow import publish_output
            folder = publish_output(self.output_dir, self.state)
            self.state['last_file'] = str(folder / Path(self.state['last_file']).name)
            self.state['package_pending'] = None
            self.save(self.state['status'], f"Packaged completed set: {folder}")

    def run(self):
        state = self.state
        self._finish_package()
        if state['job_index'] == len(self.plan['jobs']) and not self.plan['repeat']:
            self.save('completed', f"Saved {state['saved_total']} images.")
            return
        if state['status'] == 'completed':
            return
        state['job_name'] = self.plan['jobs'][state['job_index']]['name']
        self.save('running', 'Starting local ComfyUI generation.')
        output_checked = False
        try:
            while state['status'] != 'completed':
                self._finish_package()
                pending = state['pending']
                if pending and pending['attempted']:
                    self._advance(self._wait_for_image(pending))
                    self._finish_package()
                    continue
                if self._stop_requested():
                    self.save('stopped', f"Stopped after saving {state['saved_total']} images.")
                    return
                if not output_checked:
                    try:
                        self.client.check_output_dir(self.output_dir)
                    except ComfyUnavailable as exc:
                        self._waiting(str(exc))
                        continue
                    output_checked = True
                job = self.plan['jobs'][state['job_index']]
                if shutil.disk_usage(self.output_dir).free < DISK_RESERVE + 4 * job['width'] * job['height']:
                    self._waiting(f'Free disk space before continuing in {self.output_dir}.')
                    continue
                if pending is None:
                    pending = state['pending'] = _new_pending(job, state)
                self._queue(job, pending)
        except (OSError, RuntimeError, ValueError) as exc:
            self.save('error', str(exc))
            raise


def main(argv=None):
    started_ns = time.time_ns()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('run', 'status', 'stop'):
        sub = commands.add_parser(command)
        sub.add_argument('--state', type=Path, required=True)
        if command == 'run':
            sub.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args(argv)
    state_path = args.state.resolve()
    try:
        if args.command == 'status':
            print(json.dumps(_read_state(state_path), ensure_ascii=True))
        elif args.command == 'stop':
            state_path.parent.mkdir(parents=True, exist_ok=True)
            _sidecar(state_path, '.stop').touch()
        else:
            with _run_lock(state_path):
                plan = load_plan(args.plan)
                worker = ContinuousGeneration(plan, state_path, started_ns)
                if plan.get('managed_output'):
                    lock = Path(plan['output_dir']) / 'MLO-runs' / 'generation'
                    with _run_lock(lock):
                        worker.run()
                else:
                    worker.run()
    except (OSError, RuntimeError, ValueError) as exc:
        if sys.stderr is not None:
            print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
