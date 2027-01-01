"""Exercise both transports without downloading a model."""
import io
import json
import os
from queue import SimpleQueue
import unittest
from unittest.mock import patch

import archive
import go
import observer
import simulate
import society


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.world, self.people = society.genesis()[:2]

    def request(self):
        return simulate.prepare(self.world, self.people, self.people[0], [], 0)

    def test_defaults_and_independent_languages(self):
        self.assertEqual(observer.LANGUAGE, 'en')
        self.assertEqual(observer.BACKEND, 'llama.cpp')
        self.assertEqual(archive.MODEL, 'Qwen3-4B-Instruct-2507-Q4_K_M')
        with patch.object(observer, 'LANGUAGE', 'es'):
            req = self.request()
            self.assertIn(simulate.SYSTEM, req['body']['prompt'])
            self.assertIn('json_schema', req['body'])
        with patch.object(simulate, 'RESIDENT_LANGUAGE', 'es'):
            es = self.request()
            self.assertIn(simulate.SYSTEM_ES, es['body']['prompt'])
            self.assertEqual(es['options'], req['options'])

    def test_installed_tags(self):
        data = b'{"models":[{"name":"demo:latest"},{"name":"demo:4b"}]}'
        with patch('urllib.request.urlopen', side_effect=lambda *a, **k: io.BytesIO(data)):
            self.assertEqual(go.check_ollama('http://localhost', 'demo'), 'demo:latest')
            self.assertEqual(go.check_ollama('http://localhost', 'demo:4b'), 'demo:4b')
            with self.assertRaisesRegex(RuntimeError, 'ollama pull'):
                go.check_ollama('http://localhost', 'missing')
        with self.assertRaises(ValueError):
            go.check_ollama('file:///tmp', 'demo')

    @patch.object(simulate, 'OLLAMA_URL', 'http://localhost:11434/api/chat')
    @patch.object(archive, 'MODEL', 'demo:4b')
    def test_ollama_stream(self):
        req = self.request()
        body = req['body']
        self.assertEqual(body['model'], 'demo:4b')
        self.assertEqual(body['messages'], req['messages'])
        self.assertEqual(body['options']['temperature'], 0.85)
        self.assertNotIn('prompt', body)
        choice = dict.fromkeys(body['format']['required'], '')
        choice.update(action='rest', reason='Descansaré')
        text = json.dumps(choice, ensure_ascii=False)
        updates = SimpleQueue()

        def stream(*chunks):
            data = '\n\n'.join(map(json.dumps, chunks)).encode()
            with patch.dict(os.environ, EW_MODEL_KEY='private'), patch(
                    'urllib.request.urlopen', return_value=io.BytesIO(data)) as send:
                result = simulate.infer(req, 42, updates)
                request = send.call_args.args[0]
                self.assertEqual(request.full_url, simulate.OLLAMA_URL)
                self.assertFalse(request.has_header('Authorization'))
                return result

        first = dict(message=dict(content=text[:8]), done=False)
        last = dict(message=dict(content=text[8:]), done=True, done_reason='stop',
                    prompt_eval_count=51, eval_count=12, eval_duration=77)
        raw, decision, error = stream(first, last)
        self.assertIsNone(error)
        self.assertEqual(decision, choice)
        self.assertEqual(updates.get_nowait(), (42, text[:8]))
        self.assertEqual(raw['usage'], dict(prompt_tokens=51, completion_tokens=12))
        self.assertEqual(raw['timings']['eval_duration'], 77)
        self.assertEqual(len(raw['chunks']), 2)
        self.assertEqual(stream(dict(error='missing model'))[2], 'missing model')
        for end in (dict(last, done=False), dict(last, done_reason='length')):
            self.assertIsNone(stream(first, end)[1])
        invalid = json.dumps(dict(choice, action='invent'))
        self.assertEqual(stream(dict(last, message=dict(content=invalid)))[2], 'Invalid decision')
