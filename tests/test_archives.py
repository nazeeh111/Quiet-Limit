"""Controls on disposable copies of the released passive-absorber study."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.verify import FABRICATION, MANUSCRIPT, check_drawings, check_source


class Release(unittest.TestCase):
    def test_actual_archives(self):
        check_source(MANUSCRIPT)
        counts = check_drawings(FABRICATION)
        self.assertEqual(len(counts), 16)
        self.assertEqual(sum(counts.values()), 13280)
        self.assertEqual(counts['robust', 'high'], 1116)

    def test_edited_payload_even_with_an_updated_local_digest(self):
        name = 'drawings/robust/high/drill.csv'
        with TemporaryDirectory() as tmp, ZipFile(FABRICATION) as original:
            path = Path(tmp)/'copy.zip'
            data = original.read(name)
            changed = data.replace(b',708,980', b',709,980', 1)
            self.assertNotEqual(data, changed)
            for refresh, reason in [(False, 'drill.csv'), (True, 'published inventory')]:
                with self.subTest(refresh=refresh):
                    inventory = original.read('SHA256SUMS')
                    if refresh:
                        inventory = inventory.replace(sha256(data).hexdigest().encode(),
                                                      sha256(changed).hexdigest().encode())
                    updates = {name: changed, 'SHA256SUMS': inventory}
                    with ZipFile(path, 'w') as copy:
                        for key in original.namelist():
                            copy.writestr(key, updates[key] if key in updates else original.read(key))
                    with self.assertRaisesRegex(ValueError, reason):
                        check_drawings(path)

    def test_incomplete_and_stale_manuscript(self):
        with TemporaryDirectory() as tmp, ZipFile(MANUSCRIPT) as original:
            path = Path(tmp)/'source.zip'
            with ZipFile(path, 'w') as copy:
                for key in ('geometry.pdf', 'response.pdf'):
                    copy.writestr(key, original.read(key))
            with self.assertRaisesRegex(ValueError, 'bundle contents'):
                check_source(path)
            with ZipFile(path, 'a') as copy:
                copy.writestr('main.tex', 'a different paper')
            with self.assertRaisesRegex(ValueError, 'main.tex'):
                check_source(path)

    def test_missing_archive_stops_before_the_rebuild(self):
        from unittest.mock import patch
        import contextlib
        import io
        from scripts import verify

        with TemporaryDirectory() as tmp:
            argv = ['verify', '--fabrication', str(Path(tmp)/'missing.zip')]
            error = io.StringIO()
            with patch('sys.argv', argv), patch('scripts.verify.subprocess.run') as runner, \
                    contextlib.redirect_stderr(error), self.assertRaises(SystemExit) as raised:
                verify.main()
            self.assertEqual(raised.exception.code, 2)
            self.assertIn('missing.zip', error.getvalue())
            runner.assert_not_called()
