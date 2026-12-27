"""Exercise preview rendering and lifecycle without opening the user's browser."""

import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

SCRIPT = Path(__file__).resolve().parents[1] / 'home/dot_local/bin/executable_mdpreview'
LOADER = importlib.machinery.SourceFileLoader('mdpreview', str(SCRIPT))
PREVIEW = importlib.util.module_from_spec(importlib.util.spec_from_loader(LOADER.name, LOADER))
LOADER.exec_module(PREVIEW)


class MarkdownPreviewTest(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enter_tempdir()).resolve()
        self.source = self.directory / 'Plan #1.md'

    def enter_tempdir(self):
        scratch = tempfile.TemporaryDirectory(prefix='mdpreview test ')
        self.addCleanup(scratch.cleanup)
        return scratch.name

    def require_pandoc(self):
        try:
            return PREVIEW.pandoc_path()
        except ValueError:
            self.skipTest('Pandoc is not installed')

    def require_loopback(self):
        with socket.socket() as probe:
            try:
                probe.bind(('127.0.0.1', 0))
            except PermissionError:
                self.skipTest('Sandbox does not allow loopback listeners')

    def test_cli_help_and_missing_default(self):
        help_result = subprocess.run([str(SCRIPT), '--help'], cwd=self.directory, capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0)
        self.assertIn('--no-watch', help_result.stdout)
        missing = subprocess.run([str(SCRIPT)], cwd=self.directory, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 1)
        self.assertIn('PLAN.md', missing.stderr)

    def test_filter_scopes_relative_images_and_strips_unsafe_markup(self):
        (self.directory / 'diagram space.png').write_bytes(b'PNG')
        (self.directory / 'unrelated.png').symlink_to('/etc/hosts')
        parser = PREVIEW.PreviewHTML(self.source)
        parser.feed('''<img src="diagram%20space.png" onload="run()">
<img src="unrelated.png" alt="outside"><img src="https://example.com/p.png" alt="remote">
<a href="javascript:run()">unsafe</a><a href="#heading">heading</a>
<iframe src="http://example.com"></iframe>''')
        output = ''.join(parser.output)
        self.assertEqual(output.count('data:image/png;'), 1)
        self.assertIn('href="#heading"', output)
        for blocked in ('onload', 'javascript:', 'example.com', 'iframe', 'unrelated.png'):
            self.assertNotIn(blocked, output)

    def test_gfm_static_snapshot(self):
        self.require_pandoc()
        data = '''# A plan

- [x] a task
  - nested

| Item | Status |
| --- | --- |
| `test` | ~~old~~ |

> A quote

```python
def work():
    return "yes"
```

<img src="https://example.com/pixel" onload="alert(1)">
'''
        self.source.write_text(data)
        with patch.object(PREVIEW, 'open_chrome') as browser:
            PREVIEW.snapshot(self.source, self.directory)
        snapshots = list(self.directory.glob('snapshot-*.html'))
        self.assertEqual(len(snapshots), 1)
        browser.assert_called_once_with(snapshots[0].as_uri())
        preview = snapshots[0].read_text()
        for rendered in ('<title>Plan #1.md</title>', '<h1', 'type="checkbox"', '<table', '<del>',
                         '<blockquote>', 'sourceCode python', 'class="kw"', 'prefers-color-scheme'):
            self.assertIn(rendered, preview)
        self.assertNotIn('<script>', preview)
        self.assertNotIn('<img src="https:', preview)
        self.assertEqual(self.source.read_text(), data)
        self.assertEqual(snapshots[0].stat().st_mode & 0o777, 0o600)

    def test_render_recovery_after_atomic_replacement(self):
        def replace(data):
            new = self.directory / 'next'
            new.write_bytes(data)
            os.replace(new, self.source)

        self.source.write_text('# First')
        with patch.object(PREVIEW, 'time', wraps=time) as clock:
            clock.monotonic.side_effect = (0, 1, 1, 2, 2, 3, 3, 4, 4)
            document = PREVIEW.Document(self.source, self.require_pandoc())
            replace(b'\xff')
            document.update()
            version, error, body = document.update()
            self.assertEqual(version, 1)
            self.assertIn('last successful render', error)
            self.assertIn('First', body)
            replace(b'# Second')
            document.update()
            version, error, body = document.update()
            self.assertEqual(version, 2)
            self.assertIsNone(error)
            self.assertIn('Second', body)

    def test_loopback_tab_reuse_and_shutdown(self):
        self.require_pandoc()
        self.require_loopback()
        self.source.write_text('# Hello')
        state = self.directory / 'state'
        opener = build_opener(ProxyHandler({}))
        captured = []
        started = threading.Event()

        def ready(url, **_kwargs):
            captured.append(url)
            state.write_text(url)
            started.set()

        with (patch.object(PREVIEW, 'print', side_effect=ready, create=True),
              patch.object(PREVIEW.os, 'dup2'), patch.object(PREVIEW, 'IDLE_SECONDS', 3)):
            worker = threading.Thread(target=PREVIEW.serve, args=(self.source, state), daemon=True)
            worker.start()
            self.assertTrue(started.wait(5))
            url = captured[0]
            with opener.open(url, timeout=2) as response:
                self.assertIn(b'Hello', response.read())
            with opener.open(url + 'update?v=1', timeout=2) as response:
                self.assertEqual(json.load(response), {'version': 1, 'error': None})
            with opener.open(url + 'activate', timeout=2) as response:
                self.assertEqual(response.read(), b'active')
            with self.assertRaises(HTTPError) as denied:
                opener.open(url + '/etc/passwd', timeout=2)
            with denied.exception as response:
                self.assertEqual(response.code, 404)
            worker.join(5)
            self.assertFalse(worker.is_alive())
            self.assertFalse(state.exists())

    def test_detached_launch_reuses_one_worker_per_source(self):
        self.require_pandoc()
        self.require_loopback()
        first = self.directory / 'first repo' / 'PLAN.md'
        second = self.directory / 'second repo' / 'PLAN.md'
        for source in (first, second):
            source.parent.mkdir()
            source.write_text(f'# {source.parent.name}')
        runtime = self.directory / 'runtime'
        runtime.mkdir()
        start_worker = PREVIEW.start_worker

        def record_worker(source, state):
            url, worker = start_worker(source, state)
            self.addCleanup(stop_worker, worker)
            return url, worker

        def stop_worker(worker):
            if worker.poll() is None:
                worker.terminate()
            worker.wait(timeout=5)

        with (patch.object(PREVIEW, 'open_chrome') as browser,
              patch.object(PREVIEW, 'chrome_is_closed', return_value=False) as chrome_closed,
              patch.object(PREVIEW, 'start_worker', side_effect=record_worker) as starts):
            PREVIEW.live_preview(first, runtime)
            PREVIEW.live_preview(first, runtime)
            PREVIEW.live_preview(second, runtime)
            self.assertEqual(browser.call_count, 2)
            self.assertEqual(starts.call_count, 2)

            opener = build_opener(ProxyHandler({}))
            for source, launch in zip((first, second), browser.call_args_list):
                with opener.open(launch.args[0], timeout=2) as response:
                    self.assertIn(source.parent.name.encode(), response.read())

            # The last heartbeat is still fresh, but Chrome quit without notifying the worker.
            chrome_closed.return_value = True
            PREVIEW.live_preview(first, runtime)
            self.assertEqual(browser.call_count, 3)
            self.assertEqual(browser.call_args, browser.call_args_list[0])
            self.assertEqual(starts.call_count, 2)


if __name__ == '__main__':
    unittest.main()
