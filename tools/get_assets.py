"""get_assets.py - downloads the free CC0 Poly Haven files the example uses (about 175 MB) into assets/ph.

    blender -b --factory-startup --python tools/get_assets.py

Exact list in tools/assets.json: 27 models (glTF 1k), 14 textures (2k colour, normal, roughness),
4 skies (2k .hdr). Safe to run again: finished files are skipped. Poly Haven assets are CC0
(public domain), see polyhaven.com/license.
"""
import json, os, sys, time, urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DST = os.environ.get('TS_PH') or os.path.join(ROOT, 'assets', 'ph')
UA = {'User-Agent': 'ricks-clips-free-skill (CC0 asset fetch)'}
LIST = json.load(open(os.path.join(ROOT, 'tools', 'assets.json'), encoding='utf-8'))


def get(url, tries=3):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            if t == tries - 1:
                raise
            print(f'   retry {url.rsplit("/", 1)[-1]} ({e})', flush=True); time.sleep(3)


def save(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path + '.part', 'wb') as f:
        f.write(data)
    os.replace(path + '.part', path)
    return len(data)


def main():
    total, fails = 0, []
    jobs = [('models', m) for m in LIST['models']] + [('textures', t) for t in LIST['textures']] + [('skies', s) for s in LIST['skies']]
    for n, (kind, aid) in enumerate(jobs, 1):
        try:
            files = json.loads(get(f'https://api.polyhaven.com/files/{aid}'))
            if kind == 'models':
                g = files['gltf']['1k']['gltf']
                total += save(g['url'], os.path.join(DST, 'models', aid, f'{aid}.gltf'))
                for rel, inc in g.get('include', {}).items():
                    total += save(inc['url'], os.path.join(DST, 'models', aid, *rel.split('/')))
            elif kind == 'textures':
                for m in ('Diffuse', 'nor_gl', 'Rough'):
                    total += save(files[m]['2k']['jpg']['url'], os.path.join(DST, 'textures', aid, f'{aid}_{m}.jpg'))
            else:
                total += save(files['hdri']['2k']['hdr']['url'], os.path.join(DST, 'skies', f'{aid}.hdr'))
            print(f'  OK  {n:2d}/{len(jobs)}  {kind[:-1]:<8} {aid}', flush=True)
        except Exception as e:
            fails.append(aid); print(f'  FAIL {n:2d}/{len(jobs)}  {kind[:-1]:<8} {aid}  ({e})', flush=True)
    print(f'\nDownloaded {total / 1e6:.0f} MB into assets\\ph')
    if fails:
        print('Some files failed (internet?). Run GET-ASSETS.bat again; it skips what is done.'); sys.exit(1)
    print('ALL ASSETS READY')


main()
