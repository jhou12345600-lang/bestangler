# 登入首頁即時 3D

- `uvfix.py`：官方 girl1.fbx 有約 700 個三角形的 UV 是壞的（Blender 和 three.js FBXLoader 讀出來都一樣）。先用 `dev/title/uvmap.py`
  的修補，再用這支第二輪修補（取樣到貼圖空白處、拉長跨圖、顏色跟四周完全不同的三角形，用周圍好的三角形重新推 UV）→ `fan_uv2.npy`。
- `build_girl.py OUT.glb`：girl1.fbx → girl1.glb。保留官方 49 根骨架、蒙皮、走路；刪掉攝影機、燈光、IK 把手與空群組；
  缺少的 body-bump1.bmp 不在素材包裡，改用由 body1.bmp 產生的法線貼圖；1.65 m、Y 軸朝上、面向 +Z；
  動作 walk（第 2–49 格無縫循環）與 idle（呼吸、頭部微動、重心轉移，腿用暫時的 IK 讓腳不滑）；眼睛獨立材質供眨眼換貼圖。
- `build_fish.py OUT.glb`：大海鰱.fbx → tarpon.glb。保留官方 30 根骨架與游泳（第 1–13 格，第 13 格＝第 1 格，無縫）。
- `title3d.js`＋`entry.js`：three.js r160 執行端，`npx esbuild entry.js --bundle --minify --format=iife --outfile=lib/title3d.min.js`。
- 打包：`GLB_DIR=… python3 -I dev/tools/title_anim.py 女孩算圖 魚算圖 乾淨封面1440.png .`
- 官方 FBX、BMP、PNG 不放進公開 repo。
