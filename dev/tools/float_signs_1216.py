"""官方數值表 2026-12-16「裝備-浮標」右側的魚訊表 → 遊戲裡的 FLOAT_SIGNS（每種魚、每個尺寸區間、每種浮標的浮標動作文字）。
python3 -I float_signs_1216.py SPEC.xlsx GAME_INDEX_HTML   (rewrites the block between the FLOAT_SIGNS markers)"""
import sys, re, json, openpyxl
XL, HTML = sys.argv[1], sys.argv[2]
ws = openpyxl.load_workbook(XL, data_only=True)['裝備-浮標']
NAME = {'史尼氏小䰾': 'snyderi', '高體鰟鮍': 'rhodeus', '台灣石鮒': 'tanakia', '吉利慈鯛': 'niloticus', '泰國鯽(紅鰭鯽)': 'tinfoil', '花羅漢': 'rainbow', '鯉魚': 'carp',
        '福壽魚': 'tilapia', '日鯽': 'crucian', '白石鱸': 'whitegrunt', '眼斑擬石首魚': 'corvina', '點帶石斑': 'grouper', '龍膽石斑': 'giantgrouper', '曲腰魚': 'culter',
        '大口黑鱸': 'bbass', '孔雀鱸': 'peacock'}
COLS = {9: 'small', 10: 'ball', 11: 'short', 12: 'long', 13: 'feeling', 14: 'big-ball', 15: 'big-long'}
assert ws.cell(1, 7).value == '魚訊對應動作用' and ws.cell(1, 9).value == '小物浮標' and ws.cell(1, 15).value == '投竿專用棒型浮標'
out, cur = {}, None
for r in range(2, ws.max_row + 1):
    nm = ws.cell(r, 7).value
    if nm and str(nm).strip():
        cur = NAME[str(nm).strip()]; out[cur] = []
    if cur is None: continue
    rng = ws.cell(r, 8).value
    cells = {k: re.sub(r'\s+', '', str(ws.cell(r, c).value)) for c, k in COLS.items() if ws.cell(r, c).value not in (None, '')}
    if not cells: continue
    m = re.findall(r'\d+', str(rng or ''))
    lo, hi = (int(m[0]), int(m[1])) if len(m) > 1 else (0, 999)
    out[cur].append([lo, hi, cells])
js = '/* FLOAT_SIGNS:begin (tools/float_signs_1216.py) */\nconst FLOAT_SIGNS = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n/* FLOAT_SIGNS:end */'
s = open(HTML).read()
a, b = s.find('/* FLOAT_SIGNS:begin'), s.find('/* FLOAT_SIGNS:end */')
if a < 0: raise SystemExit('markers missing')
s = s[:a] + js + s[b + len('/* FLOAT_SIGNS:end */'):]
open(HTML, 'w').write(s)
print('ok', {k: len(v) for k, v in out.items()})
