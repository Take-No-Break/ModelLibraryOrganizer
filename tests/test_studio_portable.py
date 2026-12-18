import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

from app import App
from core import atomic_json
from i18n import set_language, tr
from locales import LANGS
from studio import caption_inputs, caption_report, caption_request, read_graph
from studio_dependencies import compare_prompts, workflow_requirements
from studio_settings import StudioSettings


class StudioPortableTests(unittest.TestCase):
    def test_settings_are_portable_and_use_existing_subfolders(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            installation = base / 'Any installation'
            for folder in ('models/checkpoints', 'models/loras', 'output'):
                (installation / folder).mkdir(parents=True)
            data = base / 'data'
            settings = StudioSettings(data)
            self.assertEqual(settings.get('workflow_root'), '')
            self.assertEqual(settings.get('checkpoint_root'), '')
            settings.save({'comfy_root': str(installation), 'url': 'http://localhost:8000'})
            reopened = StudioSettings(data)
            self.assertEqual(reopened.get('checkpoint_root'), str(installation / 'models/checkpoints'))
            self.assertEqual(reopened.get('lora_root'), str(installation / 'models/loras'))
            self.assertEqual(reopened.get('output'), str(installation / 'output'))
            self.assertEqual(reopened.get('url'), 'http://localhost:8000')
            with self.assertRaises(ValueError):
                reopened.save({'models_root': 'relative'})
            self.assertEqual(StudioSettings(data).get('url'), 'http://localhost:8000')

    def test_node_and_model_check_for_api_and_ui_graphs(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / 'workflow.json'
            api = {'1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'folder/demo.safetensors'}},
                   '2': {'class_type': 'OrganizerCaptionBatch', 'inputs': {}}}
            atomic_json(path, {'prompt': api})
            graph = read_graph(path)
            prompt, canvas = workflow_requirements(graph)
            self.assertEqual(prompt, api)
            self.assertFalse(canvas)
            choices = ['folder\\demo.safetensors']
            server = {'CheckpointLoaderSimple': {'input': {'required': {'ckpt_name': [choices]}}}}
            self.assertEqual(compare_prompts(server, [prompt]), ({'OrganizerCaptionBatch'}, set()))
            choices.clear()
            self.assertEqual(compare_prompts(server, [prompt])[1],
                             {('CheckpointLoaderSimple', 'folder/demo.safetensors')})
            graph = {'nodes': [{'type': 'Note'}, {'type': 'Unused', 'mode': 2},
                               {'type': 'CheckpointLoaderSimple', 'widgets_values': ['demo.safetensors']}]}
            prompt, canvas = workflow_requirements(graph)
            self.assertEqual(canvas, {'Note'})
            self.assertEqual(prompt[0]['inputs'], {'ckpt_name': 'demo.safetensors'})

    def test_caption_order_and_missing_results(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            images = root / 'images'
            images.mkdir()
            for name in ('image10.png', 'image2.png'):
                (images / name).touch()
            model = root / 'caption-model'
            model.mkdir()
            (model / 'tagger_pipeline.py').touch()
            paths, model_path = caption_inputs(str(images), 'PixAI', str(model))
            prompt = caption_request('PixAI', paths, model_path)
            self.assertEqual(prompt['1']['class_type'], 'OrganizerPixAICaptionBatch')
            self.assertEqual(prompt['1']['inputs']['style_threshold'], .15)
            records = [{'image': path, 'caption': Path(path).stem} for path in reversed(paths)]
            report = caption_report(records, paths, 'PixAI')
            self.assertEqual([item['source'] for item in report['items']], ['image2.png', 'image10.png'])
            with self.assertRaises(ValueError):
                caption_report(records[:1], paths, 'PixAI')

    def test_empty_catalog_then_import_and_save_copy(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            data = base / 'data'
            atomic_json(data / 'preferences.json', {'language': 'en', 'offline': True})
            atomic_json(data / 'studio-sources.json', {'folder': str(base)})
            original = base / 'workflow.json'
            atomic_json(original, {'1': {'class_type': 'LoadImage', 'inputs': {}}})
            root = tk.Tk()
            root.withdraw()
            try:
                app = App(root, data)
                studio = app.studio
                studio.reload()
                self.assertEqual(studio.records, {})
                self.assertEqual(studio.title.cget('text'), 'No workflows yet.')
                with patch('studio_ui.filedialog.askopenfilename', return_value=str(original)):
                    studio.open_graph()
                self.assertEqual(studio.key, str(original))
                self.assertEqual(studio.copy.cget('text'), 'Save a copy of ComfyUI API JSON…')
                target = base / 'copy.json'
                with patch('studio_ui.filedialog.asksaveasfilename', return_value=str(target)):
                    studio.save()
                self.assertEqual(json.loads(target.read_bytes()), json.loads(original.read_bytes()))
                studio.config.save({'workflow_root': str(base)})
                studio.reload()
                self.assertEqual({record[2] for record in studio.records.values()}, {original, target})
            finally:
                for timer in root.tk.splitlist(root.tk.call('after', 'info')):
                    root.after_cancel(timer)
                root.destroy()
                set_language('ja')

    def test_main_controls_are_translated(self):
        key = '必要なノードとモデル…'
        try:
            for language in LANGS:
                set_language(language)
                if language != 'ja':
                    self.assertNotEqual(tr(key), key)
        finally:
            set_language('ja')
