"""商店彈窗（官方稿 2027-01-01）實機點擊測試：用滑鼠真的點畫面上的位置（不是直接呼叫函式）。
python3 shop_popup.py URL OUT_DIR [W H]"""
import sys
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'; W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (390, 844)
res = []
def check(name, ok, info=''): res.append(ok); print('PASS' if ok else 'FAIL', name, info)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader']); pg = b.new_page(viewport={'width': W, 'height': H}); ev = pg.evaluate; errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")
    pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    ev("S.charPicked = true; go(lobbyScene)"); pg.wait_for_function('scene === lobbyScene && fade === 0'); pg.wait_for_timeout(1500)
    ev("modals.length = 0; S.silver = 500; S.gold = 20; S.bait['萬能餌'] = 40; openModal(shopModal())")
    pg.wait_for_function('["img:shop-pop","img:tab-bait"].every(k => A.tex[k])', timeout=30000); pg.wait_for_timeout(600)
    shop = "modals.find(x => x.drawPop)"
    def xy(x, y):   # panel logical coords -> page pixels
        return ev(f"(() => {{ const r = cv.getBoundingClientRect(); return [r.left + (PX + {x}) / LW * r.width, r.top + {y} / LH * r.height]; }})()")
    def tap(x, y, hold=0):
        px, py = xy(x, y); pg.mouse.move(px, py); pg.mouse.down(); pg.wait_for_timeout(60 + hold); pg.mouse.up(); pg.wait_for_timeout(260)
    def top_is_shop(): return ev(f"modals[modals.length - 1] === {shop}")
    def dismiss():   # close the message box the purchase opens
        ev("(() => { const m = modals[modals.length - 1]; if (!m.drawPop) closeModal(m); })()"); pg.wait_for_timeout(200)
    tap(159, 275)
    check('點貨架上的商品打開彈窗', ev(f"{shop}.sel") == '萬能餌', ev(f"{shop}.sel"))
    check('魚餌預設 100 份（像稿子）', ev(f"{shop}.qty") == 100, ev(f"{shop}.qty"))
    tap(200, 890); check('＋ 一次加一包（10 份）', ev(f"{shop}.qty") == 110, ev(f"{shop}.qty"))
    tap(355, 890); tap(355, 890); check('－ 兩次', ev(f"{shop}.qty") == 90, ev(f"{shop}.qty"))
    tap(200, 890, hold=1300); q = ev(f"{shop}.qty"); check('按住 ＋ 會連續加', q >= 150, q)
    for _ in range(60): tap(355, 890) if ev(f"{shop}.qty") > 10 else None
    check('最少 10 份，不會到 0', ev(f"{shop}.qty") == 10, ev(f"{shop}.qty"))
    tap(200, 890); tap(200, 890)   # 30 份 = 3 包 x 2 銀幣
    s0, b0 = ev("S.silver"), ev("S.bait['萬能餌']")
    tap(493, 890); pg.wait_for_timeout(300)
    check('購買：扣 6 銀幣、加 30 份', ev("S.silver") == s0 - 6 and ev("S.bait['萬能餌']") == b0 + 30, (s0, ev("S.silver"), b0, ev("S.bait['萬能餌']")))
    check('買完跳出購買成功', not top_is_shop()); dismiss()
    check('回到商店時彈窗還開著', top_is_shop() and ev(f"{shop}.sel") == '萬能餌')
    tap(360, 660); check('點彈窗裡面不會收起', ev(f"{shop}.sel") == '萬能餌')
    tap(660, 900); check('點彈窗外面收起', ev(f"{shop}.sel") is None, ev(f"{shop}.sel"))
    tap(672, 497); check('右箭頭翻到第 2 頁', ev(f"{shop}.off") == 16, ev(f"{shop}.off"))
    tap(48, 497); check('左箭頭翻回第 1 頁', ev(f"{shop}.off") == 0, ev(f"{shop}.off"))
    tap(48, 497); check('第 1 頁按左箭頭繞到最後一頁', ev(f"{shop}.off") == 16, ev(f"{shop}.off"))
    tap(368, 1040); check('釣竿分頁', ev(f"{shop}.tab") == 'rod' and ev(f"{shop}.off") == 0)
    tap(294, 275)   # 12 尺手竿：新手就有
    check('已擁有的釣竿：彈窗開著、按購買不扣錢', ev(f"{shop}.sel") == '12feet')
    g0, s1 = ev("S.gold"), ev("S.silver"); tap(493, 890); check('已擁有不能重買', ev("S.silver") == s1 and ev("S.gold") == g0 and top_is_shop())
    tap(564, 275)   # 18 尺手竿 3000 銀幣 > 錢包
    s2 = ev("S.silver"); tap(493, 890)
    msg = ev("(modals[modals.length - 1].msg || modals[modals.length - 1].text || '') + ''")
    check('錢不夠：跳出提示、不扣錢', not top_is_shop() and ev("S.silver") == s2, msg); dismiss()
    tap(584, 1040); check('食物分頁', ev(f"{shop}.tab") == 'food')
    tap(159, 275); check('食物預設 1 個', ev(f"{shop}.qty") == 1 and ev(f"{shop}.sel") == '糖果')
    tap(200, 890); f0, s3 = ev("S.food['糖果'] || 0"), ev("S.silver"); tap(493, 890)
    check('買 2 個糖果：扣 20 銀幣', ev("S.food['糖果']") == f0 + 2 and ev("S.silver") == s3 - 20, (f0, ev("S.food['糖果']"), s3, ev("S.silver"))); dismiss()
    tap(268, 1142); check('釣線分頁', ev(f"{shop}.tab") == 'line' and ev(f"{shop}.sel") is None)
    tap(488, 1142); check('浮標分頁', ev(f"{shop}.tab") == 'float')
    tap(159, 275); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    check('ESC 先收起彈窗', top_is_shop() and ev(f"{shop}.sel") is None)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200); check('再按 ESC 關商店', not ev(f"!!{shop}"))
    ev("openModal(shopModal())"); pg.wait_for_timeout(500); tap(664, 96); check('右上角 X 關商店', not ev(f"!!{shop}"))
    ev("openModal(shopModal()); " + shop + ".tab = 'bait'"); pg.wait_for_timeout(400); tap(159, 275); pg.wait_for_timeout(500)
    pg.screenshot(path=OUT + f'shop_popup_{W}x{H}.png')
    check('沒有 JS 錯誤', not errs, errs)
    b.close()
print(sum(res), '/', len(res))
