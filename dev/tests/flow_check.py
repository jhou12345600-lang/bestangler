"""遊戲系統流程檢查（本機 Firebase 模擬器）：照流程圖「登入 → 大廳；註冊 → 角色選擇 → 角色資料 → 大廳」逐條走，
再檢查：新手馬上玩、註冊但還沒選角的帳號再登入、歡迎回來 → 切換帳號 → 註冊新帳號（不能帶走前一個帳號的進度）、
斷線時浮標損失（小胖浮標保留）、7 秒沒收線魚跑掉不算斷線。python3 flow_check.py URL OUT_DIR"""
import sys, json, time
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
R = []; T = str(int(time.time()))[-6:]
def rec(name, ok, data=''): R.append({'name': name, 'ok': bool(ok), 'data': data}); print('PASS' if ok else 'FAIL', name, str(data)[:220])
HIDE = "addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})"
REC = "window.__b = {}; const __tb = textBtn; textBtn = function (id, l, x, y, w, h) { __b[id] = [VT.x + x * VT.s, VT.y + y * VT.s]; return __tb.apply(this, arguments); }; const __bt = btn; btn = function (id, k, x, y, o = {}) { const r = __bt.apply(this, arguments); __b[id] = [VT.x + (r.r.x + r.r.w / 2) * VT.s, VT.y + (r.r.y + r.r.h / 2) * VT.s]; return r; };"
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    def page(ctx):
        pg = ctx.new_page(); pg.set_viewport_size({'width': 390, 'height': 844}); pg.add_init_script(HIDE); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.errs = errs; return pg
    def boot(pg):
        pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000); pg.evaluate(REC); pg.wait_for_timeout(800)
    def tap(pg, key):
        pg.wait_for_function(f'!!(window.__b && __b["{key}"])', timeout=30000)
        x, y = pg.evaluate(f'__b["{key}"]'); box = pg.evaluate("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()"); lw, lh = pg.evaluate('[LW,LH]')
        pg.mouse.click(box[0] + x * box[2] / lw, box[1] + y * box[3] / lh)
    def settle(pg, cond, t=90000): pg.wait_for_function(cond, timeout=t); pg.wait_for_timeout(700)
    def auth(pg, mode, uid, pw='secret123'):
        pg.evaluate(f"AUTH.set('{mode}'); F.id.value = '{uid}'; F.pw.value = '{pw}'; F.pw2.value = '{pw}'; F.mail.value = ''; AUTH.submit()")
    def pick(pg, cid):
        settle(pg, 'scene === charSelectScene && fade === 0'); px = pg.evaluate('PX'); c = pg.evaluate(f"SEL_CARDS.find(c=>c.id==='{cid}')"); sz = pg.evaluate(f"uiSize('select/character-{c['n']}')")
        box = pg.evaluate("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()"); lw, lh = pg.evaluate('[LW,LH]')
        cl = lambda x, y: pg.mouse.click(box[0] + x * box[2] / lw, box[1] + y * box[3] / lh)
        cl(px + c['x'] + sz['w'] / 2, c['y'] + sz['h'] / 2); pg.wait_for_timeout(500); cl(px + 360, 1176)
        settle(pg, 'scene === charIntroScene && fade === 0'); pg.wait_for_timeout(500); tap(pg, 'ciOk'); settle(pg, 'scene === lobbyScene && fade === 0')
    # 1. 註冊 → 角色選擇 → 角色資料 → 大廳
    c1 = b.new_context(); pg = page(c1); boot(pg)
    A = 'flowa' + T; auth(pg, 'register', A); settle(pg, 'scene === charSelectScene && fade === 0')
    rec('註冊新帳號 → 角色選擇', pg.evaluate('[!!FB.user && !FB.user.isAnonymous, S.charPicked]') == [True, False])
    pick(pg, 'anthony'); st = pg.evaluate('[S.char, S.charPicked, S.sta, staMax()]')
    rec('角色選擇 → 角色資料（角色簡介）→ 確認 → 大廳／大廳地圖', st == ['anthony', True, 200, 200], st)
    pg.evaluate("S.ep = 1234; S.gold = 777; S.silver = 4321; save(); FB.flushSave && FB.flushSave()"); pg.wait_for_timeout(2500)
    # 2. 登入（已選過角色的帳號）→ 直接進大廳
    pg.evaluate('FB.signOut()'); pg.wait_for_load_state(); pg.wait_for_timeout(1500); boot(pg)
    auth(pg, 'login', A); settle(pg, 'scene === lobbyScene && fade === 0')
    st = pg.evaluate('[S.char, S.ep, S.gold]'); rec('登入 → 直接進大廳（不再選角），雲端進度讀回', st == ['anthony', 1234, 777], st)
    # 3. 歡迎回來 → 切換帳號 → 註冊新帳號：新帳號不能帶走前一個帳號的進度
    pg.reload(); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000); pg.evaluate(REC)
    pg.wait_for_function('!!FB.restored', timeout=60000); pg.wait_for_timeout(800)
    rec('重新整理 → 歡迎回來（記得登入）', pg.evaluate('!!FB.restored && FB.restored.email.startsWith("' + A + '")'))
    tap(pg, 'aSwitch'); pg.wait_for_load_state(); pg.wait_for_timeout(2000); boot(pg)
    B = 'flowb' + T; auth(pg, 'register', B); settle(pg, 'scene === charSelectScene && fade === 0')
    st = pg.evaluate('[S.ep, S.gold, S.silver, S.charPicked]'); rec('切換帳號 → 註冊新帳號：是全新的進度（沒有帶走前一個帳號的金幣、經驗）', st == [0, 20, 500, False], st)
    pick(pg, 'kaori'); rec('新帳號選角完成 → 大廳', pg.evaluate('[S.char, S.charPicked]') == ['kaori', True])
    # the old account still has its own progress
    pg.evaluate('FB.signOut()'); pg.wait_for_load_state(); pg.wait_for_timeout(1500); boot(pg); auth(pg, 'login', A); settle(pg, 'scene === lobbyScene && fade === 0')
    st = pg.evaluate('[S.char, S.ep, S.gold]'); rec('前一個帳號的進度沒變', st == ['anthony', 1234, 777], st)
    # 4. 註冊了但沒選角就離開的帳號 → 再登入要先選角
    pg.evaluate('FB.signOut()'); pg.wait_for_load_state(); pg.wait_for_timeout(1500); boot(pg)
    C = 'flowc' + T; auth(pg, 'register', C); settle(pg, 'scene === charSelectScene && fade === 0'); pg.wait_for_timeout(1500)
    pg.evaluate('FB.signOut()'); pg.wait_for_load_state(); pg.wait_for_timeout(1500); boot(pg); auth(pg, 'login', C)
    settle(pg, 'scene === charSelectScene && fade === 0'); rec('註冊後沒選角就離開 → 再登入會先到角色選擇', pg.evaluate('scene === charSelectScene'))
    rec('流程中沒有 JS 錯誤（註冊／登入）', not pg.errs, pg.errs[:3]); c1.close()
    # 5. 新手馬上玩（訪客）→ 角色選擇 → 角色資料 → 大廳
    c2 = b.new_context(); pg = page(c2); boot(pg)
    pg.evaluate("AUTH.enterWith(() => FB.guest(), true)"); settle(pg, 'scene === charSelectScene && fade === 0')
    pick(pg, 'johnson'); rec('新手馬上玩 → 角色選擇 → 角色資料 → 大廳', pg.evaluate('[S.char, S.charPicked, !!FB.user && FB.user.isAnonymous]') == ['johnson', True, True])
    # 6. 斷線時浮標損失
    pg.evaluate("S.owned.float.push('long'); S.equip.float = 'long'; S.equip.rod = '12feet'; save(); enterPond(PONDS[0])"); settle(pg, 'scene === pond && fade === 0', 120000); pg.evaluate('modals.length = 0')
    pg.evaluate("pond.line.L = 1; pond.lose('broken')"); st = pg.evaluate("[S.owned.float.includes('long'), S.equip.float]")
    rec('斷線 → 長浮標損失、換回小胖浮標', st == [False, 'ball'], st)
    pg.evaluate("pond.setState('idle'); S.owned.float.push('long'); S.equip.float = 'long'; pond.line.L = 3; pond.lose('runaway')"); st = pg.evaluate("[S.owned.float.includes('long'), S.equip.float]")
    rec('7 秒沒收線魚跑掉（不是斷線）→ 浮標還在', st == [True, 'long'], st)
    pg.evaluate("pond.setState('idle'); pond.line.L = RODS[S.equip.rod].line + 1; pond.lose('runaway')"); st = pg.evaluate("[S.owned.float.includes('long'), S.equip.float]")
    rec('線被拉完（超過釣線長度＝斷線）→ 浮標損失', st == [False, 'ball'], st)
    pg.evaluate("pond.setState('idle'); S.equip.float = 'ball'; pond.lose('broken')"); rec('小胖浮標斷線也不會掉（入門預設，人人都有）', pg.evaluate("[S.owned.float.includes('ball'), S.equip.float]") == [True, 'ball'])
    rec('流程中沒有 JS 錯誤（訪客／釣場）', not pg.errs, pg.errs[:3]); c2.close()
    b.close()
json.dump(R, open(OUT + 'flow_check.json', 'w'), ensure_ascii=False, indent=1)
print(sum(r['ok'] for r in R), '/', len(R))
