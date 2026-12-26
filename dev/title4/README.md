# 登入首頁 V4「晨光・巨魚之約」工程說明

## 開關與部署
- 根目錄首頁就是 V4（`dev/tools/make_v4_entry.py` 在 `index.html` 加 `window.TITLE_V4 = 1` 與 HTML 首屏海報）。舊的 `/2/` 預覽已移除。
- 網址加 `?v4=0` 暫時回到原版首頁（對照、救急用）。
- 回滾：revert V4 的提交，或在 build 時不跑 `make_v4_entry.py`（遊戲程式沒有 `TITLE_V4` 就走原版首頁）。玩家資料不受回滾影響。

## 全螢幕（沒有黑邊、條紋、鏡像側邊）
- 首頁時畫面由一張蓋滿整個視窗（含瀏海／Home 條安全區）的 2D 畫布 `#v4c` 負責，放在舞台後面；舞台本身透明。
- 3D 模組的相機是照 720×1280 邏輯頁面建的，再用 view offset 擴大到整個視窗看得到的範圍，所以構圖不變、多出來的空間只是「看到更多世界」。
- 很高的手機（例如 390×844）：舞台靠上，下方延伸的是湖面，登入面板放在那裡。很寬的螢幕（21:9）：舞台靠左，右邊延伸的是對岸。
- 平板（直式）：遠景以地平線為中心放大到填滿寬度（不用補畫）。
- 面板與頁尾在 `#wrap` 裡（避開安全區），位置由 `V4.place()` 依舞台位置計算；桌機版魚跳的位置會避開面板實際的左緣。
- 場景淡入淡出時，視窗其餘部分與面板一起淡出（`V4.post`）。

## 畫面組成（由後往前）
1. 遠景 `img/title4-bg-m|d.webp`（`dev/title4/backdrop2.py`）：官方封面的天空與左側樹林（去掉標誌、殘留筆觸、樹林裡的白色水花斑點），
   對岸是程序生成、不重複的三層（遠山、丘陵、樹線），從樹林後一路延伸到最右邊，霧氣與空氣透視；手機版上方（狀態列）往天頂漸層。
   手機版邏輯範圍 x 0..720、y -150..640（2 px／單位）；桌機版 x -160..3110、y -120..800（1.25 px／單位，寬 4088 px，在行動 GPU 4096 上限內）。地平線以下是湖色，3D 貼圖邊緣延伸。
2. 3D 水面（`lib/title3d_v4.min.js`）：遠景沿地平線鏡射的倒影＋程序水波＋事件漣漪＋菲涅耳＋太陽碎光；大海鰱分三份共用同一副骨架：水面上、水面下（染水色、隨深度變淡）、倒影。
3. 前景石台 `img/title4-rock.webp`：封面原畫的石塊剪出（`rock.py`），再往左延伸 330 px、依逆光晨光壓暗降飽和、頂邊亮線收斂、近水處加潮濕感（`rock2.py`）。腳下有柔和的接觸陰影（所有畫質）。
4. 女孩 GLB（官方骨架，idle 加上 lookH_low / lookH_high / lookB / lean 的加成動作），太陽在左後方、天空補光、湖面反光、影子落在石台上。
5. 官方標誌原樣（`logo.py`＋`logo_clean.py` 從封面分離、縮小），畫在 `#v4c` 上。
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
`high`（陰影、全量水花、像素比 ≤2）→ `standard`（像素比 ≤1.3、水花 60%）→ `low`（像素比 0.9、水花 35%、水面少一層細節）→ `static`。
- `static` 有 WebGL 時是「同一個場景算一張靜止畫面」（任何尺寸都精準，不再動）；沒有 WebGL／模型或程式載入失敗／WebGL 掉線時才用海報 `title4-poster-m|ms|d`。
- 開始等級：系統「減少動態」或面板開關關閉 → static；沒有 WebGL → static；2 核以下或記憶體 <2 GB → low；觸控裝置 → standard；其他 → high。
- 監測：平滑後的影格時間 >26 ms 持續 3 秒 → 降一級（只降不升，避免來回跳）。
- 模型／程式 404、WebGL 掉線 → static。3D 場景在遊戲必要圖片（UI 圖集、選角）載完後才開始載，不跟登入按鈕搶頻寬。

## 指令
```
python3 dev/title4/logo.py && python3 dev/title4/logo_clean.py && python3 dev/title4/rock.py && python3 dev/title4/rock2.py && python3 dev/title4/backdrop2.py   # 在 ART 目錄
python3 dev/title3d/build_girl.py girl1.glb ; python3 dev/title3d/build_fish.py tarpon.glb                                    # Blender 5.3（bpy）
npx esbuild dev/title3d/entry_v4.js --bundle --minify --format=iife --outfile=lib/title3d_v4.min.js
python3 -I dev/tools/title4_assets.py ART GLB . （先打包一次）→ 建置 → python3 dev/tests/title4_posters.py "URL/?v4test=1" ART → 再打包、再建置
python3 -I dev/tools/make_site.py dev/game-source.html .; python3 -I dev/tools/version_assets.py .; python3 -I dev/tools/stamp_build.py .; python3 -I dev/tools/make_v4_entry.py .
```
測試（本機 Firebase 模擬器 demo 專案，不碰正式資料）：`title4_flows.py`、`title4_resilience.py`、`title4_layouts.py`、`title4_contrast.py`、`title4_cycles.py`、`title4_soak.py`、`title4_inp.py`、`title_bench.py`。
