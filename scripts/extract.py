#!/usr/bin/env python3
"""Actions-only iOS resources using documented ipsw ranged extraction."""
import os
import pathlib
import re
import urllib.parse

RESOURCE_EXT = {'.symbols','.glyphs','.iconset','.svgz','.jp2','.car','.png','.jpg','.jpeg','.pdf','.svg','.heic','.heif','.webp','.tiff','.tif','.icns','.strings','.stringsdict','.plist','.loctable'}
SOUNDS = {'lock','unlock','photoShutter','Tock','key_press_click','key_press_delete','key_press_modifier',
          'keyboard_press','keyboard_press_clear','keyboard_press_delete','keyboard_press_normal','begin_record','end_record'}
GROUPS = ('UIKit','SpringBoard','Preferences','Sounds')
ICON_CATEGORIES = ('SettingsIcons','SystemAppIcons','StatusBarIcons','ControlCenterIcons','SharedIcons')
IMAGE_EXT = {'.png','.jpg','.jpeg','.webp','.tiff','.tif','.heic','.heif','.pdf','.svg','.svgz','.jp2','.icns'}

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

def icon_categories(path):
    p=pathlib.PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts or p.suffix.lower() not in RESOURCE_EXT: return ()
    text=p.as_posix().lower(); parts=p.parts; categories=[]
    if any(k in text for k in ('preferences','preferencebundles','preferenceloader','settings')): categories.append('SettingsIcons')
    if any(part.endswith('.app') for part in parts): categories.append('SystemAppIcons')
    if any(k in text for k in ('statusbar','springboard','springboardui','springboardfoundation')): categories.append('StatusBarIcons')
    if any(k in text for k in ('controlcenter','control-center','controlcent','ccui','ccsupport','springboard')): categories.append('ControlCenterIcons')
    if any(k in text for k in ('uikit','coreglyph','sfsymbol','sf-symbol','sfpro','symbol','glyph')): categories.append('SharedIcons')
    if not categories: categories.append('SharedIcons')
    return tuple(categories)

def group(path):
    p=pathlib.PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts: return None
    if 'Audio' in p.parts and 'UISounds' in p.parts:
        return 'Sounds' if p.suffix.lower() in {'.caf','.aif','.aiff','.wav'} and p.stem in SOUNDS else None
    if p.suffix.lower() not in RESOURCE_EXT: return None
    if 'SpringBoard.app' in p.parts: return 'SpringBoard'
    if 'SettingsIcons' in icon_categories(path): return 'Preferences'
    if any(part in {'UIKit.framework','UIKitCore.framework','UIKitServices.framework','UIKitArtwork.bundle','UIKitCoreArtwork.bundle'} for part in p.parts): return 'UIKit'
    if any(part.endswith('.app') for part in p.parts): return 'SystemApps'
    if 'ControlCenterIcons' in icon_categories(path): return 'ControlCenter'
    if 'StatusBarIcons' in icon_categories(path): return 'StatusBar'
    return 'Shared'

def files(root):
    import stat
    def fail(error): raise error
    root=pathlib.Path(root)
    for parent, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        dirs[:] = sorted(d for d in dirs if not stat.S_ISLNK((pathlib.Path(parent)/d).lstat().st_mode))
        for name in sorted(names):
            path=pathlib.Path(parent)/name
            if stat.S_ISREG(path.lstat().st_mode): yield path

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

import argparse
import hashlib
import json
import plistlib
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

IPSW_VERSION = '3.1.764'
TOOL_HASH = {'arm64':'bbb696f54d2b365bf808faafc0a7d11cfcd1243791dcb54496904b1df25e823d',
             'x86_64':'8aee35509bc6798878433923006f846156e83046a12965e37946c3c333e55ec1'}

def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, **kwargs)

def digest(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def get_json(url):
    with urllib.request.urlopen(url,timeout=60) as r: return json.load(r)

def check_space(needed, available):
    if available < needed: raise ValueError(f'Insufficient runner disk: need {needed} bytes, have {available}')


class HTTPRangeFile:
    """Seekable metadata reader; never download whole firmware for ZIP inventory."""
    def __init__(self,url):
        self.url=url; self.position=0
        request=urllib.request.Request(url,headers={'Range':'bytes=0-0'})
        with urllib.request.urlopen(request,timeout=60) as r:
            validate_url(r.url)
            match=re.fullmatch(r'bytes 0-0/(\d+)',r.headers.get('Content-Range',''))
            if r.status!=206 or not match or len(r.read(2))!=1: raise ValueError('Firmware endpoint requires exact HTTP ranges')
            self.size=int(match.group(1))
    def tell(self): return self.position
    def seekable(self): return True
    def seek(self,offset,whence=0):
        self.position=offset if whence==0 else self.position+offset if whence==1 else self.size+offset
        if self.position<0: raise ValueError('Negative range seek')
        return self.position
    def read(self,count=-1):
        count=min(self.size-self.position,count if count>=0 else self.size-self.position)
        if count<=0: return b''
        if count>16*1024**2: raise ValueError('ZIP metadata request exceeds 16 MiB limit')
        start=self.position; end=start+count-1
        request=urllib.request.Request(self.url,headers={'Range':f'bytes={start}-{end}'})
        with urllib.request.urlopen(request,timeout=60) as r:
            validate_url(r.url)
            if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{self.size}': raise ValueError('Unexpected firmware HTTP range')
            data=r.read(count+1)
        if len(data)!=count: raise ValueError('Truncated or oversized firmware range')
        self.position+=count
        return data

def remote_image_sizes(url,images):
    with zipfile.ZipFile(HTTPRangeFile(url)) as z:
        result={}
        for name in images:
            matches=[i for i in z.infolist() if i.filename==name]
            if len(matches)!=1: raise ValueError('Remote ZIP member missing or duplicated: '+name)
            if matches[0].flag_bits&1: raise ValueError('Encrypted ZIP member unsupported')
            result[name]=matches[0].file_size
        return result

def capacity(root,additional,reserve=512*1024**2):
    check_space(additional+reserve,shutil.disk_usage(root).free)

def image_paths(manifest, device, boards):
    if device not in manifest.get('SupportedProductTypes',[]): raise ValueError('Device absent from BuildManifest')
    found=[]
    for identity in manifest['BuildIdentities']:
        if identity.get('Info',{}).get('DeviceClass','').lower() not in boards: continue
        for key in ['OS','Cryptex1,SystemOS','Cryptex1,AppOS']:
            path=identity.get('Manifest',{}).get(key,{}).get('Info',{}).get('Path')
            if not path: continue
            p=pathlib.PurePosixPath(path)
            if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'[A-Za-z0-9_./,-]+',path): raise ValueError('Unsafe image path')
            if path not in found: found.append(path)
    if not found: raise ValueError('No device filesystem images in BuildManifest')
    return found

def archive(root, destination):
    capacity(destination.parent,sum(p.stat().st_size+1024 for p in files(root)))
    rows=[]
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in files(root):
            name=p.relative_to(root).as_posix()
            rows.append({'path':name,'size':p.stat().st_size,'sha256':digest(p)})
            z.write(p,name)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None: raise ValueError('Archive CRC failure')
    return rows

def verify_assets(paths, assets):
    uploaded={a['name']:a for a in assets}
    if set(uploaded) != {p.name for p in paths}: raise ValueError('Release asset names mismatch')
    for p in paths:
        a=uploaded[p.name]
        if a.get('state') != 'uploaded' or a['size'] != p.stat().st_size or a.get('digest') != 'sha256:'+digest(p):
            raise ValueError('Release asset verification failed: '+p.name)

def install_tool(work):
    import platform
    arch=platform.machine()
    if arch not in TOOL_HASH: raise ValueError('Unsupported runner architecture')
    url=f'https://github.com/blacktop/ipsw/releases/download/v{IPSW_VERSION}/ipsw_{IPSW_VERSION}_macOS_{arch}.tar.gz'
    package=work/'ipsw.tar.gz'
    with urllib.request.urlopen(url,timeout=120) as src, open(package,'wb') as dst: shutil.copyfileobj(src,dst)
    if digest(package) != TOOL_HASH[arch]: raise ValueError('ipsw tool checksum mismatch')
    tool=work/'ipsw'
    with tarfile.open(package) as t:
        members=[m for m in t.getmembers() if pathlib.PurePosixPath(m.name).name=='ipsw' and m.isfile()]
        if len(members)!=1: raise ValueError('Unexpected tool archive')
        with t.extractfile(members[0]) as src, open(tool,'wb') as dst: shutil.copyfileobj(src,dst)
    tool.chmod(0o755); package.unlink()
    run(tool,'version')
    for command in ['extract','car']:
        run(tool,command,'--help',stdout=subprocess.DEVNULL)
    return tool

def firmware_selection(model, version):
    match=re.search(r'\((iPhone\d+,\d+)\)$',model)
    if not match: raise ValueError('Select a listed iPhone model')
    device=match.group(1)
    data=get_json('https://api.ipsw.me/v4/device/'+device+'?type=ipsw')
    firmware=resolve(version,data['firmwares']); validate_url(firmware['url'])
    return device,data,firmware

def collect(root, output, counts):
    for p in files(root):
        relative=p.relative_to(root).as_posix(); g=group(relative)
        if not g: continue
        target=output/g/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        source_hash=digest(p)
        if target.exists():
            if digest(target)!=source_hash: raise ValueError('Resource collision: '+relative)
            continue
        capacity(output,p.stat().st_size)
        shutil.copyfile(p,target)
        if digest(target)!=source_hash: raise ValueError('Copy hash mismatch')
        counts[g]=counts.get(g,0)+1


def ranged_pattern():
    extensions='|'.join(re.escape(e[1:]) for e in sorted(RESOURCE_EXT))
    # Fetch all system app UI resources, named UI families, all library catalogs/symbol stores.
    ui=(r'Applications/[^/]+[.]app/'
        r'|System/Applications/[^/]+[.]app/'
        r'|System/Library/(?:CoreServices/[^/]+[.]app|PreferenceBundles|PreferenceLoader|ControlCenter|StatusBar)/'
        r'|System/Library/(?:PrivateFrameworks|Frameworks|CoreServices)/[^/]*(?:Preferences|Settings|UIKit|SpringBoard|StatusBar|ControlCenter|ControlCentre|CCUI|CCSupport|CoreGlyph|SFSymbol|Symbol)[^/]*/')
    sounds='|'.join(re.escape(n) for n in sorted(SOUNDS))
    return (r'^/(?:System/Library/CoreServices/SystemVersion[.]plist|(?:'+ui+r').*[.](?:'+extensions+r')'
            r'|System/Library/.*[.](?:car|symbols|glyphs)'
            r'|System/Library/Audio/UISounds/(?:[^/]+/)*(?:'+sounds+r')[.](?:caf|aif|aiff|wav))$')

def ranged_resources(tool,device,firmware,work,raw,counts):
    directory=work/'ranged-files'
    if directory.exists(): shutil.rmtree(directory)
    directory.mkdir()
    capacity(work,512*1024**2)
    run(tool,'extract','--remote','--files','--ranged','--device',device,
        '--pattern',ranged_pattern(),'--output',directory,firmware['url'])
    versions=list(directory.rglob('SystemVersion.plist'))
    if len(versions)!=1: raise ValueError('Expected one extracted SystemVersion.plist')
    with open(versions[0],'rb') as f: version=plistlib.load(f)
    if version.get('ProductVersion')!=firmware['version'] or version.get('ProductBuildVersion')!=firmware['buildid']:
        raise ValueError('Extracted filesystem version/build mismatch')
    collect(versions[0].parents[3],raw,counts)
    shutil.rmtree(directory)


def decoder_catalog(source,target):
    """Decoder-only copy; upstream rejects unused 0xffffffff BOM table slots."""
    import struct
    shutil.copyfile(source,target)
    size=target.stat().st_size
    with open(target,'r+b') as f:
        header=f.read(32)
        if len(header)!=32: raise ValueError('CAR header truncated')
        magic,version,blocks,index,length,varoffset,varlength=struct.unpack('>8s6I',header)
        if magic!=b'BOMStore' or length<4 or index+length>size: raise ValueError('CAR directory bounds invalid')
        f.seek(index); count=struct.unpack('>I',f.read(4))[0]
        if 4+count*8>length or length>16*1024**2: raise ValueError('CAR pointer bounds invalid')
        changed=0
        for n in range(count):
            a,b=struct.unpack('>II',f.read(8))
            if (a,b)==(0xffffffff,0xffffffff):
                f.seek(-8,1); f.write(b'\0'*8); changed+=1
            elif a+b>size: raise ValueError('CAR block bounds invalid')
    return changed


def icon_bundles(raw,icons,output,inventory,reports):
    """Category membership is source-based, not a claim of runtime completeness."""
    import tempfile
    coverage={}
    for category in ICON_CATEGORIES:
        with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
            root=pathlib.Path(temporary); rows=[]; bundles=set(); image_count=0; original_count=0
            for source,label in [(raw,'originals'),(icons,'exports')]:
                for p in files(source):
                    relative=p.relative_to(source).as_posix()
                    if category not in icon_categories(relative): continue
                    destination=root/label/relative; destination.parent.mkdir(parents=True,exist_ok=True)
                    os.link(p,destination)
                    if label=='originals':
                        original_count+=1
                        parts=pathlib.PurePosixPath(relative).parts
                        for n,part in enumerate(parts):
                            if part.endswith(('.app','.bundle','.framework')): bundles.add('/'.join(parts[:n+1]))
                    if p.suffix.lower() in IMAGE_EXT: image_count+=1
            failures=[r['catalog'] for r in reports if r['exit_code'] and category in icon_categories(r['catalog'])]
            inventory[category]=archive(root,output/(category+'.zip'))
            coverage[category]={'original_files':original_count,'exported_images':sum(p.suffix.lower() in IMAGE_EXT and 'exports' in p.relative_to(root).parts[:1] for p in files(root)),
                                'image_files_including_originals':image_count,'bundles':sorted(bundles),'failed_catalogs':failures,'complete':False,
                                'scope':'source-path candidates; shared resources overlap categories; no guarantee of every runtime/default icon'}
    return coverage

def extract(tool, device, data, firmware, work, output):
    url=firmware['url']
    # Probe only on runner; reject ignored or redirected non-Apple ranges.
    request=urllib.request.Request(url,headers={'Range':'bytes=0-3'})
    with urllib.request.urlopen(request,timeout=60) as response:
        validate_url(response.url)
        if response.status!=206 or response.read(4)!=b'PK\x03\x04': raise ValueError('Expected ranged ZIP firmware endpoint')
    meta=work/'metadata'; meta.mkdir()
    run(tool,'extract','--remote','--pattern','^BuildManifest[.]plist$','--output',meta,url)
    manifests=list(meta.rglob('BuildManifest.plist'))
    if len(manifests)!=1: raise ValueError('Expected one BuildManifest')
    with open(manifests[0],'rb') as f: manifest=plistlib.load(f)
    if manifest.get('ProductVersion')!=firmware['version'] or manifest.get('ProductBuildVersion')!=firmware['buildid']:
        raise ValueError('BuildManifest version/build mismatch')
    counts=dict.fromkeys(GROUPS,0); provenance=[]
    raw=work/'resources'; raw.mkdir()
    ranged_resources(tool,device,firmware,work,raw,counts)
    require_groups(counts)
    icons=work/'icons'; icons.mkdir(); reports=[]
    for catalog in sorted(raw.rglob('*.car')):
        capacity(work,catalog.stat().st_size*16)  # ponytail: export size unknown; conservative budget, fail on ENOSPC.
        relative=catalog.relative_to(raw)
        folder=icons/relative.parent/(catalog.name+'.export'); folder.mkdir(parents=True)
        report=folder/'manifest.json'; log=folder/'export.log'
        decode_input=work/'decode.car'
        normalized=decoder_catalog(catalog,decode_input)
        with open(log,'w') as out:
            result=subprocess.run([str(tool),'car',str(decode_input),'--render','--apply-orientation','--output',str(folder),'--manifest',str(report)],stdout=out,stderr=subprocess.STDOUT,timeout=600)
        decode_input.unlink()
        reports.append({'catalog':relative.as_posix(),'exit_code':result.returncode,'decoder_copy_unused_bom_slots_normalized':normalized})
        if result.returncode: print('::warning::Partial catalog export: '+relative.as_posix())
    exported=require_images(icons)
    output.mkdir(); inventory={}
    for g in sorted(counts): inventory[g]=archive(raw/g,output/(g+'.zip'))
    inventory['Icons']=archive(icons,output/'Icons.zip')
    coverage=icon_bundles(raw,icons,output,inventory,reports)
    (output/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    metadata={'device':device,'model':data['name'],'ios':firmware['version'],'build':firmware['buildid'],
              'source_url':url,'source_metadata':'https://api.ipsw.me/','download_mode':'documented ipsw --remote --files --ranged; selected APFS resources only; full IPSW/image not downloaded or hashed',
              'ipsw_tool':IPSW_VERSION,'workflow_sha':os.environ['GITHUB_SHA'],
              'run_url':os.environ['GITHUB_SERVER_URL']+'/'+os.environ['GITHUB_REPOSITORY']+'/actions/runs/'+os.environ['GITHUB_RUN_ID'],
              'images':provenance,'extraction_guide':'https://blacktop.github.io/ipsw/docs/guides/extract/','aea_handling':'ipsw built-in supported AEA extraction with published keys; no cryptanalysis','resource_counts':counts,'exported_images':exported,'catalog_exports':reports,
              'limitations':'Unsupported catalog renditions remain in original .car. No dyld executable extraction. No music/ringtones. Apple rights reserved.'}
    (output/'manifest.json').write_text(json.dumps(inventory,indent=2)+'\n')
    (output/'provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
    title=f"{data['name']} ({device}) — iOS {firmware['version']} ({firmware['buildid']})"
    tag=f"{device.replace(',','-')}-iOS-{firmware['version']}-{firmware['buildid']}-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    (work/'release.json').write_text(json.dumps({'title':title,'tag':tag}))
    partial=sum(r['exit_code']!=0 for r in reports)
    notes=f"{title}\n\nUI resources, icons and allowlisted non-musical UI sounds. Category ZIPs include originals and exports; see coverage.json for source bundles and incomplete runtime coverage.\n\nSource: {url}\n\nCatalog exports with nonzero exit: {partial}. Original catalogs preserved; see Icons.zip export logs/manifests and provenance.json for unsupported renditions. Framework executables not extracted from dyld cache. Apple assets remain subject to Apple's rights.\n\nRun: {metadata['run_url']}\n"
    (work/'release-notes.md').write_text(notes)
    (output/'SHA256SUMS').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in sorted(files(output))))

def release(work,output):
    settings=json.loads((work/'release.json').read_text()); tag=settings['tag']
    paths=sorted(files(output))
    if not paths: raise ValueError('No release files')
    run('gh','release','create',tag,'--draft','--target',os.environ['GITHUB_SHA'],'--title',settings['title'],'--notes-file',work/'release-notes.md')
    run('gh','release','upload',tag,*paths)
    candidates=json.loads(subprocess.check_output(['gh','api',f"repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100"]))
    matches=[r for r in candidates if r['tag_name']==tag and r['draft'] and r['target_commitish']==os.environ['GITHUB_SHA']]
    if len(matches)!=1: raise ValueError('Expected exactly one unpublished draft for workflow SHA')
    current=matches[0]
    assets=json.loads(subprocess.check_output(['gh','api',f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/{current['id']}/assets?per_page=100"]))
    verify_assets(paths,assets)
    endpoint=f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/{current['id']}"
    run('gh','api',endpoint,'--method','PATCH','-F','draft=false')
    current=json.loads(subprocess.check_output(['gh','api',endpoint]))
    if current['draft'] or not current['published_at']: raise ValueError('Release not published')
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f: f.write('Release: '+current['html_url']+'\n')

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['validate','extract','release']); parser.add_argument('--model'); parser.add_argument('--version',default='latest')
    args=parser.parse_args()
    if not os.environ.get('GITHUB_ACTIONS') or sys.platform!='darwin': raise ValueError('Run only on GitHub-hosted macOS Actions')
    work=pathlib.Path(os.environ['RUNNER_TEMP'])/'ios-assets'; output=work/'release'
    if args.mode=='release': release(work,output); return
    work.mkdir(exist_ok=True)
    device,data,firmware=firmware_selection(args.model,args.version)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        f.write(f"Selected: {data['name']} ({device}), iOS {firmware['version']} ({firmware['buildid']})\n")
    tool=install_tool(work)
    if args.mode=='extract': extract(tool,device,data,firmware,work,output)
    else: print('Validation passed; no firmware requested or downloaded.')

if __name__=='__main__': main()
