# stage 1: front orthographic render of a character's bare head (rest pose) + the camera box -> front_<cid>.png / front_<cid>.json
import sys, json, base64, io; sys.path.insert(0, '/home/claude/char3d')
import char7
from PIL import Image
from playwright.sync_api import sync_playwright
cid = sys.argv[1]; head = sys.argv[2] if len(sys.argv) > 2 else None
c = char7.CHARS[cid]; c['steps'] = []
if head: c['tex'] = dict(c['tex'], head=head)
N = 1024
with sync_playwright() as p:
    b, pg = char7.open_page(p, cid)
    r = pg.evaluate("""N => { resetPose(); R.model.updateMatrixWorld(true); const m = O.mainMesh(), rw = O.restWorld(m), L = R.L;
      // head box from vertices mostly on the Head bone
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z1 = -1e9; const bi = m.skeleton.bones;
      const si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight;
      for (let i = 0; i < rw.length / 3; i++) { let w = 0; for (let k = 0; k < 4; k++) if (/Head/.test(bi[si.getComponent(i, k)].name)) w += sw.getComponent(i, k); if (w < .6) continue;
        x0 = Math.min(x0, rw[i * 3]); x1 = Math.max(x1, rw[i * 3]); y0 = Math.min(y0, rw[i * 3 + 1]); y1 = Math.max(y1, rw[i * 3 + 1]); z1 = Math.max(z1, rw[i * 3 + 2]); }
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, S = Math.max(x1 - x0, y1 - y0) * 1.25;
      const cam = new THREE.OrthographicCamera(-S / 2, S / 2, S / 2, -S / 2, 1, 2000); cam.position.set(cx, cy, z1 + 500); cam.lookAt(cx, cy, z1);
      R.renderer.setSize(N, N, false); R.renderer.render(R.scene, cam);
      const url = R.renderer.domElement.toDataURL('image/png');
      // albedo pass (texture colour only, no lighting) for colour matching
      const keep = m.material; m.material = m.material.map(mt => new THREE.MeshBasicMaterial({ map: mt.map, transparent: mt.transparent, alphaTest: mt.alphaTest || 0, side: mt.side }));
      const hid = []; R.scene.traverse(o => { if (o.isMesh && o !== m && o.visible) { hid.push(o); o.visible = false; } });
      R.renderer.render(R.scene, cam); const alb = R.renderer.domElement.toDataURL('image/png'); m.material = keep; hid.forEach(o => o.visible = true);
      return { url, alb, cx, cy, S, z1 }; }""", N)
    b.close()
Image.open(io.BytesIO(base64.b64decode(r.pop('url').split(',')[1]))).save(f'front_{cid}.png')
Image.open(io.BytesIO(base64.b64decode(r.pop('alb').split(',')[1]))).save(f'front_{cid}_alb.png')
json.dump(r, open(f'front_{cid}.json', 'w')); print(cid, r)
