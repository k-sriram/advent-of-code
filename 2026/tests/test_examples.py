"""Offline example parsing, cache, authentication, and automatic-run checks."""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("example_runner", Path(__file__).resolve().parents[1] / "aoc.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

PAGE = """<html><pre><code>navigation, not a puzzle example</code></pre>
<article class="extra day-desc"><p>Inline <code>ignore this</code></p>
<pre><code>  &lt;start&gt; <em>&amp;</em> end  \n\nlast\n</code></pre>
<pre><code>worked diagram</code></pre></article>
<article class="day-desc"><pre><code>part two&#10;line two</code></pre></article>
<footer><pre><code>ignore footer</code></pre></footer></html>"""
SINGLE_PAGE = '<article class="day-desc"><pre><code>one\ntwo\n</code></pre></article>'


class ExampleChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="aoc examples ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.root_patch = patch.object(runner, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.env_patch = patch.dict(os.environ, {"AOC_SESSION": ""})
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.output = io.StringIO()
        self.output_patch = contextlib.redirect_stdout(self.output)
        self.output_patch.__enter__()
        self.addCleanup(self.output_patch.__exit__, None, None, None)
        self.error_patch = contextlib.redirect_stderr(io.StringIO())
        self.error_patch.__enter__()
        self.addCleanup(self.error_patch.__exit__, None, None, None)

    def response(self, page=PAGE, content_type="text/html; charset=utf-8"):
        response = io.BytesIO(page.encode("utf-8"))
        response.headers = {"Content-Type": content_type}
        return response

    def test_parser_keeps_only_puzzle_blocks_and_preserves_text(self):
        self.assertEqual(runner.parse_examples(PAGE), [
            (1, '  <start> & end  \n\nlast\n'), (1, 'worked diagram'), (2, 'part two\nline two')])

    def test_missing_description_or_examples_is_an_error(self):
        for page in ['<html>please log in</html>', '<article class="day-desc">No examples.</article>']:
            with self.subTest(page=page), self.assertRaises(runner.AocError):
                runner.parse_examples(page)

    def test_downloads_candidates_anonymously_without_guessing(self):
        with patch.object(runner.urllib.request, "urlopen", return_value=self.response()) as request:
            runner.download_examples(1)
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, 'https://adventofcode.com/2026/day/1')
        self.assertIsNone(sent.get_header("Cookie"))
        folder = self.root / 'examples' / 'downloaded' / 'day01'
        self.assertEqual((folder / 'block01.txt').read_bytes(), b'  <start> & end  \n\nlast\n')
        self.assertEqual((folder / 'block03.txt').read_bytes(), b'part two\nline two')
        self.assertFalse((self.root / 'examples' / 'day01.txt').exists())

    def test_single_block_is_selected_and_cached_without_network_on_reuse(self):
        with patch.object(runner.urllib.request, "urlopen", return_value=self.response(SINGLE_PAGE)):
            runner.download_examples(1)
        target = self.root / 'examples' / 'day01.txt'
        self.assertEqual(target.read_bytes(), b'one\ntwo\n')
        target.write_text('my edited input', encoding='utf-8')
        with patch.object(runner.urllib.request, "urlopen") as request:
            runner.download_examples(1)
            request.assert_not_called()
        self.assertEqual(target.read_text(), 'my edited input')

    def test_explicit_selection_changes_input_and_keeps_expected_answers(self):
        with patch.object(runner.urllib.request, "urlopen", return_value=self.response()):
            runner.download_examples(1)
        target = self.root / 'examples' / 'day01.txt'
        target.write_text('manual example', encoding='utf-8')
        expected = target.with_suffix('.expected')
        expected.write_text('42\n?', encoding='utf-8')
        with patch.object(runner.urllib.request, "urlopen") as request:
            runner.download_examples(1)
            self.assertEqual(target.read_text(), 'manual example')
            runner.download_examples(1, select=3)
            request.assert_not_called()
        self.assertEqual(target.read_bytes(), b'part two\nline two')
        self.assertEqual(expected.read_text(), '42\n?')
        self.assertIn('check examples', self.output.getvalue().replace('\\', '/'))

    def test_cookie_file_and_refresh_fetch_newly_unlocked_content(self):
        # Notepad's optional UTF-8 BOM is accepted. No real session is used.
        (self.root / 'session.cookie').write_text('fake-session\n', encoding='utf-8-sig')
        for page, refresh in [(SINGLE_PAGE, False), (PAGE, True)]:
            with patch.object(runner.urllib.request, "urlopen", return_value=self.response(page)) as request:
                runner.download_examples(1, refresh=refresh)
                self.assertEqual(request.call_args.args[0].get_header('Cookie'), 'session=fake-session')
        self.assertNotIn('fake-session', self.output.getvalue())
        self.assertTrue((self.root / 'examples' / 'downloaded' / 'day01' / 'block03.txt').exists())

    def test_bad_responses_and_selection_do_not_replace_example(self):
        for page, kind in [(PAGE, 'text/plain'), ('<html>login</html>', 'text/html')]:
            with self.subTest(kind=kind), patch.object(
                    runner.urllib.request, 'urlopen', return_value=self.response(page, kind)):
                with self.assertRaises(runner.AocError):
                    runner.download_examples(1)
                self.assertFalse((self.root / '.cache' / 'day01.html').exists())
        with patch.object(runner.urllib.request, 'urlopen', return_value=self.response(SINGLE_PAGE)):
            runner.download_examples(1)
        target = self.root / 'examples' / 'day01.txt'
        for number in [0, -1, 2]:
            with self.subTest(number=number), self.assertRaises(runner.AocError):
                runner.download_examples(1, select=number)
            self.assertEqual(target.read_bytes(), b'one\ntwo\n')

    def test_run_example_automatically_fetches_when_empty(self):
        folder = self.root / 'examples'
        folder.mkdir()
        (folder / 'day01.txt').touch()
        args = SimpleNamespace(input=None, example=True, stdin=False, solution='01b', release=False, debug=False)
        with patch.object(runner.urllib.request, 'urlopen', return_value=self.response(SINGLE_PAGE)), \
                patch.object(runner, 'build', return_value=Path('fake.exe')), \
                patch.object(runner.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as execute:
            self.assertEqual(runner.run_day(args), 0)
        self.assertEqual(execute.call_args.args[0], ['fake.exe'])
        self.assertEqual(Path(execute.call_args.kwargs['stdin'].name).read_bytes(), b'one\ntwo\n')

    def test_run_example_does_not_guess_between_blocks(self):
        args = SimpleNamespace(input=None, example=True, stdin=False, solution='01', release=False, debug=False)
        with patch.object(runner.urllib.request, 'urlopen', return_value=self.response()), \
                patch.object(runner, 'build') as build:
            with self.assertRaisesRegex(runner.AocError, 'Choose an example block'):
                runner.run_day(args)
            build.assert_not_called()


if __name__ == '__main__':
    unittest.main()
