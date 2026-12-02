"""doctor.py - checks that everything the skill needs is in place. Runs inside Blender:

    blender -b --factory-startup --python tools/doctor.py

Prints one PASS or FAIL line per check, with the fix for each FAIL, then ALL CHECKS PASSED.
"""
import json, os, shutil, sys, tempfile

# Blender prints render progress straight to the console; send that to nowhere and keep only our lines.
_OUT = os.fdopen(os.dup(1), 'w', buffering=1, encoding='utf-8', errors='replace')
_NULL = os.open(os.devnull, os.O_WRONLY)
os.dup2(_NULL, 1)
sys.stdout = _OUT

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
results = []


def line(ok, what, fix=''):
    results.append(ok)
    print(f'  {"PASS" if ok else "FAIL"}  {what}' + ('' if ok else f'\n        fix: {fix}'), flush=True)


def main():
    print('\nDOCTOR  Toon Story Shorts (free skill)\n')
    import bpy
    v = bpy.app.version
    line(v[:2] == (4, 5), f'Blender {v[0]}.{v[1]}.{v[2]} (needs 4.5 LTS)', 'download Blender 4.5 LTS portable (.zip) from blender.org and extract it into tools\\blender')
    try:
        import numpy; line(True, f'numpy {numpy.__version__} (inside Blender)')
    except Exception as e:
        line(False, 'numpy', f'reinstall Blender 4.5 ({e})')
    try:
        import aud; aud.Device; line(True, 'audio reader (for the loudness check)')
    except Exception as e:
        line(False, 'audio reader', f'reinstall Blender 4.5 ({e})')
    try:
        tmp = tempfile.mkdtemp(); sc = bpy.context.scene
        sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = sc.render.resolution_y = 64
        sc.eevee.taa_render_samples = 1; sc.render.filepath = os.path.join(tmp, 't.png')
        bpy.ops.render.render(write_still=True)
        ok = os.path.exists(os.path.join(tmp, 't.png')); shutil.rmtree(tmp, ignore_errors=True)
        line(ok, 'Eevee renders a test frame on this PC', 'update your graphics driver, then run DOCTOR again')
    except Exception as e:
        line(False, 'Eevee renders a test frame', f'update your graphics driver ({e})')
    lst = json.load(open(os.path.join(ROOT, 'tools', 'assets.json'), encoding='utf-8'))
    ph = os.environ.get('TS_PH') or os.path.join(ROOT, 'assets', 'ph')
    miss = [m for m in lst['models'] if not os.path.exists(os.path.join(ph, 'models', m, f'{m}.gltf'))]
    miss += [t for t in lst['textures'] for k in ('Diffuse', 'nor_gl', 'Rough') if not os.path.exists(os.path.join(ph, 'textures', t, f'{t}_{k}.jpg'))]
    miss += [s for s in lst['skies'] if not os.path.exists(os.path.join(ph, 'skies', f'{s}.hdr'))]
    n = len(lst['models']) + 3 * len(lst['textures']) + len(lst['skies'])
    line(not miss, f'Poly Haven assets {n - len(miss)}/{n} files', 'double-click GET-ASSETS.bat (about 175 MB, free CC0)')
    need = ['tools/bl/lib.py', 'tools/bl/ep01.py', 'tools/bl/ph.py', 'tools/check.py', 'examples/ep01_hanoi/ep01_upgrade.py',
            'examples/ep01_hanoi/ep01_extras.blend', 'examples/ep01_hanoi/ep01_curves.json', 'tools/bl/faces/atlas_benji.png', 'tools/bl/cards/poster.png']
    gone = [p for p in need if not os.path.exists(os.path.join(ROOT, *p.split('/')))]
    line(not gone, 'skill files complete', 'download the zip again (missing: ' + ', '.join(gone) + ')')
    try:
        os.makedirs(os.path.join(ROOT, 'episodes'), exist_ok=True)
        t = os.path.join(ROOT, 'episodes', '.write_test'); open(t, 'w').write('ok'); os.remove(t)
        line(True, 'project folder is writable')
    except Exception as e:
        line(False, 'project folder is writable', f'move the folder to Desktop or Documents ({e})')
    free = shutil.disk_usage(ROOT).free / 1e9
    line(free >= 10, f'free disk space {free:.0f} GB (needs 10 GB for frames)', 'free up disk space')
    os.makedirs(os.path.join(ROOT, 'check'), exist_ok=True)
    bad = len(results) - sum(results)
    print('\n' + (f'ALL {len(results)} CHECKS PASSED' if not bad else f'{bad} CHECK(S) FAILED - do the fix lines above, then run DOCTOR again'), flush=True)
    sys.exit(1 if bad else 0)


main()
