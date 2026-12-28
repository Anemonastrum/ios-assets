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


class PackagingChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)

    def test_manifest_selects_device_and_deduplicates_images(self):
        identity={'Info':{'DeviceClass':'d73ap'},'Manifest':{'OS':{'Info':{'Path':'os.dmg'}},'Cryptex1,AppOS':{'Info':{'Path':'app.dmg'}}}}
        manifest={'SupportedProductTypes':['iPhone15,2'],'BuildIdentities':[identity,identity]}
        self.assertEqual(self.m.image_paths(manifest,'iPhone15,2',{'d73ap'}), ['os.dmg','app.dmg'])
        with self.assertRaises(ValueError): self.m.image_paths(manifest,'iPhone99,9',{'d73ap'})
        identity['Manifest']['OS']['Info']['Path']='../escape.dmg'
        with self.assertRaises(ValueError): self.m.image_paths(manifest,'iPhone15,2',{'d73ap'})

    def test_bundle_integrity_and_hashes(self):
        import json, zipfile, hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)/'payload'; root.mkdir()
            (root/'icon.png').write_bytes(b'icon')
            out=pathlib.Path(tmp)/'bundle.zip'
            rows=self.m.archive(root,out)
            self.assertEqual(rows[0]['sha256'],hashlib.sha256(b'icon').hexdigest())
            with zipfile.ZipFile(out) as z:
                self.assertIsNone(z.testzip()); self.assertEqual(z.read('icon.png'),b'icon')

    def test_partial_release_metadata_rejected(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'a.zip'; p.write_bytes(b'zip')
            good={'name':'a.zip','size':3,'digest':'sha256:'+hashlib.sha256(b'zip').hexdigest(),'state':'uploaded'}
            self.m.verify_assets([p],[good])
            with self.assertRaises(ValueError): self.m.verify_assets([p],[])
            with self.assertRaises(ValueError): self.m.verify_assets([p],[dict(good,size=2)])

    def test_insufficient_disk_rejected(self):
        with self.assertRaisesRegex(ValueError,'disk'): self.m.check_space(100,99)
        self.m.check_space(100,101)


class ReviewRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)

    def test_unreadable_tree_raises_instead_of_silently_skipping(self):
        from unittest.mock import patch
        def denied(root, **kwargs):
            if kwargs.get('onerror'): kwargs['onerror'](PermissionError('fixture denied'))
            return iter([])
        with patch.object(self.m.os,'walk',side_effect=denied):
            with self.assertRaises(PermissionError): list(self.m.files(pathlib.Path('/fixture')))

    def test_remote_image_inventory_uses_uncompressed_member_size(self):
        import io,zipfile,re
        from unittest.mock import patch
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z: z.writestr('os.dmg',b'a'*100000)
        content=buf.getvalue()
        class Reply(io.BytesIO):
            status=206
            url='https://updates.cdn-apple.com/test.ipsw'
        def respond(request, **kwargs):
            value=request.get_header('Range')
            start,end=map(int,re.fullmatch(r'bytes=(\d+)-(\d+)',value).groups())
            end=min(end,len(content)-1)
            r=Reply(content[start:end+1]); r.headers={'Content-Range':f'bytes {start}-{end}/{len(content)}'}
            return r
        with patch.object(self.m.urllib.request,'urlopen',side_effect=respond):
            self.assertEqual(self.m.remote_image_sizes(Reply.url,['os.dmg']),{'os.dmg':100000})
        with patch.object(self.m.urllib.request,'urlopen',side_effect=respond):
            with self.assertRaisesRegex(ValueError,'missing'): self.m.remote_image_sizes(Reply.url,['missing.dmg'])

    def test_capacity_gate_uses_real_stage_budget(self):
        from unittest.mock import patch
        from collections import namedtuple
        usage=namedtuple('usage','total used free')
        with patch.object(self.m.shutil,'disk_usage',return_value=usage(10000,9000,1000)):
            with self.assertRaisesRegex(ValueError,'disk'): self.m.capacity(pathlib.Path('.'),1500,reserve=100)
            self.m.capacity(pathlib.Path('.'),800,reserve=100)


class RangedGuideChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)

    def test_ranged_pattern_fetches_resources_not_music_or_executables(self):
        import re
        pattern=re.compile(self.m.ranged_pattern())
        for path in ['/System/Library/CoreServices/SystemVersion.plist',
                     '/System/Library/CoreServices/SpringBoard.app/Assets.car',
                     '/Applications/Preferences.app/SettingsIcon.png',
                     '/System/Library/PreferenceBundles/AccountSettings.bundle/Assets.car',
                     '/System/Library/PrivateFrameworks/UIKitCore.framework/Artwork.bundle/Assets.car',
                     '/System/Library/Audio/UISounds/lock.caf']:
            self.assertIsNotNone(pattern.fullmatch(path),path)
        for path in ['/System/Library/Audio/UISounds/ringtone.m4r',
                     '/System/Library/Audio/UISounds/music.caf',
                     '/System/Library/Audio/UISounds/lock_song.caf',
                     '/Applications/Preferences.app/Preferences',
                     '/Applications/Preferences.app/music.mp3']:
            self.assertIsNone(pattern.fullmatch(path),path)

    def test_ranged_guide_command_preserves_paths_and_validates_version(self):
        import plistlib
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            work=pathlib.Path(tmp); raw=work/'resources'; raw.mkdir(); counts=dict.fromkeys(self.m.GROUPS,0)
            def tool(*args,**kwargs):
                values=list(map(str,args)); out=pathlib.Path(values[values.index('--output')+1])/'build'
                self.assertIn('--remote',values); self.assertIn('--files',values); self.assertIn('--ranged',values)
                self.assertNotIn('--lookup',values); self.assertNotIn('--flat',values)
                for path in ['System/Library/CoreServices/SpringBoard.app/Assets.car','Applications/Preferences.app/Icon.png',
                             'System/Library/Frameworks/UIKit.framework/Assets.car','System/Library/Audio/UISounds/lock.caf']:
                    p=out/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b'resource')
                p=out/'System/Library/CoreServices/SystemVersion.plist'; p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(plistlib.dumps({'ProductVersion':'27.3','ProductBuildVersion':'24C69'}))
            firmware={'url':'https://updates.cdn-apple.com/x.ipsw','version':'27.3','buildid':'24C69'}
            with patch.object(self.m,'run',side_effect=tool):
                self.m.ranged_resources('ipsw','iPhone12,5',firmware,work,raw,counts)
            self.m.require_groups(counts)
            self.assertTrue((raw/'SpringBoard/System/Library/CoreServices/SpringBoard.app/Assets.car').is_file())
            with patch.object(self.m,'run',side_effect=tool):
                with self.assertRaisesRegex(ValueError,'version/build'):
                    self.m.ranged_resources('ipsw','iPhone12,5',dict(firmware,buildid='wrong'),work,raw,counts)


class CatalogCompatibilityChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)
    def test_decoder_copy_normalizes_only_unused_bom_slots(self):
        import struct
        with tempfile.TemporaryDirectory() as tmp:
            source=pathlib.Path(tmp)/'Assets.car'; target=pathlib.Path(tmp)/'decode.car'
            original=struct.pack('>8s6I',b'BOMStore',1,2,32,20,52,4)+struct.pack('>I4I',2,0,0,0xffffffff,0xffffffff)+b'\0'*4
            source.write_bytes(original)
            self.assertEqual(self.m.decoder_catalog(source,target),1)
            self.assertEqual(source.read_bytes(),original)
            self.assertEqual(struct.unpack_from('>II',target.read_bytes(),44),(0,0))
            damaged=bytearray(original); struct.pack_into('>II',damaged,44,0xfffffffe,4); source.write_bytes(damaged)
            with self.assertRaisesRegex(ValueError,'bounds'): self.m.decoder_catalog(source,target)


class ReleaseFlowChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)
    def test_draft_looked_up_by_id_and_publish_follows_verified_upload(self):
        import os,json,hashlib
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            work=pathlib.Path(tmp); output=work/'release'; output.mkdir()
            (output/'a.zip').write_bytes(b'zip'); (work/'release.json').write_text(json.dumps({'title':'test','tag':'test-tag'}))
            (work/'release-notes.md').write_text('test')
            summary=work/'summary'; calls=[]
            draft={'id':123,'tag_name':'test-tag','draft':True,'target_commitish':'abc'}
            assets=[{'name':'a.zip','size':3,'digest':'sha256:'+hashlib.sha256(b'zip').hexdigest(),'state':'uploaded'}]
            def read(cmd,**kwargs):
                endpoint=cmd[2]
                if endpoint.endswith('/releases?per_page=100'): return json.dumps([draft]).encode()
                if endpoint.endswith('/releases/123/assets?per_page=100'): return json.dumps(assets).encode()
                if endpoint.endswith('/releases/123'): return json.dumps(dict(draft,draft=False,published_at='date',html_url='url')).encode()
                self.fail('Unexpected endpoint: '+endpoint)
            with patch.dict(os.environ,{'GITHUB_SHA':'abc','GITHUB_REPOSITORY':'o/r','GITHUB_STEP_SUMMARY':str(summary)}),patch.object(self.m,'run',side_effect=lambda *args,**kwargs:calls.append(tuple(map(str,args)))),patch.object(self.m.subprocess,'check_output',side_effect=read):
                self.m.release(work,output)
            self.assertEqual(calls[-1],('gh','api','repos/o/r/releases/123','--method','PATCH','-F','draft=false'))
            self.assertEqual(summary.read_text(),'Release: url\n')


class BroadIconChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('extract', SOURCE)
        cls.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.m)
    def test_scope_and_categories_cover_apps_settings_status_control_and_shared(self):
        import re
        pattern=re.compile(self.m.ranged_pattern())
        cases={
          'Applications/MobileSafari.app/Assets.car':('SystemAppIcons',),
          'System/Applications/Camera.app/AppIcon.png':('SystemAppIcons',),
          'System/Library/CoreServices/ManagedApp.app/Assets.car':('SystemAppIcons',),
          'System/Library/PrivateFrameworks/PreferencesUI.framework/Assets.car':('SettingsIcons',),
          'System/Library/PrivateFrameworks/SettingsFoundation.framework/Assets.car':('SettingsIcons',),
          'System/Library/PreferenceBundles/WiFiSettings.bundle/Icon.png':('SettingsIcons',),
          'System/Library/ControlCenter/Bundles/WiFiModule.bundle/Assets.car':('ControlCenterIcons',),
          'System/Library/PrivateFrameworks/ControlCenterUIKit.framework/Assets.car':('ControlCenterIcons',),
          'System/Library/PrivateFrameworks/StatusBarUI.framework/Assets.car':('StatusBarIcons',),
          'System/Library/CoreServices/SpringBoard.app/Assets.car':('StatusBarIcons','ControlCenterIcons'),
          'System/Library/CoreServices/CoreGlyphs.bundle/Assets.car':('SharedIcons',),
          'System/Library/PrivateFrameworks/SFSymbols.framework/Symbols.symbols':('SharedIcons',),
        }
        for path,wanted in cases.items():
            with self.subTest(path=path):
                self.assertIsNotNone(pattern.fullmatch('/'+path))
                self.assertIsNotNone(self.m.group(path))
                self.assertTrue(set(wanted)<=set(self.m.icon_categories(path)))
        for path in ['/Applications/Music.app/song.m4a','/Applications/Music.app/tune.caf','/System/Library/Audio/UISounds/ringtone.caf','/Applications/Camera.app/Camera']:
            self.assertIsNone(pattern.fullmatch(path))
    def test_icon_bundle_contains_original_and_exports_with_coverage(self):
        import json,zipfile
        with tempfile.TemporaryDirectory() as tmp:
            work=pathlib.Path(tmp); raw=work/'raw'; icons=work/'icons'; out=work/'out'
            raw.mkdir(); icons.mkdir(); out.mkdir()
            path='SystemApps/Applications/Camera.app/Assets.car'
            original=raw/path; original.parent.mkdir(parents=True); original.write_bytes(b'original')
            rendered=icons/(path+'.export')/'icon.png'; rendered.parent.mkdir(parents=True); rendered.write_bytes(b'image')
            inventory={}; report=self.m.icon_bundles(raw,icons,out,inventory,[{'catalog':path,'exit_code':0}])
            self.assertEqual(report['SystemAppIcons']['original_files'],1)
            self.assertEqual(report['SystemAppIcons']['exported_images'],1)
            self.assertIn('Camera.app',str(report['SystemAppIcons']['bundles']))
            self.assertFalse(report['SettingsIcons']['complete'])
            with zipfile.ZipFile(out/'SystemAppIcons.zip') as z:
                self.assertEqual(z.read('originals/'+path),b'original')
                self.assertEqual(z.read('exports/'+path+'.export/icon.png'),b'image')

if __name__ == '__main__': unittest.main()
