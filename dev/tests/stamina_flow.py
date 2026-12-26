"""體力／食物／角色簡介 驗收（本機 Firebase 模擬器的測試站）。python3 stamina_flow.py URL OUT_DIR [W H]
新手：選角 → 角色簡介（返回保留選擇、確認進大廳）→ 體力滿；商店食物分頁、買食物、吃食物、膠囊加上限、自然恢復；
釣場：拋竿扣體力、中鉤率加權、體力不足擋拋竿、體力 0 強制回大廳、體力 0 不能進釣場。"""
import sys, json
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'; W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (390, 844)
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
R = []; tag = f'{W}x{H}'
def rec(name, ok, data=''): R.append({'name': name, 'ok': bool(ok), 'data': data}); print('PASS' if ok else 'FAIL', name, str(data)[:200])
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': W, 'height': H}); ev = pg.evaluate; errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")   # test-only emulator banner
    pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    box = ev("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    def tap(x, y): lw, lh = ev('[LW,LH]'); pg.mouse.click(box[0] + x * box[2] / lw, box[1] + y * box[3] / lh)
    def shot(n): pg.screenshot(path=f'{OUT}{tag}_{n}.png')
    def settle(cond, t=60000): pg.wait_for_function(cond, timeout=t); pg.wait_for_timeout(900)
    tap(ev('PX') + 233, 1000); settle('scene === charSelectScene && fade === 0')
    px = ev('PX'); c = ev("SEL_CARDS.find(c=>c.id==='giloria')"); sz = ev(f"uiSize('select/character-{c['n']}')")
    tap(px + c['x'] + sz['w'] / 2, c['y'] + sz['h'] / 2); pg.wait_for_timeout(600)
    tap(px + 360, 1176); settle('scene === charIntroScene && fade === 0'); pg.wait_for_timeout(600); shot('1_intro')
    rec('選角按確認 → 角色簡介卡', ev('charIntroScene.id') == 'giloria' and ev('!!A.tex["img:card-giloria"] && !!A.tex["img:card-frame"]'))
    tap(px + 482, 1186); settle('scene === charSelectScene && fade === 0')
    rec('角色簡介按返回 → 回選角、保留剛才的選擇、還沒定案', ev('[charSelectScene.sel, S.charPicked]') == ['giloria', False], ev('[charSelectScene.sel, S.charPicked]'))
    tap(px + 360, 1176); settle('scene === charIntroScene && fade === 0'); tap(px + 238, 1186); settle('scene === lobbyScene && fade === 0')
    st = ev('[S.char, S.charPicked, S.sta, staMax()]'); rec('角色簡介按確認 → 大廳，體力從滿的開始（格羅麗亞 170）', st == ['giloria', True, 170, 170], st)
    ev('modals.length = 0'); pg.wait_for_timeout(500); shot('2_lobby')
    # every character's card renders (intro scene for each)
    cards = {}
    for cid in ['johnson', 'giloria', 'anthony', 'ruolan', 'kaori']:
        ev(f"go(charIntroScene, '{cid}')"); settle(f'scene === charIntroScene && fade === 0 && charIntroScene.id === "{cid}"'); pg.wait_for_function(f'!!A.tex["img:card-{cid}"] && !!A.tex["img:card-name-{cid}"]'); pg.wait_for_timeout(700)
        shot(f'card_{cid}'); cards[cid] = ev(f'CHAR_STATS["{cid}"].sta')
    rec('五張角色卡都畫得出來（體力 250/170/200/150/120）', cards == {'johnson': 250, 'giloria': 170, 'anthony': 200, 'ruolan': 150, 'kaori': 120}, cards)
    ev('go(lobbyScene)'); settle('scene === lobbyScene && fade === 0'); ev('modals.length = 0')
    # shop: food tab, buy
    ev("S.silver = 2000; S.gold = 50; save(); openModal(shopModal('food'))"); pg.wait_for_timeout(1200); shot('3_shop_food')
    n = ev("(()=>{ const m = modals[modals.length-1]; const l = m.list(); m.sel = l.find(i=>i.k==='雞排'); m.qty = 3; const s0 = S.silver; m.buy(m.sel); return [S.food['雞排'], s0 - S.silver, l.length]; })()")
    rec('商店食物分頁 16 項，買 3 個雞排扣 240 銀幣', n == [3, 240, 16], n)
    ev("(()=>{ const m = modals.find(x => x.list); const l = m.list(); m.qty = 1; m.buy(l.find(i=>i.k==='健體膠囊')); })()")
    rec('健體膠囊用金幣買（5 金幣）', ev('[S.food["健體膠囊"], S.gold]') == [1, 45], ev('[S.food["健體膠囊"], S.gold]'))
    ev('modals.length = 0; openModal(foodModal())'); pg.wait_for_timeout(1200); shot('4_food_bag')
    # eat
    ev('S.sta = 100'); r1 = ev("useFood('雞排'), [S.sta, S.food['雞排']]"); rec('吃雞排：體力 +40', r1 == [140, 2], r1)
    ev('S.sta = 160'); r2 = ev("useFood('雞排'), [S.sta, S.food['雞排']]"); rec('體力加到上限為止（160 → 170）', r2 == [170, 1], r2)
    r3 = ev("useFood('雞排'), [S.sta, S.food['雞排']]"); rec('體力滿了不讓吃（不浪費）', r3 == [170, 1], r3)
    r4 = ev("useFood('健體膠囊'), [staMax(), S.sta, S.staBonus, S.food['健體膠囊'] || 0]"); rec('健體膠囊：體力上限 +10', r4 == [180, 180, 10, 0], r4)
    ev('S.sta = 100; S.staT = Date.now() - 10 * STA_REGEN_MS - 1000'); r5 = ev('staTick()'); rec('自然恢復：每 3 分鐘 1 點（離線 30 分鐘 → +10）', r5 == 110, r5)
    # hook bonus by rod
    hb = ev("(()=>{ const o = S.equip.rod, r = {}; for (const k of ['12feet','5feet','C300','UL']) { S.equip.rod = k; r[k] = Math.round(hookRate()*100)/100; } S.equip.rod = o; return r; })()")
    rec('中鉤率加權（格羅麗亞：手竿 +10%、路亞 +8%、遠投／小物 0）', hb == {'12feet': .6, '5feet': .5, 'C300': .5, 'UL': .58}, hb)
    # pond
    ev('modals.length = 0; S.sta = 50; save(); enterPond(PONDS[0])'); settle('scene === pond && fade === 0', 120000); ev('modals.length = 0'); pg.wait_for_timeout(1200); shot('5_pond')
    ev("pond.tackleOk = () => null"); s0 = ev('S.sta'); ev('pond.startCast(.6)'); pg.wait_for_timeout(500); s1 = ev('S.sta')
    rec('拋一次竿扣 12 尺手竿的 2 點體力', s0 - s1 == 2, [s0, s1])
    ev('pond.setState("idle"); pond.cast = null; modals.length = 0; S.sta = 1'); ev('pond.startCast(.6)'); pg.wait_for_timeout(700)
    low = ev('[modals.length, S.sta, pond.st]'); shot('6_low'); rec('體力不夠（剩 1、要 2）→ 不能拋、跳出體力不足', low == [1, 1, 'idle'], low)
    ev('modals.length = 0; S.sta = 0; pond.setState("idle")'); pg.wait_for_timeout(900); shot('7_out')
    rec('體力 0 → 強制離開釣場的視窗（只有「回大廳」）', ev('modals.length') == 1)
    tap(ev('PX') + 360, 800); settle('scene === lobbyScene && fade === 0'); rec('按「回大廳」→ 回到大廳', ev('scene === lobbyScene'))
    ev('modals.length = 0; S.sta = 0; S.staT = Date.now(); enterPond(PONDS[0])'); pg.wait_for_timeout(800)
    rec('體力 0 不能進釣場', ev('scene === lobbyScene && modals.length === 1'), ev('[scene === lobbyScene, modals.length]'))
    ev('modals.length = 0; S.sta = 60'); pg.wait_for_timeout(600); shot('8_lobby_bar')
    rec('沒有 JS 錯誤', not errs, errs[:3])
    b.close()
json.dump(R, open(f'{OUT}stamina_{tag}.json', 'w'), ensure_ascii=False, indent=1)
print(sum(r['ok'] for r in R), '/', len(R))
