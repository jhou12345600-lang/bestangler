"""數值表（2027-01-01 版）五張裝備表新加的「簡介」欄 → 遊戲原始碼裡 ITEM_INFO 區塊（商店彈窗的說明文字）。
python3 -I item_info_0101.py VALUES_XLSX GAME_SOURCE_HTML   （就地改寫 /* ITEM_INFO:begin */ … /* ITEM_INFO:end */ 之間）"""
import sys, json, re, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
def col(sheet):
    ws = wb[sheet]; hdr = [str(c.value or '').strip() for c in ws[1]]; i = hdr.index('簡介')
    return [(r[0].value, r[i].value) for r in ws.iter_rows(min_row=2) if r[i].value]
BAIT_KEY = {'蛆蟲': '蛆'}
ROD_KEY = {'5尺': '5feet', '12尺手竿 (基本)': '12feet', '15尺手竿': '15feet', '18尺手竿': '18feet', '輕投竿': 'C300', '重投竿': 'C360', '微拋路亞竿': 'UL', '鱒魚竿': 'ML'}
FLOAT_KEY = {'小物浮標': 'small', '小胖浮標': 'ball', '短浮標': 'short', '長浮標': 'long', '高感度浮標': 'feeling', '投竿專用球型浮標': 'big-ball', '投竿專用棒型浮標': 'big-long'}
out = {'bait': {}, 'rod': {}, 'line': {}, 'float': {}, 'food': {}}
for n, t in col('裝備-魚餌'): out['bait'][BAIT_KEY.get(n, n)] = t
for n, t in col('裝備-釣竿'): out['rod'][ROD_KEY[n]] = t
for n, t in col('裝備-釣線'):
    if n is None: continue                      # rows without a line number are notes about rod groups, not items
    k = ('%g' % float(n)); out['line'][k] = t
for n, t in col('裝備-浮標'): out['float'][FLOAT_KEY[n]] = t
for n, t in col('裝備-食物'): out['food'][n] = t
body = '/* ITEM_INFO:begin (tools/item_info_0101.py ← 數值表 2027-01-01 各裝備表的「簡介」) */\nconst ITEM_INFO = ' + json.dumps(out, ensure_ascii=False, indent=0).replace('\n', '') + ';\n/* ITEM_INFO:end */'
src = open(sys.argv[2], encoding='utf-8').read()
if '/* ITEM_INFO:begin' in src: src = re.sub(r'/\* ITEM_INFO:begin.*?/\* ITEM_INFO:end \*/', lambda m: body, src, flags=re.S)
else:
    anchor = "const foodDesc = k =>"; assert anchor in src; src = src.replace(anchor, body + '\n' + anchor, 1)
open(sys.argv[2], 'w', encoding='utf-8').write(src)
print({k: len(v) for k, v in out.items()})
