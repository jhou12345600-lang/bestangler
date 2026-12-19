# 交接說明（給官方開發團隊）

## 程式架構（`index.html`）

整個遊戲是一個 HTML 檔，邏輯解析度 720×1280。

- **畫面層**：
  - `#gl`：WebGL 水面著色器（折射、倒影、波浪、漣漪、陽光）。
  - `#cv`：Canvas 2D，繪製所有原作美術與 UI。
- **場景**：
  - `titleScene`：讀取與登入
  - `lobbyScene`：大廳地圖
  - `pond`：釣魚，含拋竿、等待、搏魚、水下鏡頭
  - `catchScene`：結算
- **遊戲資料**：`FISH`（魚種數值）、`PONDS`（釣池）、`RODS`、`LINES`、`FLOATS`、`BAITS` 都在檔案開頭，可以直接調整數值。
- **連線**：`NET` 是統一介面，有兩種後端：
  - `FB`：公開網站用，Firebase Auth 加 Realtime Database。
  - `claude`：Claude 頁面版。
- **存檔**：玩家狀態物件是 `S`。
  - 登入後存在 `users/{uid}/save`，內容為 JSON 字串。
  - 本機另存一份 `localStorage` 當快取。

## Realtime Database 資料結構

| 路徑 | 內容 | 權限 |
|---|---|---|
| `users/{uid}/profile` | 帳號、選填信箱 | 只有本人可讀寫 |
| `users/{uid}/save` | 完整存檔 | 只有本人可讀寫 |
| `leaderboard/{uid}` | 名稱、等級、EP、漁獲數、最佳紀錄 | 登入者可讀，只有本人可寫 |
| `online/{uid}` | 線上狀態（所在釣池） | 登入者可讀，只有本人可寫，斷線自動移除 |
| `pond/{id}/{uid}` | 同池即時狀態（浮標、搏魚、表情） | 同上 |
| `feed/{pushId}` | 漁獲通知 | 只能新增，不能修改 |
| `chat/world`、`chat/p{池}` | 聊天訊息（最多 60 字） | 登入者可讀；只能新增，每人至少間隔 1.5 秒（`chatT/{uid}`） |
| `dm/{較小uid}_{較大uid}/{pushId}` | 好友對話（最多 60 字） | 只有這兩人可讀；只能新增，寄件人必須是本人且已是好友，和聊天共用 1.5 秒間隔（`chatT/{uid}`） |
| `ids/{帳號}` | 帳號對應 uid，用來以帳號加好友 | 登入者可讀，只能由該帳號本人建立一次 |
| `requests/{對方}/{我}` | 好友邀請 | 收件人可讀可刪，寄件人可建立 |
| `friends/{uid}/{好友uid}` | 好友名單 | 只有本人可讀；接受邀請時雙方同時寫入 |
| `records/{魚種}` | 全服最大紀錄魚 | 登入者可讀，只能寫入比現有紀錄更大的魚 |
| `gifts/{收件人}/{pushId}` | 禮物 | 只能送給好友；數量有上限；每人至少間隔 3 秒（`giftT/{uid}`）。收件人領取後刪除 |

同池即時狀態另外帶有 `x`（在碼頭上的位置）、`w`（走動方向）和 `c`（角色 id：`johnson` 強森、`giloria` 格羅麗亞、`anthony` 安東尼、`ruolan` 張若蘭、`kaori` 藤原香織；舊版的 `b`／`g` 會當成強森／格羅麗亞）。

## 素材建置流程（`dev/tools/`）

1. `esrgan.py`：Real-ESRGAN x2 放大，需要 `RealESRGAN_x2plus.pth` 權重與 PyTorch。
2. `roto.py`、`girlfix.py`：從官方截圖去背，製作碼頭上的角色姿勢（現在只用在走路和大廳）。
3. `build_assets.py 原始images資料夾 工作資料夾 輸出資料夾`：輸出 WebP 圖集與 `assets.json`。
4. `make_site.py`：把 `dev/game-source.html` 包成完整網站。
5. `angler_anim.py 輸出資料夾`：釣魚動作圖集（`build_assets.py` 最後會自動執行）。
   - 女角：官方 `fishing/girl/<竿號>/` 的 124 格動畫，每種竿一張圖集 `img/ang-girl-<竿號>.webp`，竿子畫在圖裡。程式自動找出竿尖和撈網位置。
   - 男角：`char3d/anim_boy.py render H|C|L` 用 three.js 算繪同樣格數（手竿、投竿、路亞竿三種），竿子和撈網是 3D 物件，輸出到 `char3d/out/anim/`。
   - 格數對照（`girl-animation.txt`）：待機 1-32、揚竿 33-56、搏魚 57-63、大魚中鉤 64-70、撈魚 71-85、拋竿 86-124。

## 這一版新增的程式重點

- **碼頭與鏡頭**：`pond.wx` 是自己在碼頭上的位置，`pond.camW` 是鏡頭位置，單位是在碼頭處 1 單位等於 300 像素。全域變數 `CAMX` 讓 `proj()` 依透視平移。背景用鏡像拼接，水面著色器的 `cam` uniform 也會一起平移。
- **角色**：七位角色在 `CHARS`。`girl` 女主角是原作的圖；`boy` 男主角與五位新角色（`johnson` 強森、`giloria` 格羅麗亞、`anthony` 安東尼、`ruolan` 張若蘭、`kaori` 藤原香織，官方 2026-12-19 select.rar）都是 3D 算圖，用同一組關鍵影格，動作完全同步。新角色的素材：`ang-<id>-H|C|L|CR|LR`、`<id>-idle|fight|catch|walk`、`meta.chars[<id>]`（錨點、手的位置、走路、漁獲姿勢）。原始檔在 `dev/char3d7`（`char7.py` 是每位角色的穿著設定，照官方 12-19 全身參考圖；服裝步驟在 `outfit7.js`：paint 逐像素重畫原模型貼圖、belt／boots／holster／bracelet／pony／pockets／cuffs，`run7.sh <id>` 算出全部動作，`tools/chars7_assets.py` 打包）。`charInfo()` 回傳角色的圖、錨點和握竿位置，`drawChar()` 負責畫角色，`charHand()` 負責算出握竿的手的位置。
- **選角**：新玩家（`S.charPicked` 為 false）登入後先到 `charSelectScene`（`goHome()`），從五位新角色選一位，選定後寫入存檔（`charPickedAt`），之後不能更換（只剩「我的角色」查看）。舊帳號保留男主角／女主角。
- **男主角美術**：在 `dev/tools/char3d/` 用 three.js 算繪。
  - `final.py` 輸出待機、搏魚、結算和頭像。
  - `walk.py` 輸出走路動畫的 8 格。
  - 模型是 Microsoft Rocketbox 的 Male_Adult_10（年輕男性），MIT 授權。執行前設定 `MODEL`、`PREFIX` 環境變數即可換人。
- **釣魚動作**：`pond.angNow()` 依狀態決定播放哪一格，`drawAngFrame()` 畫出來並回傳竿尖位置（魚線從這裡接出）。
  - 拋竿：`startCast` 播 86-124，第 99 格（竿子朝前）放出浮標。
  - 揚竿：中魚播 33-41 接搏魚 57-63 循環；沒鉤到或收竿播完整 33-56。
  - 撈魚：`pond.land()` 後播 71-77 並停在 77（撈網在身旁），`drawNetFish()` 讓魚掛在網口、嘴接魚線。
  - 同池釣友也用同一套圖（`presence.r` 是對方的竿號）。走路時沿用舊的待機圖。
- **水下搏魚**：`pond.drawUnder()`，依 `pond.line` 和 `pond.fish` 的狀態畫出來。
  - 鏡頭固定，魚在畫面上移動：衝刺時往左、沒力時往右、沒體力後被拉到右上方水面。
  - 釣線接在魚嘴上。各魚種的嘴部位置和身長量自官方魚圖，存在 `FISH_ART`。
  - 魚依真實比例繪製：身長每公分 3 px（`PX_PER_CM`），再乘遠近比例。
  - 水下的魚有來自水面的光線、身上的水紋光影和水色，在 `drawLitFish()`。
- **聊天、好友、送禮**：
  - 介面在 `chatModal`、`friendsModal`、`playerCard`、`giftModal`。
  - 資料讀寫在 `FB.sendChat`、`FB.requestFriend`、`FB.acceptFriend`、`FB.sendGift`、`FB.claimGift`。
  - 禮物內容由 `applyGift` 加進存檔。
  - 不雅字清單是 `BAD_WORDS`。
- **模擬器測試**：`dev/tools/mp_test3.py` 用兩個瀏覽器測試走動、聊天、加好友和送禮。
  - 正式站檢查：`python3 dev/tools/live_test2.py 網址` 會用兩個暫時帳號測試，結束後自動刪除。
  - 模擬器要先載入規則：`curl -X PUT -H "Authorization: Bearer owner" --data-binary @database.rules.json "http://127.0.0.1:9000/.settings/rules.json?ns=demo-bestangler"`

## 官方數值表對應（2026/10/26）

所有數值都集中在 `index.html` 開頭的「GAME DATA」區塊，可以直接改。

| 官方表 | 程式 |
|---|---|
| 成就 | `TITLES` |
| 等級 | `LEVEL_EP` |
| 魚種數值表 | `FISH[魚].bands`，格式為 `[最小公分, 最大公分, 魚力值, 體力值, 經驗值]`；另有 `silver` 回魚費公式、`gold` 采金 |
| 魚類尺寸和重量對照表 | `KG`、`fishKg()` |
| 魚池 | `PONDS`（`fee`、`rules`、`fish`） |
| 裝備-釣竿 | `RODS`（`cast` 拋投距離、`line` 釣線長度、`maxCm` 魚體尺寸限制） |
| 裝備-釣線 | `LINES`（`S` 承受力、`life` 生命值、`fits` 適配釣竿和會咬餌的魚） |
| 裝備-浮標 | `FLOATS`（`sens` 敏感度） |
| 裝備-魚餌 | `BAITS`（`rates` 釣獲率 %、`rods` 適用釣竿）；一包份數是 `BAIT_PACK` |
| 斷線 | 官方公式 P + F > S。P 依釣線換算：收線刻度到頂 = 用到該線承受力的 80%，所以斷線風險取決於魚力和釣線的比例。另有 `BREAK_MARGIN`（1.3，承受力餘裕）、`BREAK_GRACE`（1.2 秒）、`WEAK_SNAP`（舊線自斷機率 0.15） |
| 搏魚時間 | 官方公式 秒 = 體力值 / 100（`FIGHT_DRAIN`）：沒在放線時每秒扣 100；體力歸零後約 2 秒拉到岸邊 |
| 揚竿成功率 | `HOOK_RATE`（0.5，浮標全沉期間揚竿、或路亞被咬後揚竿）；`BITE_WINDOW`（3 秒，只用在路亞池） |
| 魚訊（浮標動作） | `FLOAT_SIGNS`（由 `dev/tools/float_signs_1216.py` 從數值表「裝備-浮標」匯入）→ `parseSign` / `signTimeline`；全沉 = `float.sink >= 1` |
| 搏魚公式 | `pond.updateFight()`、`pond.fishForce()`（魚力值波幅）、`pond.readControls()`（收線光條） |
| 任務 | `missionList()` |
| 排行榜 | `leaderboardModal()`；週與月成績存在 `leaderboard` 的 `wk/wep`、`mo/mep` |

### 官方表空白處，我先填的估計值（請官方確認）

- **戰鬥池、路亞池魚種**：表格空白的魚力值、體力值、經驗值，用下列公式估：
  - 魚力值 ＝ 區間上限 ＋ 5
  - 體力值 ＝ 上限 × 10，最多 1000
  - 經驗值 ＝ 上限 × 4（戰鬥池）或 × 3（路亞池）
- **孔雀鱸**：官方表只列到 21~30 公分，其餘尺寸比照大口黑鱸。
- **曲腰魚重量**：不在重量對照表裡，是估算值。
- **MH 重型路亞竿**：不在釣竿表裡，但「深水魚」假餌需要它。暫定售價 800 金幣、拋投距離 5、釣線長 700 公尺、魚體上限 120 公分。
- **任務獎勵**：官方只填了「每日登入」和「第一尾魚」。其他獎勵是暫定，都在 `missionList()` 裡：
  - 各池釣 10 尾：100 銀幣
  - 各池釣 100 尾：1000 銀幣、10 金幣
  - 每日公斤挑戰：10 公斤 200 銀幣；50 公斤 500 銀幣、5 金幣；100 公斤 1000 銀幣、10 金幣
  - 第一尾采金魚：500 銀幣
  - 全服紀錄魚：300 銀幣、3 金幣
- **收費衝突**：「魚池」表裡，競技池和戰鬥池的公告文字與「費用」欄不一致。程式照「費用」欄收費，公告也改成一致：
  - 競技池每竿 1 金幣
  - 戰鬥池每 10 分鐘 1000 金幣
- **搏魚換算**：
  - 收線光條每格等於釣力值 10。
  - 魚線長度：魚每秒拉出 F × 0.04 公尺，收線每秒收回 P × 0.045 公尺。
  - 這些係數都可以在 `updateFight()` 調整。

### 舊存檔轉換

`migrateSave()` 會自動處理：

- 舊的 0.4 號線換成 2 號線。
- 舊的圓浮標換成短浮標。

經驗值不變，但等級改照官方新的等級表計算。

## 建議官方補上或決定的事項

- **伺服器端功能**：下列項目需要伺服器和法務確認，這一版只放說明畫面或沒有做：
  - 儲值金流
  - 幸運摸彩（收件資料、EZWAY 實名、出貨後台）
  - 其他池采金魚的失敗機制與 JP 彩金池
  - 邀請碼
  - 點廣告賺金幣
- **橫式版型**：邏輯畫面高度固定 1280，寬度依視窗比例在 720（手機直式）到 2276（16:9）之間變化，全域變數是 `LW`。
  - 照 720 寬設計的畫面（彈出框、登入、結算）畫在置中的面板裡，用 `withView(PX, 0, 1, …)`。
  - `hit()` 和 `placeField()` 會依 `VT` 自動換算座標。
  - 釣魚池、水下、大廳地圖則用全寬繪製。

- **男主角**：目前是暫代的 3D 算繪美術，可以換成官方畫風的男主角。換的時候保持同樣的錨點，也就是腳底在畫面 y=1266、身體中心在 x=392。
- **聊天管理**：目前只有用戶端的不雅字過濾和個人封鎖，沒有檢舉和後台。正式營運建議加 Cloud Functions 做審核，並定期清除舊訊息。

- **角色動畫**：釣魚時已用 124 格動畫（待機、拋竿、揚竿、搏魚、撈魚）。走路還沒有動畫，目前用待機圖上下起伏表現。
- **防作弊**：若要正式營運，建議加遊戲伺服器（例如 Cloud Functions），由伺服器結算漁獲與排行榜。
- **找回密碼**：若需要，可改成用信箱登入，再搭配 Firebase 的重設密碼信。
- **Firebase 專案**：可以換成官方自己的專案，改 `firebase-config.js` 即可。搬移帳號和資料的步驟見下方「伺服器交接」。

## 伺服器交接

遊戲沒有自己的後端主機：網站是 GitHub Pages 上的靜態檔案，帳號和資料在 Firebase 專案 `bestangler-83bed`。

- **直接接手（帳號存檔不用搬）**：在 Firebase 專案設定 > 使用者和權限把官方 Google 帳號加為擁有者，再升級 Blaze 方案改綁官方帳單。GitHub 可加官方為協作者（網址不變），或轉移倉庫（網址會變成官方帳號底下）。
- **搬到官方自己的專案**：
  1. 新專案開啟「電子郵件/密碼」和「匿名」登入，建立 Realtime Database，發布 `database.rules.json`。
  2. `firebase auth:export` 匯出帳號，再用舊專案的密碼雜湊參數執行 `firebase auth:import`（SCRYPT），uid 和密碼都保留。
  3. Realtime Database 匯出 JSON 再匯入新專案。
  4. 換掉 `firebase-config.js`，把 `index.html`、`firebase-config.js`、`assets.json`、`img/`、`lib/` 放到官方主機。
  5. 舊網址放轉址頁。


## 單次帳號調整（GRANTS）
- 位置：index.html 的 `GRANTS` 清單與 `applyGrants()`。玩家登入時，若帳號符合且存檔裡還沒有該筆 id（`S.grants`），就套用一次並記錄，之後不會再套用，扣款照常。
- 2026-11-25：帳號 gavin 金幣改為 1000（id `gavin-gold-1000-20261125`）。
- 之後更新遊戲時保留這些舊項目，不要改 id；新的調整加新的一筆。官方接手伺服器後，也可以直接在 Firebase 後台改 `users/<uid>/save`。
