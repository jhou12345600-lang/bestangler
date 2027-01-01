import json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page()
    pg.goto('http://localhost:8778/'); pg.wait_for_function('typeof titleScene!=="undefined" && titleScene.ready', timeout=180000)
    d=pg.evaluate("""(()=>{
      const fish = {}; for (const [k,f] of Object.entries({...FISH, ...SMALL_FISH})) fish[k] = { name: f.name, bands: f.bands, gold: f.gold, s10: f.silver(10), s20: f.silver(20) };
      return { fish, KG, KG_CM, LEVEL_EP, TITLES, PONDS: PONDS.map(p=>({id:p.id,name:p.name,lv:p.lv,fee:p.fee,fish:p.fish,rods:p.rods,rules:p.rules})), POND5: POND5_SOON,
        RODS, LINES, FLOATS, BAITS, FOODS, CHAR_STATS, HOOK_RATE, BAIT_PACK, WEAK_SNAP, FLOAT_SIGNS, ITEM_INFO };
    })()""")
    json.dump(d, open('/tmp/game_data.json','w'), ensure_ascii=False, indent=1); print('ok', len(json.dumps(d)))
    b.close()
