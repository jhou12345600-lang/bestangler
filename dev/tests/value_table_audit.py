"""數值表（數值1.xlsx）與遊戲數值逐格比對。先用 dump_game.py 匯出遊戲常數到 /tmp/game_data.json，再 python3 value_table_audit.py。"""
import json, re, openpyxl, warnings
warnings.filterwarnings('ignore')
import sys
G = json.load(open('/tmp/game_data.json')); wb = openpyxl.load_workbook(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/stamina/in/values.xlsx', data_only=False)
# 2027-01-01 版在五張裝備表的 B 欄加了「簡介」：比對數值前先拿掉（簡介另外比對商店用的 ITEM_INFO）
INFO = {}
for n in ('裝備-魚餌', '裝備-釣竿', '裝備-釣線', '裝備-浮標', '裝備-食物'):
    ws_ = wb[n]
    if str(ws_['B1'].value or '').strip() == '簡介':
        INFO[n] = [(r[0].value, r[1].value) for r in ws_.iter_rows(min_row=2) if r[1].value]; ws_.delete_cols(2)
OUT = []; bad = 0
def chk(sheet, item, want, got):
    global bad
    ok = want == got
    if not ok: bad += 1
    OUT.append((sheet, item, ok, want, got))
NAME2ID = {'吉利慈鯛': 'niloticus', '泰國鯽(紅鰭鯽)': 'tinfoil', '花羅漢': 'rainbow', '鯉魚': 'carp', '福壽魚': 'tilapia', '日鯽': 'crucian', '白石鱸': 'whitegrunt',
           '眼斑擬石首魚': 'corvina', '點帶石斑': 'grouper', '龍膽石斑': 'giantgrouper', '曲腰魚': 'culter', '大口黑鱸': 'bbass', '孔雀鱸': 'peacock',
           '史尼氏小䰾': 'snyderi', '眼帶石斑': 'grouper', '泰國鯽(紅鰭鯽)': 'tinfoil', '高體鰟鮍': 'rhodeus', '台灣石鮒': 'tanakia', '鯽魚': 'crucian', '泰國鯽': 'tinfoil'}
# 成就
ws = wb['成就']; want = [[r[1].value, r[0].value] for r in ws.iter_rows(min_row=2) if r[0].value]
chk('成就', '13 個稱號與等級', want, [[a, b] for a, b in G['TITLES']])
# 等級 (formula chain)
ws = wb['等級']; ep = {1: 0, 2: 100, 3: 200}; mult = {}
for r in ws.iter_rows(min_row=5):
    m = re.match(r'=B(\d+)\*([\d.]+)', str(r[1].value)); lv = r[0].row - 1
    if m: mult[lv] = float(m.group(2))
for lv in range(4, 100): ep[lv] = ep[lv - 1] * mult[lv]
LE = G['LEVEL_EP']; diffs = [lv for lv in range(1, 100) if abs(round(ep[lv]) - LE[lv]) > 1]
chk('等級', '1~99 級所需經驗值（公式逐級算）', [], diffs)
# 魚類尺寸和重量
ws = wb['魚類尺寸和重量對照表']; cms = [c.value for c in ws[1][2:23]]
chk('魚類尺寸和重量對照表', '公分欄位', cms, G['KG_CM'])
for r in ws.iter_rows(min_row=2, max_row=13):
    sp = NAME2ID[r[0].value]; want = [c.value for c in r[2:23]]
    while want and want[-1] is None: want.pop()
    got = list(G['KG'][sp]);
    while got and got[-1] is None: got.pop()
    chk('魚類尺寸和重量對照表', r[0].value + '（' + sp + '）', want, got)
# 魚種數值表
ws = wb['魚種數值表']; cur = None; rows = {}
for r in ws.iter_rows(min_row=2, max_row=68):
    if r[0].value: cur = r[0].value; rows[cur] = {'bands': [], 'silver': r[6].value, 'gold': r[7].value}
    if r[2].value is None: continue
    cm = str(r[2].value); a, b = (re.split(r'[~-]', cm) + [cm])[:2] if re.search(r'[~-]', cm) else (cm, cm)
    rows[cur]['bands'].append([int(a), int(b), r[3].value, r[4].value, r[5].value])
for n, v in rows.items():
    sp = NAME2ID[n]; f = G['fish'][sp]
    gb = [b[:] for b in f['bands']]
    # sheet single sizes (110, 120) vs game ranges (101-110, 111-120): compare the upper end and the values
    w2 = [[b[1], b[2], b[3], b[4]] for b in v['bands']]; g2 = [[b[1], b[2], b[3], b[4]] for b in gb]
    chk('魚種數值表', f'{n}：每段尺寸上限／魚力值／體力值／經驗值', w2, g2)
    lo = v['bands'][0][0]; chk('魚種數值表', f'{n}：最小尺寸', lo, gb[0][0])
    s = str(v['silver']); m = re.search(r'尺寸\s*([xX/])\s*([\d.]+)', s)
    want_s = (10 / float(m.group(2)) if m.group(1) == '/' else 10 * float(m.group(2))) if m else 10.0
    chk('魚種數值表', f'{n}：回魚費 {s}（10 公分）', round(want_s, 3), round(f['s10'], 3))
    gw = 0 if v['gold'] in (None, '無') else int(re.search(r'\d+', str(v['gold'])).group())
    chk('魚種數值表', f'{n}：彩金魚 {v["gold"]}', gw, f['gold'])
# 裝備-釣竿
ws = wb['裝備-釣竿']
for r in ws.iter_rows(min_row=2, max_row=9):
    code = r[1].value; k = next(k for k, v in G['RODS'].items() if v['code'] == code); rd = G['RODS'][k]
    a, b = map(int, str(r[5].value).split('~')); price = [r[6].value, 's'] if r[6].value else [r[7].value, 'g'] if r[7].value else [0, 's']
    chk('裝備-釣竿', f'{r[0].value} {code}：消耗體力／拋投距離／釣線長度／尺寸／售價', [-r[2].value, r[3].value, r[4].value, a, b, price],
        [rd['sta'], rd['cast'], rd['line'], rd['minCm'], rd['maxCm'], rd['price'] if rd['price'][0] else [0, 's']])
# 裝備-釣線
ws = wb['裝備-釣線']; cur = None
for r in ws.iter_rows(min_row=2, max_row=12):
    if r[0].value is not None:
        cur = str(r[0].value).rstrip('0').rstrip('.') if '.' in str(r[0].value) else str(r[0].value)
        ln = G['LINES'][cur]; life = 0 if r[3].value == '無限' else r[3].value
        price = [r[6].value, 'g'] if r[6].value else [0, 's']
        chk('裝備-釣線', f'{cur} 號線：承受力／生命值／售價', [r[2].value, life, price], [ln['S'], ln['life'], ln['price']])
    rods = [x.strip() for x in re.split('[、,]', str(r[1].value))]; fish = [NAME2ID.get(x.strip()) for x in re.split(r'[、\n]', str(r[4].value)) if x.strip()]
    ln = G['LINES'][cur]
    for rc in rods:
        key = 'H' if rc in ('H1', 'H2', 'H3') else rc
        got = ln['fits'].get(key); want = [f for f in fish if f]
        chk('裝備-釣線', f'{cur} 號線配 {rc}：會咬的魚', sorted(want), sorted(got or []) if got else None)
# 裝備-浮標
ws = wb['裝備-浮標']; FN = {'小物浮標': 'small', '小胖浮標': 'ball', '短浮標': 'short', '長浮標': 'long', '高感度浮標': 'feeling', '投竿專用球型浮標': 'big-ball', '投竿專用棒型浮標': 'big-long'}
for r in ws.iter_rows(min_row=2, max_row=8):
    k = FN[r[0].value]; fl = G['FLOATS'][k]; price = [int(r[3].value), 's'] if int(r[3].value) else [int(r[4].value), 'g'] if int(r[4].value) else [0, 's']
    rods = [x.strip() for x in str(r[1].value).split('、')]; rods = ['H'] if rods == ['H1', 'H2', 'H3'] else rods
    chk('裝備-浮標', f'{r[0].value}：適用釣竿／售價', [rods, price], [fl['rods'], fl['price']])
# 裝備-魚餌
ws = wb['裝備-魚餌']; hdr = [''.join(str(c.value).split('\n')[1:]) if c.value else '' for c in ws[1]]
for r in ws.iter_rows(min_row=2, max_row=22):
    n = r[0].value; k = {'蛆蟲': '蛆'}.get(n, n); bt = G['BAITS'].get(k)
    if not bt: chk('裝備-魚餌', n, 'in game', None); continue
    rates = {}
    for i in range(2, 20):
        v = r[i].value; h = hdr[i].strip(); sp = NAME2ID.get(h) or {'銀紋笛鯛': 'whitegrunt'}.get(h)
        if i < 7: continue                      # 前 5 欄是小物 5 種（遊戲放在 small）
        if v is not None and sp and v: rates[sp] = v
    small = [r[i].value or 0 for i in range(2, 7)]
    got = {s: v for s, v in bt['rates'].items() if v}
    chk('裝備-魚餌', f'{n}：各魚種釣獲率', rates, got)
    if bt.get('small'): chk('裝備-魚餌', f'{n}：小物 5 種釣獲率', small, bt['small'])
    pr = [r[20].value, 's'] if r[20].value else [r[21].value, 'g'] if r[21].value else None
    if pr: chk('裝備-魚餌', f'{n}：售價', pr, bt['price'])
    rods = [x.strip() for x in str(r[1].value).split('、')]; rods = ['H', 'SR'] if rods == ['H1', 'H2', 'H3', 'SR'] else ['H'] if rods == ['H1', 'H2', 'H3'] else rods
    chk('裝備-魚餌', f'{n}：適用釣竿', rods, bt['rods'])
# 裝備-食物
ws = wb['裝備-食物']
for r in ws.iter_rows(min_row=2, max_row=17):
    f = G['FOODS'][r[0].value]; price = [r[3].value, 's'] if r[3].value else [r[4].value, 'g']
    chk('裝備-食物', r[0].value, [r[1].value, r[2].value, price], [f.get('sta', 0), f.get('max', 0), f['price']])
# 魚池
ws = wb['魚池']; P = {p['name']: p for p in G['PONDS']}; P['小物池'] = G['POND5']
for r in ws.iter_rows(min_row=2, max_row=37):
    if r[0].value and r[0].value in P:
        p = P[r[0].value]; chk('魚池', f'{r[0].value}：解鎖等級', r[3].value, p['lv'])
        fee = str(r[5].value); amt = int(re.search(r'(\d+)元', fee.translate(str.maketrans('１０', '10'))).group(1)); cur = 's' if '銀' in fee else 'g'
        per = 'room' if '10分鐘' in fee else 'cast'
        chk('魚池', f'{r[0].value}：收費（{r[4].value}／{fee}）', [per, cur, amt], [p['fee']['per'], p['fee']['cur'], p['fee']['amt']])
# 角色
ws = wb['角色']; cur = None; ST = {'強森': 'johnson', '格羅麗亞': 'giloria', '安東尼': 'anthony', '張若蘭': 'ruolan', '藤原香織': 'kaori'}; SN = {'全能': 'all', '手竿釣': 'pole', '路亞釣': 'lure', '遠投釣': 'cast', '小物釣': 'small'}
want = {}
for r in ws.iter_rows(min_row=2, max_row=9):
    if r[0].value: cur = ST[r[0].value]; want[cur] = {'sta': r[2].value, 'bonus': {}}
    if r[3].value: st = SN[r[3].value]; want[cur]['bonus'].update({'pole': r[4].value, 'lure': r[4].value, 'cast': r[4].value, 'small': r[4].value} if st == 'all' else {st: r[4].value})
for k, v in want.items(): chk('角色', f'{k}：體力上限／加權', v, {'sta': G['CHAR_STATS'][k]['sta'], 'bonus': G['CHAR_STATS'][k]['bonus']})
print('total', len(OUT), 'mismatch', bad)
for s, i, ok, w, g in OUT:
    if not ok: print('MISMATCH', s, '|', i, '| 表:', w, '| 遊戲:', g)
json.dump(OUT, open('/home/claude/work/stamina/audit.json', 'w'), ensure_ascii=False)
from collections import Counter; c = Counter(s for s, *_ in OUT); print(dict(c))
# 簡介（商店彈窗的說明）
if INFO and 'ITEM_INFO' in G:
    allinfo = [t for v in G['ITEM_INFO'].values() for t in v.values()]
    for n, rows in INFO.items():
        miss = [str(k) for k, t in rows if t not in allinfo]
        print(('OK  ' if not miss else 'DIFF'), n, '簡介', len(rows), '則', ('缺：' + '、'.join(miss)) if miss else '')
