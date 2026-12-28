"""Runner-only regression suite: python3 -m unittest discover -s tests -v."""
import importlib.util
import pathlib
import tempfile
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1] / 'scripts/extract.py'

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert SOURCE.exists(), 'missing extraction implementation'
        spec = importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.m)

    def test_resolve_and_reject_incompatible(self):
        rows = [{'version':'17.5.1','buildid':'21F90','releasedate':'2024-05-20T00:00:00Z'},
                {'version':'17.4','buildid':'21E219','releasedate':'2024-03-05T00:00:00Z'}]
        self.assertEqual(self.m.resolve('17.5.1', rows)['buildid'], '21F90')
        self.assertEqual(self.m.resolve('latest', rows)['version'], '17.5.1')
        with self.assertRaisesRegex(ValueError, 'Available versions'):
            self.m.resolve('18.0', rows)

    def test_url_boundary(self):
        self.m.validate_url('https://updates.cdn-apple.com/a.ipsw')
        for url in ['http://updates.cdn-apple.com/a', 'https://evil.test/a',
                    'https://updates.cdn-apple.com.evil.test/a', 'https://u:p@updates.cdn-apple.com/a',
                    'https://updates.cdn-apple.com:444/a']:
            with self.subTest(url=url), self.assertRaises(ValueError): self.m.validate_url(url)

    def test_resource_scope_and_sound_allowlist(self):
        self.assertEqual(self.m.group('System/Library/CoreServices/SpringBoard.app/Assets.car'), 'SpringBoard')
        self.assertEqual(self.m.group('Applications/Preferences.app/SettingsIcon.png'), 'Preferences')
        self.assertEqual(self.m.group('System/Library/PrivateFrameworks/UIKitCore.framework/Artwork.bundle/Assets.car'), 'UIKit')
        self.assertIsNone(self.m.group('System/Library/Frameworks/UIKit.framework/UIKit'))
        self.assertEqual(self.m.group('System/Library/Audio/UISounds/lock.caf'), 'Sounds')
        self.assertEqual(self.m.group('System/Library/Audio/UISounds/Modern/keyboard_press.caf'), 'Sounds')
        for name in ['alarm.caf', 'ringtone.m4r', 'music.mp3', 'new-mail.caf', 'lock_song.caf']:
            self.assertIsNone(self.m.group('System/Library/Audio/UISounds/' + name))

    def test_symlinks_not_followed_and_empty_targets_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)/'root'; root.mkdir()
            outside = pathlib.Path(tmp)/'outside'; outside.mkdir()
            (outside/'Assets.car').write_bytes(b'x')
            app = root/'Applications/Preferences.app'; app.parent.mkdir(); app.symlink_to(outside, target_is_directory=True)
            self.assertEqual(list(self.m.files(root)), [])
        with self.assertRaisesRegex(ValueError, 'Missing required'): self.m.require_groups({'UIKit':1})
        self.m.require_groups(dict.fromkeys(['UIKit','SpringBoard','Preferences','Sounds'], 1))

    def test_reject_encryption_before_mount(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)/'disk.dmg'; p.write_bytes(b'AEA1'+b'\0'*100)
            with self.assertRaisesRegex(ValueError, 'Encrypted'): self.m.reject_encrypted(p)
            p.write_bytes(b'encrcdsa'+b'\0'*100)
            with self.assertRaisesRegex(ValueError, 'Encrypted'): self.m.reject_encrypted(p)

    def test_empty_icon_export_blocks_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'No exported'): self.m.require_images(pathlib.Path(tmp))
            (pathlib.Path(tmp)/'icon.png').write_bytes(b'\x89PNG\r\n\x1a\n')
            self.assertEqual(self.m.require_images(pathlib.Path(tmp)), 1)

if __name__ == '__main__': unittest.main()
