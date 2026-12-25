# render tarpon poses: python3 render_fish.py jobs.json
import base64, json, sys
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
jobs=json.loads(open(sys.argv[1]).read())
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(); pg.on('pageerror', lambda e: print('ERR', e))
    pg.goto('http://localhost:8790/fishrig.html'); pg.wait_for_function('window.ready')
    pg.evaluate("load('fish/tarpon.fbx','%s','fish/env.jpg',%d,%s)" % (jobs.get('tex','fish/tarpon4x.png'), jobs.get('sub',2), json.dumps(jobs.get('nrm','fish/tarpon_n.png'))))
    for j in jobs['items']:
        pg.evaluate(f"posefish({json.dumps(j['P'])})")
        if j['P'].get('jaw'): pg.evaluate("mouthDark(1.4,3.0,[0.16,0.07,0.07])")
        d=pg.evaluate(f"shot({j['W']},{j['H']},{json.dumps(j['O'])})")
        open(j['out'],'wb').write(base64.b64decode(d.split(',')[1]))
        json.dump(pg.evaluate('F.pts'),open(j['out']+'.json','w'))
    b.close()
