"""V4 登入流程測試（本機 Firebase 模擬器 demo 專案，不碰正式資料）。python3 title4_flows.py URL OUT_DIR
每一項印 PASS/FAIL 與證據；截圖存在 OUT_DIR。"""
import sys, json, time, random, string
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
R = []
def rec(name, ok, ev=''): R.append((name, 'PASS' if ok else 'FAIL', ev)); print(('PASS' if ok else 'FAIL'), name, ev, flush=True)
uid = 'qa' + ''.join(random.choice(string.ascii_lowercase) for _ in range(6)); pw = 'test-pass-123'
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    def page(w=390, h=844):
        ctx = b.new_context(viewport={'width': w, 'height': h}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(URL); pg.wait_for_function('typeof V4!=="undefined" && scene===titleScene && V4.panel && FB.restored!==undefined', timeout=180000)
        pg.wait_for_function('V4.essReady', timeout=180000); pg.wait_for_timeout(500)
        return ctx, pg, errs
    btn = lambda pg, a: pg.locator(f'#v4p [data-a="{a}"]:visible')
    # 1. new player: 新手馬上玩 → character select (double click must enter once)
    ctx, pg, errs = page()
    t0 = time.time(); btn(pg, 'new').dblclick()
    pg.wait_for_function('scene===charSelectScene', timeout=60000)
    rec('新手馬上玩 → 選角畫面（連點兩下只進一次）', pg.evaluate('scene===charSelectScene && !!FB.user && FB.user.isAnonymous'), f'{time.time()-t0:.1f}s, 匿名帳號 {pg.evaluate("FB.user.uid")[:6]}…')
    pg.screenshot(path=OUT + 'flow_new_select.png')
    rec('離開首頁後 3D 已釋放', pg.evaluate('!V4.g3 && V4.panel.hidden'), pg.evaluate('JSON.stringify([V4.state, !!V4.g3])'))
    c = pg.evaluate("SEL_CARDS.find(c=>c.id==='kaori')"); sz = pg.evaluate(f"uiSize('select/character-{c['n']}')")
    box = pg.evaluate("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()"); lw, lh = pg.evaluate('[LW,LH]'); px = pg.evaluate('PX')
    tap = lambda x, y: pg.mouse.click(box[0] + x * box[2] / lw, box[1] + y * box[3] / lh)
    tap(px + c['x'] + sz['w'] / 2, c['y'] + sz['h'] / 2); pg.wait_for_timeout(800); tap(px + 360, 1176); pg.wait_for_timeout(700); tap(px + 270, 800)
    pg.wait_for_function('scene===lobbyScene', timeout=60000); pg.wait_for_timeout(1200)
    rec('選角後進入大廳（新手第一個遊戲畫面）', pg.evaluate('scene===lobbyScene && S.char==="kaori" && S.charPicked'), pg.evaluate('JSON.stringify([S.char,S.charPicked])'))
    pg.screenshot(path=OUT + 'flow_new_lobby.png')
    rec('新手流程沒有頁面錯誤', not errs, '; '.join(errs[:3])); ctx.close()
    # 2. register (emulator) → enters; registering the same id again fails with a message
    ctx, pg, errs = page()
    btn(pg, 'reg').click(); pg.fill('#fId', uid); pg.fill('#fPw', pw); pg.fill('#fPw2', pw); btn(pg, 'doReg').click()
    pg.wait_for_function('scene!==titleScene', timeout=60000); pg.wait_for_timeout(1500)
    rec('註冊新帳號成功並進入遊戲', pg.evaluate('!!FB.user && !FB.user.isAnonymous'), uid)
    pg.evaluate("S.charPicked = true; S.char = S.char || 'kaori'; S.gold = (S.gold||0) + 0; S.qaMark = 'v4-' + Date.now(); save(); FB.flushSave && FB.flushSave()"); pg.wait_for_timeout(2500)
    mark = pg.evaluate('S.qaMark'); ctx.close()
    # 3. returning player on the same device (a new context has no session) → login with id/password, progress kept
    ctx, pg, errs = page()
    btn(pg, 'login').click(); pg.fill('#fId', uid); pg.fill('#fPw', 'wrong-pass'); pg.keyboard.press('Enter'); pg.wait_for_timeout(2500)
    err = pg.locator('#v4p .err').inner_text()
    rec('一般登入：密碼錯誤顯示錯誤訊息、留在登入畫面', bool(err) and pg.evaluate('scene===titleScene && AUTH.mode==="login"'), err)
    pg.fill('#fPw', pw); pg.keyboard.press('Enter'); pg.wait_for_function('scene!==titleScene', timeout=60000); pg.wait_for_timeout(2500)
    rec('一般登入成功（Enter 送出）', pg.evaluate('!!FB.user && !FB.user.isAnonymous'), '')
    rec('老玩家進度保留（雲端存檔讀回）', pg.evaluate(f'S.qaMark === "{mark}"'), pg.evaluate('S.qaMark'))
    pg.reload(); pg.wait_for_function('scene===titleScene && V4.panel && FB.restored!==undefined', timeout=180000); pg.wait_for_function('V4.essReady', timeout=180000); pg.wait_for_timeout(600)
    who = pg.locator('#v4p [data-t="who"]').inner_text()
    rec('重新整理後顯示「歡迎回來」', pg.locator('#v4p [data-s="back"]').is_visible() and uid in who, who)
    pg.screenshot(path=OUT + 'flow_welcome.png')
    btn(pg, 'enter').click(); pg.wait_for_function('scene!==titleScene', timeout=60000); pg.wait_for_timeout(1500)
    rec('歡迎回來 → 進入遊戲', pg.evaluate(f'!!FB.user && S.qaMark === "{mark}"'), '')
    pg.reload(); pg.wait_for_function('scene===titleScene && V4.panel && FB.restored!==undefined', timeout=180000); pg.wait_for_timeout(600)
    btn(pg, 'switch').click(); pg.wait_for_timeout(1500)
    rec('切換帳號 → 回到登入選擇（可用新手或其他帳號）', pg.locator('#v4p [data-s="select"]').is_visible(), '')
    ctx.close()
    # 4. register an id that exists
    ctx, pg, errs = page()
    btn(pg, 'reg').click(); pg.fill('#fId', uid); pg.fill('#fPw', pw); pg.fill('#fPw2', pw); btn(pg, 'doReg').click(); pg.wait_for_timeout(3000)
    err = pg.locator('#v4p .err').inner_text()
    rec('註冊已存在的帳號：顯示錯誤、不進入', bool(err) and pg.evaluate('scene===titleScene'), err)
    # 5. keyboard: Tab order, focus visible, Esc returns
    pg.locator('#v4p [data-a="regBack"]:visible').click(); pg.wait_for_timeout(300)
    pg.focus('#v4p [data-a="new"]'); pg.keyboard.press('Tab'); f1 = pg.evaluate('document.activeElement.dataset.a'); pg.keyboard.press('Tab'); f2 = pg.evaluate('document.activeElement.dataset.a')
    outline = pg.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    rec('鍵盤 Tab 順序與焦點框', f1 == 'login' and f2 == 'reg' and outline != 'none', f'{f1} → {f2}, outline {outline}')
    pg.keyboard.press('Shift+Tab'); pg.keyboard.press('Enter'); pg.wait_for_timeout(400)
    m1 = pg.evaluate('AUTH.mode'); pg.focus('#fId'); pg.keyboard.press('Escape'); pg.wait_for_timeout(300); m2 = pg.evaluate('AUTH.mode')
    rec('Enter 開啟一般登入、Esc 返回', m1 == 'login' and m2 == 'select', f'{m1} → {m2}')
    pg.focus('#v4p [data-a="login"]'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300); btn(pg, 'forgot').click(); pg.wait_for_timeout(300)
    rec('忘記密碼說明與返回', pg.locator('#v4p [data-s="forgot"]').is_visible(), '')
    rec('登入/註冊流程沒有頁面錯誤', not [e for e in errs if 'auth/' not in e and 'Failed to load resource' not in e], '; '.join(errs[:3]))
    ctx.close(); b.close()
json.dump(R, open(OUT + 'flows.json', 'w'), ensure_ascii=False, indent=1)
