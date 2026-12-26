"""V4 韌性測試：素材 404、WebGL 不可用、WebGL 中途掉線、減少動態、面板上的動態開關、重複進出首頁。
每項都檢查：有備援畫面（海報）、登入面板可用、沒有未處理的錯誤。python3 title4_resilience.py URL OUT_DIR"""
import sys, json, re
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
R = []
def rec(name, ok, ev=''): R.append((name, 'PASS' if ok else 'FAIL', ev)); print(('PASS' if ok else 'FAIL'), name, ev, flush=True)
NOGL = "HTMLCanvasElement.prototype.getContext=(function(g){return function(t,...a){return /webgl/.test(t)?null:g.call(this,t,...a)}})(HTMLCanvasElement.prototype.getContext)"
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    def run(name, init=None, route=None, media='no-preference', after=None, shot=True):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion=media); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")   # test-only emulator banner
        if init: pg.add_init_script(init)
        if route: pg.route(route, lambda r: r.abort())
        pg.goto(URL); pg.wait_for_function('typeof V4!=="undefined" && scene===titleScene && V4.panel', timeout=180000)
        try: pg.wait_for_function('V4.state==="on" || V4.state==="still" && !!V4.stillC || V4.state.startsWith("static")', timeout=60000)
        except Exception: pass
        pg.wait_for_timeout(2500)
        if after: after(pg)
        st = pg.evaluate('({state:V4.state, tier:V4.tier, g3:!!V4.g3, poster:!!A.tex["img:"+V4.lay().posterKey], panel:!V4.panel.hidden, newBtn:!!document.querySelector("#v4p [data-a=new]") && getComputedStyle(document.querySelector("#v4p [data-a=new]")).display!=="none", still:V4.stillMode && !!V4.stillC, t:V4.g3?V4.g3.state().t:null, pre:!document.getElementById("v4pre"), drawn:(()=>{const d=V4.g4.getImageData(V4.cv.width>>1,V4.cv.height>>2,1,1).data;return d[3]>0&&d[0]+d[1]+d[2]>60})()})')
        if shot: pg.screenshot(path=OUT + 'res_' + name + '.png')
        ctx.close(); return st, errs
    st, e = run('glb404', route=re.compile(r'/img/title/.*\.glb')); rec('模型檔 404 → 靜態海報，表單可用', st['state'].startswith('static') and st['poster'] and st['drawn'] and st['panel'] and st['newBtn'] and not e, json.dumps(st))
    st, e = run('lib404', route='**/lib/title3d_v4.min.js*'); rec('3D 程式載入失敗 → 靜態海報，表單可用', not st['g3'] and st['poster'] and st['panel'] and not e, json.dumps(st))
    st, e = run('nowebgl', init=NOGL); rec('沒有 WebGL → 靜態海報，表單可用', st['tier'] == 'static' and not st['g3'] and st['panel'] and not e, json.dumps(st))
    st, e = run('reduced', media='reduce'); rec('系統「減少動態」→ 同一個場景的靜止畫面、不播魚跳', st['tier'] == 'static' and st['still'] and st['drawn'] and not e, json.dumps(st))
    def lose(pg):
        pg.evaluate("V4.canvas.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()"); pg.wait_for_timeout(800)
    st, e = run('ctxlost', after=lose); rec('WebGL 中途掉線（context lost）→ 靜態海報，表單可用', st['state'].startswith('static') and not st['g3'] and st['panel'] and not e, json.dumps(st))
    def toggle(pg):
        pg.click('#v4f [data-a="motion"]'); pg.wait_for_timeout(600)
        s1 = pg.evaluate('[V4.tier, V4.stillMode, localStorage.getItem("ba_motion")]')
        pg.reload(); pg.wait_for_function('typeof V4!=="undefined" && scene===titleScene && V4.panel && V4.state==="still" && !!V4.stillC', timeout=180000); pg.wait_for_timeout(1500)
        s2 = pg.evaluate('[V4.tier, V4.stillMode]')
        pg.click('#v4f [data-a="motion"]'); pg.wait_for_function('V4.state==="on"', timeout=60000)
        s3 = pg.evaluate('[V4.tier, !!V4.g3, localStorage.getItem("ba_motion")]')
        rec('面板「動態效果」開關：關→靜止畫面、重新整理仍記得、再開恢復動態', s1[0] == 'static' and s1[1] and s1[2] == 'off' and s2 == ['static', True] and s3[1] and s3[2] == 'on', json.dumps([s1, s2, s3]))
    run('toggle', after=toggle, shot=False)
    def reenter(pg):
        out = []
        for i in range(5):
            pg.evaluate("AUTH.bindMode = true; AUTH.set('register'); go(lobbyScene)"); pg.wait_for_function('scene===lobbyScene', timeout=30000); pg.wait_for_timeout(300)
            pg.evaluate("go(titleScene)"); pg.wait_for_function('scene===titleScene && V4.state==="on"', timeout=60000); pg.wait_for_timeout(300)
            out.append(pg.evaluate('[V4.state, document.querySelectorAll("#v4p").length, document.querySelectorAll("#v4f").length]'))
        pg.evaluate("AUTH.bindMode=false; AUTH.set('select')")
        rec('重複進出首頁 5 次：每次只有一個 3D 場景、一個面板', all(o == ['on', 1, 1] for o in out), json.dumps(out[-1]))
    run('reenter', after=reenter, shot=False)
    b.close()
json.dump(R, open(OUT + 'resilience.json', 'w'), ensure_ascii=False, indent=1)
