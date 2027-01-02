"""我的裝備（官方 2027-01-01 版面）實機點擊：分頁、格子、食物側欄、翻頁、關閉。python3 tackle_click.py [URL]"""
from playwright.sync_api import sync_playwright
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
R = []
def rec(n, ok, d=''): R.append(ok); print('PASS' if ok else 'FAIL', n, d)
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 430, 'height': 798}); ev = pg.evaluate; errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")
    pg.goto('http://localhost:8778/'); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    ev("S.charPicked = true; S.owned.rod.push('15feet'); S.food = {'雞排': 2}; S.sta = 100; go(lobbyScene)"); pg.wait_for_function('scene === lobbyScene && fade === 0'); pg.wait_for_timeout(1500); ev('modals.length = 0')   # the lobby may pop its own window a moment after entering
    box = ev("(()=>{const r=stage.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    def tap(x, y): lw, lh = ev('[LW,LH]'); px = ev('PX'); pg.mouse.click(box[0] + (px + x) * box[2] / lw, box[1] + y * box[3] / lh); pg.wait_for_timeout(350)
    ev('openModal(tackleModal())'); pg.wait_for_timeout(900)
    rec('預設打開是魚餌分頁', ev('modals[modals.length-1].cat') == 'bait')
    tap(449 + 58, 470 + 32); rec('點「釣竿」分頁', ev('modals[modals.length-1].cat') == 'rod')
    tap(221 + 49, 562 + 53); rec('點第 2 格 → 換成 15 尺手竿', ev('S.equip.rod') == '15feet', ev('S.equip.rod'))
    tap(582 + 34, 569 + 60); rec('點右側「食物」側欄', ev('modals[modals.length-1].cat') == 'food')
    tap(101 + 49, 562 + 53); rec('點雞排 → 吃一個（體力 100 → 140、剩 1 個）', ev('[S.sta, S.food["雞排"]]') == [140, 1], ev('[S.sta, S.food["雞排"]]'))
    tap(94 + 58, 470 + 32); rec('從食物切回「魚餌」分頁', ev('modals[modals.length-1].cat') == 'bait')
    ev("for (const k of Object.keys(BAITS).slice(0, 16)) S.bait[k] = 10"); pg.wait_for_timeout(300)
    tap(330 + 110, 1090); rec('魚餌超過 12 個：按 ▶ 翻到第 2 頁', ev('modals[modals.length-1].off') == 12, ev('modals[modals.length-1].off'))
    tap(330 - 110, 1090); rec('按 ◀ 回第 1 頁', ev('modals[modals.length-1].off') == 0, ev('modals[modals.length-1].off'))
    tap(608 + 55, 329 + 60); pg.wait_for_timeout(500); rec('點右上角關閉', ev('modals.length') == 0)
    ev('openModal(foodModal())'); pg.wait_for_timeout(700); rec('點體力條／雞排鍵打開的是「我的裝備」食物頁', ev('modals[modals.length-1].cat') == 'food')
    rec('沒有 JS 錯誤', not errs, errs[:2]); b.close()
print(sum(R), '/', len(R))
