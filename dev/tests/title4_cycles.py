"""V4 演出時間軸驗證：固定時鐘連跑 10 個循環（140 秒、每格 1/30 秒），檢查每圈：
魚出水剛好 1 次、入水剛好 1 次、出水當格就有水花、出水點在水面（y≈0）、注視在出水前開始、每圈開始時粒子歸零。python3 title4_cycles.py URL"""
import sys, json
from playwright.sync_api import sync_playwright
URL = sys.argv[1]
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 360, 'height': 640})
    pg.goto(URL + '?v4test=1'); pg.wait_for_function('V4.state==="on"', timeout=180000)
    res = pg.evaluate("""(()=>{ V4.freeze = true; const g = V4.g3; g.seek(0); const T = g.timeline(); const cyc = {}; let prev = g.state();
      for (let i = 0; i < 30 * 140; i++) { g.frame(1/30); const s = g.state(); const c = cyc[s.cycle] = cyc[s.cycle] || { breach: 0, entry: 0, splashAtBreach: null, breachY: null, lookBeforeBreach: false, startParticles: null, t0: null };
        if (c.startParticles === null) { c.startParticles = s.particles; c.t0 = s.t; }
        const pa = prev.fish && prev.fish.air, na = s.fish && s.fish.air;
        if (!pa && na && prev.cycle === s.cycle) { c.breach++; c.splashAtBreach = s.particles > 0; c.breachY = s.fish.y; c.lookBeforeBreach = prev.looks[0] + prev.looks[1] > .9; }
        if (pa && !na && prev.cycle === s.cycle) c.entry++;
        prev = s; }
      return { T, cyc }; })()""")
    b.close()
T, C = res['T'], res['cyc']
ok_all = True
for k in sorted(C, key=int)[:10]:
    c = C[k]; ok = c['breach'] == 1 and c['entry'] == 1 and c['splashAtBreach'] and abs(c['breachY']) < .25 and c['lookBeforeBreach'] and (c['startParticles'] == 0 or int(k) == 0)
    ok_all &= ok; print('PASS' if ok else 'FAIL', 'cycle', k, json.dumps(c))
print('timeline', json.dumps(T)); print('ALL', 'PASS' if ok_all else 'FAIL')
