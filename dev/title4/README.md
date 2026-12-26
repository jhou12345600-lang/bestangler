# 登入首頁 V4「晨光・巨魚之約」工程說明

## 開關與部署
- 只在 `/2/` 開（`dev/tools/make_v4_entry.py` 產生 `2/index.html`：同一份遊戲、`<base href="../">`、`window.TITLE_V4 = 1`）。本機可在網址加 `?v4=1`。
- 根目錄 `/` 維持原版首頁（V4 程式不啟動；v3 即時 3D 首頁也關著，`?v3=1` 才開）。存檔、帳號、Firebase 設定兩邊共用。
- 回滾：刪掉 `2/` 即可（根目錄不受影響）；或 revert V4 的提交。玩家資料不受回滾影響。

## 畫面組成（由後往前）
1. 遠景 `img/title4-bg-m|d.webp`：官方封面的天空與左側樹林（去掉標誌與殘留筆觸），對岸遠山與樹線為程序剪影、填封面的樹葉筆觸；晨光調色。`dev/title4/backdrop.py`。
2. 3D 水面（`lib/title3d_v4.min.js`）：遠景沿地平線鏡射的倒影＋程序水波＋事件漣漪＋菲涅耳＋太陽碎光；大海鰱分三份共用同一副骨架：水面上、水面下（染水色、隨深度變淡）、倒影。
3. 前景石台 `img/title4-rock.webp`：封面原畫的石塊剪出（`rock.py`），女孩的腳踩在石台頂面。
4. 女孩 GLB（官方骨架，idle 加上 lookH_low / lookH_high / lookB / lean 的加成動作），太陽在左後方、天空補光、湖面反光、影子落在石台上。
5. 遊戲畫布：官方標誌原樣（`logo.py`＋`logo_clean.py` 從封面分離、縮小）。
6. HTML 登入面板 `#v4p` 與頁尾 `#v4f`（版權、動態開關），原生按鈕與表單；原本的帳號／密碼輸入框直接搬進面板，AUTH／FB 呼叫完全沿用。

## 演出時間軸（14 秒循環，單一時鐘：`create()` 裡的 director）
| 秒 | 女孩 | 大海鰱／水面 |
|---|---|---|
| 0–1 | 待機呼吸 | 平靜 |
| 1–3 | 重心轉移（idle 片段） | 水下由右側遠處接近（淡輪廓） |
| 3–4.5 | 3.35 轉頭（頭 0.35 秒，身體 0.6 秒跟上） | 3.45／3.85／4.22 水面小漣漪；先下沉蓄力，4.15 起 0.35 秒衝出 |
| 4.5–5.54 | 4.58 起微微前傾；視線隨魚的高度往上 | 出水（水花＋漣漪，同一格）、弧形飛躍約 1.3 m、1.04 秒，身體沿速度方向；尾鰭加速擺動 |
| 5.54 | | 入水（水花＋漣漪），尾鰭入水小水花 |
| 5.7–8 | 6.5 起慢慢回正 | 水下游離、變深變淡 |
| 8–14 | 待機 | 漣漪消散、湖面恢復 |
- 事件在一個循環只發一次（`fired`），切回前景時時鐘最多前進 0.1 秒，不補播。
- 表單輸入中（焦點在輸入框）：下一圈不再出魚（正在飛的那一跳會落完）。

## 畫質分級
`high`（陰影、全量水花、像素比 ≤2）→ `standard`（像素比 ≤1.3、水花 60%）→ `low`（像素比 0.9、水花 35%、水面少一層細節）→ `static`（同構圖海報）。
- 開始等級：系統「減少動態」或面板開關關閉 → static；沒有 WebGL → static；2 核以下或記憶體 <2 GB → low；觸控裝置 → standard；其他 → high。
- 監測：平滑後的影格時間 >26 ms 持續 3 秒 → 降一級（只降不升，避免來回跳）。
- 模型／程式 404、WebGL 掉線 → static。3D 場景在遊戲必要圖片（UI 圖集、選角）載完後才開始載，不跟登入按鈕搶頻寬。

## 指令
```
python3 dev/title4/logo.py && python3 dev/title4/logo_clean.py && python3 dev/title4/rock.py && python3 dev/title4/backdrop.py   # 在 ART 目錄
python3 dev/title3d/build_girl.py girl1.glb ; python3 dev/title3d/build_fish.py tarpon.glb                                    # Blender 5.3（bpy）
npx esbuild dev/title3d/entry_v4.js --bundle --minify --format=iife --outfile=lib/title3d_v4.min.js
python3 dev/tests/title4_posters.py URL/2/ ART && python3 -I dev/tools/title4_assets.py ART GLB .
python3 -I dev/tools/make_site.py dev/game-source.html . firebase-config.js; python3 -I dev/tools/version_assets.py .; python3 -I dev/tools/stamp_build.py .; python3 -I dev/tools/make_v4_entry.py .
```
測試（本機 Firebase 模擬器 demo 專案，不碰正式資料）：`title4_flows.py`、`title4_resilience.py`、`title4_layouts.py`、`title4_contrast.py`、`title4_cycles.py`、`title4_soak.py`、`title4_inp.py`、`title_bench.py`。
