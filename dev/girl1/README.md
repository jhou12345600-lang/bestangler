# 女生角色換成 girl1.rar 原版女釣手 3D 模型（2026-12-25）

素材 girl1.rar：girl1.fbx（自有 49 關節骨架，8010 頂點）＋ body1.bmp（600×600）。素材本身不放進公開倉庫。

## 模型檢查發現的問題與修正
1. UV 超出 0～1：131 個面的 UV 跨出貼圖邊緣，貼圖重複時會取到另一邊的臉部皮膚或黑色底色，變成牛仔褲上的膚色破洞和黑塊。
   → 所有 UV 夾回貼圖內（`uvfix.py`）。
2. UV 拉長：181 個面的 UV 被拉成跨越整張貼圖的長條，造成頭髮黑塊、背心背面粉紅色條。
   → 模型左右對稱，壞的一側照好的一側鏡射複製 UV（`mirrorfix.py`，修 194 面）。
3. 材質對錯：其餘的面取到錯的材質（背心背面出現粉紅上衣、皮膚、紅色內襯；牛仔褲背面出現黑塊；鞋面出現牛仔布）。
   → 依周圍的面判斷應有的材質，用鄰近同材質面重新投影 UV。取不到時移到同材質、色調相近的貼圖區塊。
   → 共重做約 320 面（`semfix.py`、`semfix2.py`，`detect*.py` 從實際算圖找殘留）。
4. 貼圖邊緣是純黑底色：髮尾和接縫露出黑邊。
   → 島外補色（edge padding）後放大 4 倍銳化，另做法線貼圖與粗糙度貼圖：皮衣亮、牛仔布霧面（`tex.py`）。
5. 骨架和遊戲的算圖骨架（Rocketbox Bip01）不同，FBX 的「_r」關節實際在左側。
   → `retarget.html` 把她擺成 Bip01 靜止姿勢，換到 Bip01 骨架：保留 Bip01 的關節方向、她自己的骨長和逐關節蒙皮權重。手掌和腳掌另外對齊方向，手指才會正確握竿。
   → 所以遊戲所有動作（拋竿、揚竿、搏魚、收線、撈網、走路、漁獲展示）和其他角色逐格同步。

## 打包
- `char3d/char7.py` 的 `girl3d`，用 `sh run7.sh girl3d` 算圖。
- 打包：`dev/tools/girl3d_assets.py`（取代格羅麗亞／若蘭／香織原本的素材），接著跑 `rod_bend_assets.py`、`version_assets.py`。
- 遊戲：`charKey()` 讓女主角、格羅麗亞、張若蘭、藤原香織都用 girl3d；頭像用 girl3d-head。
- 沒有 girl3d 素材時，各自退回原本的圖。


## 2026-12-25（下午）四位女生：girl1 身體＋各自的服裝、配件、臉、髮型
使用者要求：四位女生（女主角、格羅麗亞、張若蘭、藤原香織）用 girl1 的 3D 模型和 3D 動作，臉、髮型、衣服、配件照各自的官方選角卡（女主角照遊戲原圖）。

1. `dress/atlas.py`：girl1 原本的 UV 島互相重疊，無法分區上色，改用 xatlas 重展一張不重疊的 2048 貼圖。
   `dress/bake2.py`：把修好的原貼圖、每個貼圖像素對應的身體位置、骨頭、材質烘進新貼圖。
2. `dress/deflate.py`：調整模型外形，讓她們穿無袖上衣。
   - 外套立領壓平到脖子，後頸不留破洞；
   - 外套的蓬袖收細到手臂，肩膀尖角做 Taubin 平滑；
   - 瀏海稍微抬高，不擋到眼睛。
3. `dress/paint.py <id>`：依身體部位與高度上色，照卡片畫出各自的服裝：
   - 格羅麗亞：紅橘花紋細肩帶上衣、毛邊牛仔短褲、咖啡長靴、皮手環；
   - 張若蘭：黑背心、黑長靴、露指手套；
   - 藤原香織：藍 T 恤、卡其短褲、短靴；
   - 女主角：紅底白花繞頸短上衣、牛仔短褲、紅綁帶涼鞋。
   - 另外調整頭髮底色和眼睛顏色。
4. `dress/face.py <id>`：把卡片上的臉（眼、鼻、嘴、下巴、臉型）用薄板樣條對到頭部正面圖，再寫回貼圖。女主角保留 girl1 原本的寫實臉，因為原圖臉部太小、太暗。
   `dress/normals.py`：用最後的貼圖重算法線貼圖，臉部不加凹凸。
5. `dress.html`＋`dress.py dress/<id>.json`：從各自的 GLB（角色.zip）取出帽子、頭髮、皮帶、腰包、褶裙，依身體地標高度與軀幹截面套到 girl1 身上，頭部配件依頭部大小縮放，輸出 `glb/<id>_g1.glb`。
6. `char3d7/char7.py` 的 giloria、ruolan、kaori、heroine 改指向 `_g1.glb`，用 `sh run7.sh <id>` 算圖。
   - `final.py` 的漁獲姿勢對 girl1 身體把拳頭放低到胸前。
   - 打包：`dev/tools/girl1_dress_assets.py`，接著跑 `rod_bend_assets.py`、`version_assets.py`。
   - 遊戲裡女主角用 heroine 這組圖；沒有這組圖時退回原 2D 圖。


## 2026-12-25（晚上）D 方案：表情、腳、全身動作、轉身、展示表演
- 表情：`dress/expr.py <id>` 在頭部正面圖上清理臉部，畫上眼瞼和嘴型，再寫回貼圖。
  - 放鬆版存成 `girl/<id>_tex.png`，其他存成 `_tex_<表情>.png`。
  - 原本卡面投影的貼圖留在 `_tex_src.png`。
  - 改了 paint 或 face 之後，要先把結果複製成 `_tex_src.png`，再重跑 expr.py 和 normals.py。
- 服裝：`dress.html` 新增兩個選項。
  - `brim`：帽簷兩側上捲；
  - `plaid`：裙子用圓柱展開的格紋貼圖。
  - 角色設定在 `dress/<id>.json`。
- 算圖：`dev/char3d7/run_g1.sh <id>` 一次算完 H、C、L 三種釣竿、CR 和 LR 捲線器圖集、站立與搏魚、展示表演、走路和轉身，任何一步失敗就回傳非 0。
  - 共用部分在 `g1.py`：腳踝角度、鞋跟、全身動作層、撈網關鍵格。
  - `catch_g1.py`：展示表演。
  - `turn_g1.py`：轉身。
- 打包：`girl1_dress_assets.py` 會先刪掉舊圖，所以只能在完整的暫存副本執行。
  1. 先把整個專案（不含 .git）複製到 /tmp/stage；
  2. 對 /tmp/stage 依序跑 girl1_dress_assets、rod_bend_assets、version_assets；
  3. 比對新舊 assets.json 後，再把 img/、assets.json、index.html 複製回專案。
