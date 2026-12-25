import base64, json, sys
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
cfg=json.load(open(sys.argv[1])); out=sys.argv[2]
with sync_playwright() as p:
    b=p.chromium.launch(args=ARGS); pg=b.new_page(); pg.on('pageerror',lambda e:print('ERR',e))
    pg.goto('http://localhost:8790/dress.html'); pg.wait_for_function('window.ready')
    info=pg.evaluate('o => dress(o)', cfg); print(json.dumps(info))
    open(out,'wb').write(base64.b64decode(pg.evaluate('R.b64')))
    b.close()
