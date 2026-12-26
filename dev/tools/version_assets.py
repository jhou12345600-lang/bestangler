"""Content hashes for every image the manifest references -> assets.json "ver" {path: hash}. The game appends ?v=<hash>
so a browser never pairs a cached old image with new frame data. Run last, after every asset change.
python3 -I version_assets.py OUT_DIR"""
import sys, json, hashlib, os
OUT = sys.argv[1].rstrip('/') + '/'
man = json.load(open(OUT + 'assets.json'))
files = set(man.get('atlas', []))
for sec in ('img', 'anim'):
    for v in man.get(sec, {}).values():
        if isinstance(v, dict) and v.get('f'): files.add(v['f'])
for root in ('spine', 'lib'):   # Spine exports and the lazily loaded runtime
    for dp, dn, fn in os.walk(OUT + root):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), OUT)
            if root == 'spine' or f.startswith('spine') or f.startswith('title3d'): files.add(rel)
for mk in ('title', 'title4'):   # 登入首頁 3D：模型（與眨眼貼圖）
    t = man.get('meta', {}).get(mk, {}); t = t.get('glb', t) if mk == 'title' else t
    files.update(v for v in t.values() if isinstance(v, str))
ver = {}
for f in sorted(files):
    if os.path.exists(OUT + f): ver[f] = hashlib.md5(open(OUT + f, 'rb').read()).hexdigest()[:8]
man['ver'] = ver
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('versioned', len(ver), 'files')
