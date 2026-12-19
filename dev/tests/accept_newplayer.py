# acceptance run for one character, the way a new player does it: title -> 新手馬上玩 -> pick the character -> confirm -> lobby ->
# pond 1 -> idle, walk right/left, cast, wait, bite + hookset, fight while reeling, landing, catch display. Records an mp4,
# a contact sheet, the game states seen, page errors and failed requests.
import subprocess as _sp, sys, time, os, json, functools
_sp.run(['/home/claude/work/ensure_serve.sh'], stdout=_sp.DEVNULL)
print = functools.partial(print, flush=True)
from playwright.sync_api import sync_playwright
from PIL import Image
URL, CH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 1280, 720
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
RD = f'/tmp/rec_{CH}'; os.makedirs(RD, exist_ok=True); [os.remove(f'{RD}/{f}') for f in os.listdir(RD)]
res = {'char': CH}
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': W, 'height': H}); ev = pg.evaluate; errs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('response', lambda r: bad.append(f'{r.status} {r.url}') if r.status >= 400 else None)
    pg.on('requestfailed', lambda r: bad.append(f'failed {r.url}'))
    pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    box = ev("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    def tap(x, y): lw, lh = ev('[LW,LH]'); pg.mouse.click(box[0] + x * box[2] / lw, box[1] + y * box[3] / lh)
    tap(ev('LW') / 2, 900); pg.wait_for_function('scene === charSelectScene && fade === 0', timeout=60000); pg.wait_for_timeout(1200)
    px = ev('PX'); c = ev(f"SEL_CARDS.find(c=>c.id==='{CH}')"); sz = ev(f"uiSize('select/character-{c['n']}')")
    tap(px + c['x'] + sz['w'] / 2, c['y'] + sz['h'] / 2); pg.wait_for_timeout(900); res['selected'] = ev('charSelectScene.sel')
    pg.screenshot(path=f'{RD}/s0_select.jpg', type='jpeg', quality=85)
    tap(px + 360, 1176); pg.wait_for_timeout(700); tap(px + 270, 800)
    pg.wait_for_function('scene === lobbyScene && fade === 0', timeout=60000); pg.wait_for_timeout(1000)
    res['saved_char'] = ev('[S.char, S.charPicked]'); pg.screenshot(path=f'{RD}/s1_lobby.jpg', type='jpeg', quality=85)
    ev("S.ep = Math.max(S.ep, 0); enterPond(PONDS.find(q=>q.id===1), true)")
    pg.wait_for_function('scene === pond && fade === 0', timeout=120000); ev('modals.length=0'); pg.wait_for_timeout(1500)
    res['pond_char'] = ev('charKey(S.char)')
    pg.clock.install(); pg.clock.pause_at(int(ev('Date.now()')) + 1000); FPS = 12; n = [0]; log = []
    def grab(sec, label):
        for _ in range(int(sec * FPS)):
            pg.clock.run_for(int(1000 / FPS)); pg.screenshot(path=f'{RD}/{n[0]:04d}.jpg', quality=82, type='jpeg')
            log.append([n[0], label, ev('scene === pond ? pond.st : "catch"'), ev('scene === pond ? Math.round(pond.p ? pond.x || 0 : 0) : 0') if False else None]); n[0] += 1
    grab(1.2, 'idle'); x0 = ev('Math.round(pond.wx * 100) / 100')
    pg.keyboard.down('ArrowRight'); grab(1.8, 'walk right'); pg.keyboard.up('ArrowRight'); x1 = ev('Math.round(pond.wx * 100) / 100')
    pg.keyboard.down('ArrowLeft'); grab(1.8, 'walk left'); pg.keyboard.up('ArrowLeft'); x2 = ev('Math.round(pond.wx * 100) / 100'); grab(.6, 'stop')
    res['walk_x'] = [x0, x1, x2]
    ev('pond.startCast(.6)'); grab(4.5, 'cast + wait')
    ev("(()=>{ const f = pond.float || pond.lure; pond.hook(pond.p.fish[0], f ? {x:f.x, z:f.z} : null, false, 30); })()"); grab(1.8, 'bite + hookset')
    ev('pond.reel = 1'); grab(3.0, 'fight + reel'); ev('pond.reel = 0')
    ev("pond.fish.U = 0; pond.fish.phase='surface'; pond.view='surface'; pond.line.L = 2"); grab(1.0, 'landing')
    for _ in range(200):
        if ev('scene === catchScene && fade === 0'): break
        grab(.25, 'landing')
    grab(3, 'catch display')
    res['frames'] = n[0]; res['states'] = []
    for l in log:
        k = (l[1], l[2])
        if k not in [tuple(x) for x in res['states']]: res['states'].append(list(k))
    res['page_errors'] = errs[:8]; res['bad_requests'] = bad[:8]
    b.close()
_sp.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', f'{RD}/%04d.jpg', '-vf', 'scale=960:-2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', OUT + '.mp4'])
fs = sorted(f for f in os.listdir(RD) if f[0].isdigit()); pick = [f'{RD}/s0_select.jpg', f'{RD}/s1_lobby.jpg'] + [f'{RD}/' + fs[int(i * (len(fs) - 1) / 7)] for i in range(8)]
ims = [Image.open(f).convert('RGB').resize((480, 270)) for f in pick]; sh = Image.new('RGB', (480 * 5, 540))
for i, im in enumerate(ims): sh.paste(im, ((i % 5) * 480, (i // 5) * 270))
sh.save(OUT + '_sheet.jpg', quality=85)
json.dump(res, open(OUT + '.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False))
