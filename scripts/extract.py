#!/usr/bin/env python3
"""Actions-only iOS resources; no encryption keys or firmware modification."""
import os
import pathlib
import re
import urllib.parse

RESOURCE_EXT = {'.car','.png','.jpg','.jpeg','.pdf','.svg','.heic','.heif','.webp','.tiff','.tif','.icns','.strings','.stringsdict','.plist','.loctable'}
SOUNDS = {'lock','unlock','photoShutter','Tock','key_press_click','key_press_delete','key_press_modifier',
          'keyboard_press','keyboard_press_clear','keyboard_press_delete','keyboard_press_normal','begin_record','end_record'}
GROUPS = ('UIKit','SpringBoard','Preferences','Sounds')

def resolve(version, rows):
    matches = [r for r in rows if version == 'latest' or r['version'] == version]
    if not matches:
        raise ValueError('Unsupported model/version pair. Available versions: ' + ', '.join(dict.fromkeys(r['version'] for r in rows)))
    return max(matches, key=lambda r: (tuple(int(n) for n in re.findall(r'\d+',r['version'])), r.get('releasedate',''), r['buildid']))

def validate_url(url):
    p=urllib.parse.urlsplit(url)
    host=(p.hostname or '').lower()
    if p.scheme != 'https' or p.username or p.password or p.port not in (None,443) or not (host.endswith('.cdn-apple.com') or host in {'appldnld.apple.com','secure-appldnld.apple.com'}):
        raise ValueError('Firmware URL must use an approved Apple HTTPS host')

def group(path):
    p=pathlib.PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts: return None
    if 'Audio' in p.parts and 'UISounds' in p.parts:
        return 'Sounds' if p.suffix.lower() in {'.caf','.aif','.aiff','.wav'} and p.stem in SOUNDS else None
    if p.suffix.lower() not in RESOURCE_EXT: return None
    if 'SpringBoard.app' in p.parts: return 'SpringBoard'
    if 'Preferences.app' in p.parts or 'PreferenceBundles' in p.parts or 'PreferenceLoader' in p.parts or 'Preferences.framework' in p.parts: return 'Preferences'
    if any(part in {'UIKit.framework','UIKitCore.framework','UIKitServices.framework','UIKitArtwork.bundle','UIKitCoreArtwork.bundle'} for part in p.parts): return 'UIKit'
    return None

def files(root):
    root=pathlib.Path(root)
    for parent, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (pathlib.Path(parent)/d).is_symlink())
        for name in sorted(names):
            path=pathlib.Path(parent)/name
            if path.is_file() and not path.is_symlink(): yield path

def require_groups(counts):
    missing=[g for g in GROUPS if not counts.get(g)]
    if missing: raise ValueError('Missing required resources: '+', '.join(missing))

def reject_encrypted(path):
    with open(path,'rb') as f: header=f.read(8)
    if header.startswith((b'AEA1',b'encrcdsa',b'cdsaencr')) or str(path).lower().endswith('.aea'):
        raise ValueError('Encrypted firmware image unsupported; no decryption or key lookup performed. Choose an unencrypted IPSW.')

def require_images(root):
    count=sum(p.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.tiff','.heic','.heif'} for p in files(root))
    if not count: raise ValueError('No exported catalog images; release blocked')
    return count
