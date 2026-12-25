# D 方案 異常操作: 空揚、收線（取消）、脫鉤、斷線、連續拋投、切換釣竿、暫停後繼續、重進魚池 — for one character with a
# cast rod (so the reel transitions run too). Each step records the frames drawn; at the end of every step she must be
# back in the standing loop (frames 1-32 of the normal set), one figure per frame, no page errors.
# python3 anomaly.py URL CHAR OUT
import sys, json, os, subprocess
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
URL, CH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
RD = f'/tmp/anom_{CH}'; os.makedirs(RD, exist_ok=True); [os.remove(f'{RD}/{f}') for f in os.listdir(RD)]
res = {'char': CH, 'steps': []}
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 1280, 'height': 720}); ev = pg.evaluate; errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    ev(f"S.char = '{'g' if CH == 'heroine' else CH}'; S.charPicked = true; S.ep = 1e6; for (const r of ['C300', '12feet']) if (!S.owned.rod.includes(r)) S.owned.rod.push(r); S.equip.rod = 'C300'")
    def enter():
        ev("enterPond(PONDS.find(q=>q.id===4), true)"); pg.wait_for_function('scene === pond && fade === 0', timeout=180000)
        ev("modals.length = 0; pond.tackleOk = () => null; if (!pond.candidates().length) pond.candidates = () => pond.p.fish.map(k => [k, 1]); DEBUG_ANG = []")
    enter()
    pg.clock.install(); pg.clock.pause_at(int(ev('Date.now()')) + 1000); n = [0]
    def grab(sec):
        for _ in range(int(sec * 12)):
            pg.clock.run_for(83); pg.screenshot(path=f'{RD}/{n[0]:04d}.jpg', quality=78, type='jpeg'); n[0] += 1
    def step(name, fn, sec):
        ev('DEBUG_ANG = []'); fn(); grab(sec)
        D = ev('DEBUG_ANG') or []; last = D[-1] if D else None
        seq = []
        for d in D:
            k = [d['key'].split('-')[-1], d['n']]
            if not seq or seq[-1] != k: seq.append(k)
        ok = bool(last) and last['n'] <= 32 and ev("pond.st") in ('idle',) and ev('pond.act === null || pond.act === undefined') and max([d['draws'] for d in D] or [1]) == 1
        res['steps'].append({'step': name, 'ok': ok, 'state': ev('pond.st'), 'last': last and [last['key'], last['n']], 'seq': seq, 'frames': n[0]})
        print(name, ok, ev('pond.st'), last and (last['key'], last['n'])); json.dump(res, open(OUT + '.json', 'w'), ensure_ascii=False, indent=1)
    hook = "pond.hook(pond.p.fish[0], pond.float ? {x: pond.float.x, z: pond.float.z} : null, false, 30)"
    step('空揚（沒有魚時揚竿）', lambda: (ev('pond.startCast(.6)'), grab(3), ev('pond.strike()')), 3)
    step('收線取消（等魚時收回）', lambda: (ev('pond.startCast(.6)'), grab(2.5), ev('pond.retrieve()')), 2.5)
    step('脫鉤', lambda: (ev('pond.startCast(.6)'), grab(2.5), ev(hook), grab(1.5), ev("pond.lose('escape')")), 4)
    step('斷線', lambda: (ev('pond.startCast(.6)'), grab(2.5), ev(hook), grab(1.5), ev("pond.lose('broken')")), 4)
    step('連續拋投', lambda: (ev('pond.startCast(.6)'), grab(1.6), ev('pond.retrieve()'), grab(1.4), ev('pond.startCast(.4)'), grab(1.6), ev('pond.retrieve()')), 2.5)
    step('切換釣竿（手竿→投竿）', lambda: (ev("S.equip.rod = '12feet'"), grab(1), ev("S.equip.rod = 'C300'")), 1.5)
    step('暫停後繼續（時間停 5 秒）', lambda: (ev('pond.startCast(.6)'), grab(1.5), pg.wait_for_timeout(5000), grab(1.5), ev('pond.retrieve()')), 2.5)
    def reenter():   # leave for the lobby and come back (the paused test clock is stepped while the scenes fade)
        ev('go(lobbyScene)')
        for _ in range(60):
            pg.clock.run_for(100)
            if ev('scene === lobbyScene && fade === 0'): break
        ev("enterPond(PONDS.find(q=>q.id===4), true)")
        for _ in range(600):
            pg.clock.run_for(100)
            if ev('scene === pond && fade === 0'): break
            pg.wait_for_timeout(50)
        ev("modals.length = 0; pond.tackleOk = () => null; if (!pond.candidates().length) pond.candidates = () => pond.p.fish.map(k => [k, 1])")
    step('重進魚池', reenter, 2)
    res['page_errors'] = errs[:8]; b.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '12', '-i', f'{RD}/%04d.jpg', '-vf', 'scale=960:-2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', OUT + '.mp4'])
json.dump(res, open(OUT + '.json', 'w'), ensure_ascii=False, indent=1); print('errors', res['page_errors'])
