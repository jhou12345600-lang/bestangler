// 登入首頁即時 3D（官方 girl1.fbx／大海鰱.fbx 轉成的 GLB）。打包成 lib/title3d.min.js，首頁顯示後才載入。
// 女孩：石台上來回走 → 走到盡頭停下待機（呼吸、頭部微動、重心轉移、眨眼）→ 轉身 → 走回去。
// 大海鰱：從急流浮上來往右游出畫面，再從右邊游回來潛下去；水花、漣漪跟著浮出、潛水與尾鰭擺動。
// 遊戲端（2D canvas）負責合成：drawGirl() 直接畫到主畫面，drawFish() 畫進水面圖層（讓遊戲疊上水的遮罩），drawFx() 畫水花。
import {
  WebGLRenderer, Scene, OrthographicCamera, DirectionalLight, HemisphereLight, AnimationMixer, LoopRepeat,
  Mesh, PlaneGeometry, ShadowMaterial, PMREMGenerator, Texture, EquirectangularReflectionMapping, SRGBColorSpace,
  ACESFilmicToneMapping, PCFSoftShadowMap, Vector3, Quaternion, Euler, MathUtils, TextureLoader
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const TAU = Math.PI * 2;
const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;

export async function create(o) {
  // o: { girl, fish, blink: urls; env: HTMLImageElement (the clean cover); ledgeY(x); pxPerLogical(); girlPath: [x0, x1];
  //      fishY, fishA, fishB (logical px); quality: 1 | 2 }
  const canvas = document.createElement('canvas');
  const r = new WebGLRenderer({ canvas, antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'low-power' });
  r.outputColorSpace = SRGBColorSpace; r.toneMapping = ACESFilmicToneMapping; r.toneMappingExposure = 1.12;
  r.shadowMap.enabled = o.quality > 1; r.shadowMap.type = PCFSoftShadowMap;
  r.setClearColor(0x000000, 0);
  // environment from the cover itself: the lake's colours light the skin, leather and the tarpon's scales
  const envTex = new Texture(o.env); envTex.mapping = EquirectangularReflectionMapping; envTex.colorSpace = SRGBColorSpace; envTex.needsUpdate = true;
  const pm = new PMREMGenerator(r); const env = pm.fromEquirectangular(envTex).texture; pm.dispose(); envTex.dispose();
  const loader = new GLTFLoader();
  const [G, F, blinkTex] = await Promise.all([loader.loadAsync(o.girl), loader.loadAsync(o.fish), new TextureLoader().loadAsync(o.blink)]);
  blinkTex.colorSpace = SRGBColorSpace; blinkTex.flipY = false;

  // ---------------- girl ----------------
  const gs = new Scene(); gs.environment = env;
  const girl = G.scene; gs.add(girl);
  let eyeMat = null, eyeTex = null;
  girl.traverse(c => {
    if (!c.isMesh) return;
    c.castShadow = true; c.frustumCulled = false;
    const m = c.material; m.envMapIntensity = .8;
    if (m.name === 'girl1_eye') { eyeMat = m; eyeTex = m.map; }
    if (m.name === 'girl1_body') m.normalScale && m.normalScale.set(.8, .8);
  });
  const sun = new DirectionalLight(0xffd9a8, 2.6); sun.position.set(-2.2, 3.2, -2.4);    // the cover's sun: upper left, behind her
  sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -.0005; sun.shadow.radius = 4;
  Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 2.2, bottom: -.4, near: .1, far: 10 });
  sun.target = girl; gs.add(sun);
  const front = new DirectionalLight(0xd6e4ff, .95); front.position.set(1.5, 1.4, 3); gs.add(front);   // soft sky fill from the viewer's side
  gs.add(new HemisphereLight(0xcfe0ff, 0x6a5c3e, 1.0));
  const ground = new Mesh(new PlaneGeometry(4, 4), new ShadowMaterial({ opacity: .34 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; gs.add(ground);
  const gm = new AnimationMixer(girl);
  const clip = n => G.animations.find(a => a.name === n);
  const walkA = gm.clipAction(clip('walk')), idleA = gm.clipAction(clip('idle'));
  walkA.setLoop(LoopRepeat); idleA.setLoop(LoopRepeat); walkA.play(); idleA.play(); idleA.weight = 0;
  const GH = 1.62;                                   // her height in the GLB (m)
  const GIRL_PX = o.girlPx || 320;                   // on screen (logical px)
  const PXM = GIRL_PX / GH;
  const WALK = .567;                                 // m/s: the official walk covers ~0.7 body heights per 2 s cycle
  const YAW = MathUtils.degToRad(62);                // 3/4 view in her walking direction
  const camG = new OrthographicCamera(-1, 1, 1, -1, -20, 20);
  const GW = 300, GHt = 400;                         // logical size of the girl's render box (she is drawn into it)
  const g = { x: o.startX ?? o.girlPath[0] + 30, dir: o.startDir || 1, yaw: (o.startDir || 1) * YAW, st: 'walk', t: 0, wIdle: 0, idleFor: 3, blinkIn: 2.5, blinkT: 0, turnFrom: 0 };

  // ---------------- tarpon ----------------
  const fsn = new Scene(); fsn.environment = env;
  const fish = F.scene; fsn.add(fish);
  fish.traverse(c => { if (c.isMesh) { c.frustumCulled = false; c.material.envMapIntensity = 1.1; } });
  const fsun = new DirectionalLight(0xffe2b8, 2.4); fsun.position.set(-2, 4, 1.5); fsn.add(fsun);
  fsn.add(new HemisphereLight(0xd8ecff, 0x2f5a52, .9));
  const fm = new AnimationMixer(fish); const swimA = fm.clipAction(F.animations[0]); swimA.setLoop(LoopRepeat); swimA.play();
  const bones = {}; fish.traverse(c => { if (c.isBone) bones[c.name] = c; });
  const rest = {}; for (const n of ['Jaw', 'fin_Right', 'fin_Left']) if (bones[n]) rest[n] = bones[n].quaternion.clone();
  const FISH_PX = o.fishPx || 250, FPXM = FISH_PX / 1.52;   // the GLB tarpon is ~1.52 m from snout to tail fork
  const camF = new OrthographicCamera(-1, 1, 1, -1, -20, 20);
  const FW = 470, FH = 200;
  const fsh = { st: 0, t: 0, x: o.fishA, depth: -.3, alpha: 0, dir: 1, beat: 0, lastBeat: 0 };
  const FV = o.fishV || 165;
  const durs = () => [(o.fishB - o.fishA) / FV, 1.6, (o.fishB - o.fishA) / FV, 2.2];

  // ---------------- 2D effects (droplets, rings), logical px ----------------
  const fx = [];
  const splash = (x, y, n, power) => {
    for (let i = 0; i < n; i++) {
      const a = -Math.PI / 2 + (Math.random() - .5) * 1.9, v = power * (.5 + Math.random() * .7);
      fx.push({ k: 'd', x: x + (Math.random() - .5) * 18, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: 1.2 + Math.random() * 2.2, life: .55 + Math.random() * .4, t: 0 });
    }
    fx.push({ k: 'r', x, y: y + 4, r0: 8, r1: 34 + power * .12, life: 1.1, t: 0 });
  };

  const tmpQ = new Quaternion(), tmpE = new Euler();
  function update(dt) {
    dt = Math.min(dt, .1);
    // --- girl state machine
    const [X0, X1] = o.girlPath;
    g.t += dt;
    if (g.st === 'walk') {
      g.x += g.dir * WALK * Math.sin(Math.abs(g.yaw)) * PXM * dt;
      if ((g.dir > 0 && g.x >= X1) || (g.dir < 0 && g.x <= X0)) { g.x = MathUtils.clamp(g.x, X0, X1); g.st = 'stop'; g.t = 0; g.idleFor = 2.4 + Math.random() * 2.2; }
    } else if (g.st === 'stop' && g.t > g.idleFor) { g.st = 'turn'; g.t = 0; g.turnFrom = g.yaw; }
    else if (g.st === 'turn') {
      const k = Math.min(1, g.t / .9); g.yaw = g.turnFrom + (-g.turnFrom - g.turnFrom) * ease(k);
      if (k >= 1) { g.dir = -g.dir; g.yaw = g.dir * YAW; g.st = 'walk'; g.t = 0; }
    }
    const wantIdle = g.st !== 'walk' ? 1 : 0;
    g.wIdle += (wantIdle - g.wIdle) * Math.min(1, dt / .3);
    idleA.weight = g.wIdle; walkA.weight = 1 - g.wIdle;
    gm.update(dt);
    girl.rotation.y = g.yaw;
    // blink every 2.5-5.5 s (120 ms), sometimes a double blink
    g.blinkIn -= dt;
    if (g.blinkIn <= 0) { g.blinkT = .12; g.blinkIn = Math.random() < .18 ? .25 : 2.5 + Math.random() * 3; }
    if (g.blinkT > 0) g.blinkT -= dt;
    if (eyeMat) { const m = g.blinkT > 0 ? blinkTex : eyeTex; if (eyeMat.map !== m) { eyeMat.map = m; eyeMat.needsUpdate = true; } }

    // --- tarpon state machine: 0 surfaces and swims right, off screen; 1 wait; 2 swims back from the right and dives; 3 wait
    const D = durs(); fsh.t += dt;
    if (fsh.t >= D[fsh.st]) { fsh.t = 0; fsh.st = (fsh.st + 1) % 4; if (fsh.st === 2) fsh.x = o.fishB; }
    const p = fsh.t / D[fsh.st];
    if (fsh.st === 0) {
      fsh.dir = 1; fsh.x = o.fishA + (o.fishB - o.fishA) * p;
      const k = Math.min(1, p / .22); fsh.depth = -.32 * (1 - ease(k)); fsh.alpha = Math.min(1, k * 1.6);
      if (fsh.t - dt <= 0 && fsh.t > 0) splash(fsh.x + 40, o.fishY - 6, 18, 150);    // breaks the surface
    } else if (fsh.st === 2) {
      fsh.dir = -1; fsh.x = o.fishB - (o.fishB - o.fishA) * p;
      const k = Math.max(0, (p - .78) / .22); fsh.depth = -.34 * ease(k); fsh.alpha = 1 - k;
      if (p > .8 && !fsh.dived) { fsh.dived = true; splash(fsh.x - 30, o.fishY - 4, 16, 140); }
      if (p < .5) fsh.dived = false;
    } else fsh.alpha = 0;
    swimA.timeScale = 1.0;
    fm.update(fsh.alpha > 0 ? dt : 0);
    // secondary motion on top of the official swim: jaw breathing, pectoral fin flutter, gentle roll and heave
    const tt = performance.now() / 1000;
    if (bones.Jaw) bones.Jaw.quaternion.copy(rest.Jaw).multiply(tmpQ.setFromEuler(tmpE.set(0, 0, MathUtils.degToRad(5) * (.5 + .5 * Math.sin(tt * TAU / 1.7)))));
    for (const [n, s] of [['fin_Right', 1], ['fin_Left', -1]]) if (bones[n]) bones[n].quaternion.copy(rest[n]).multiply(tmpQ.setFromEuler(tmpE.set(s * MathUtils.degToRad(12) * Math.sin(tt * TAU * 2.1 + s), 0, 0)));
    // tail-beat spray: every half cycle of the swim, where the tail is
    const sp = (swimA.time / swimA.getClip().duration) * 2, beat = Math.floor(sp);
    if (fsh.alpha > .6 && beat !== fsh.lastBeat) { fsh.lastBeat = beat; const tx = fsh.x - fsh.dir * FISH_PX * .45; if (tx > 250 && tx < 720) splash(tx, o.fishY + 2, 4, 70); }
    for (const e of fx) { e.t += dt; if (e.k === 'd') { e.vy += 420 * dt; e.x += e.vx * dt; e.y += e.vy * dt; } }
    for (let i = fx.length - 1; i >= 0; i--) if (fx[i].t > fx[i].life) fx.splice(i, 1);
  }

  function sizeFor(w, h) {
    const k = Math.min(o.pxPerLogical(), o.quality > 1 ? 2 : 1.25);
    const W = Math.round(w * k), H = Math.round(h * k);
    if (canvas.width < W || canvas.height < H) r.setSize(Math.max(canvas.width, W), Math.max(canvas.height, H), false);
    return { W, H };
  }
  function render(scene, cam, w, h) {
    const { W, H } = sizeFor(w, h);
    r.setViewport(0, canvas.height - H, W, H); r.setScissor(0, canvas.height - H, W, H); r.setScissorTest(true);
    r.clear(); r.render(scene, cam);
    return { sx: 0, sy: 0, W, H };
  }
  // the girl: an orthographic camera tilted 6 degrees down, centred on her; the box is drawn with her feet on the ledge
  function drawGirl(ctx) {
    const fy = o.ledgeY(g.x), hw = GW / 2 / PXM, top = (GHt - 40) / PXM;
    camG.left = -hw; camG.right = hw; camG.top = top; camG.bottom = -40 / PXM; camG.updateProjectionMatrix();
    const el = MathUtils.degToRad(6);
    camG.position.set(0, Math.sin(el) * 8, Math.cos(el) * 8); camG.lookAt(0, 0, 0);
    // keep the feet at the box's anchor: the camera's look-at point is her ground point
    const s = render(gs, camG, GW, GHt);
    ctx.drawImage(canvas, s.sx, s.sy, s.W, s.H, g.x - GW / 2, fy - (GHt - 40), GW, GHt);
  }
  // the tarpon seen from ~55 degrees above (the rapids are looked down on), drawn into the game's water layer
  function drawFish(lctx, ox, oy) {
    if (fsh.alpha <= 0) return false;
    const hw = FW / 2 / FPXM, hh = FH / 2 / FPXM;
    camF.left = -hw; camF.right = hw; camF.top = hh; camF.bottom = -hh; camF.updateProjectionMatrix();
    const el = MathUtils.degToRad(55); camF.position.set(0, Math.sin(el) * 8, Math.cos(el) * 8); camF.lookAt(0, 0, 0);
    fish.rotation.set(0, fsh.dir > 0 ? 0 : Math.PI, 0);
    const pitch = fsh.st === 0 ? (1 - Math.min(1, fsh.t / .5)) * .18 : fsh.st === 2 && fsh.depth < -.01 ? -.22 : 0;   // nose up as it surfaces, down as it dives
    fish.rotateZ(pitch);
    fish.position.set(.72 * fsh.dir, fsh.depth + Math.sin(performance.now() / 380) * .012, 0);
    fish.rotation.x += Math.sin(performance.now() / 520) * .05;   // a little roll
    const s = render(fsn, camF, FW, FH);
    lctx.globalAlpha = fsh.alpha;
    lctx.drawImage(canvas, s.sx, s.sy, s.W, s.H, fsh.x - FW / 2 - ox, o.fishY - FH / 2 - oy, FW, FH);
    lctx.globalAlpha = 1;
    return true;
  }
  function drawFx(ctx) {
    for (const e of fx) {
      const a = 1 - e.t / e.life;
      if (e.k === 'd') { ctx.fillStyle = `rgba(240,252,255,${.85 * a})`; ctx.beginPath(); ctx.arc(e.x, e.y, e.r, 0, TAU); ctx.fill(); }
      else { const rr = e.r0 + (e.r1 - e.r0) * ease(e.t / e.life); ctx.strokeStyle = `rgba(235,250,255,${.55 * a})`; ctx.lineWidth = 2.2 * a + .6; ctx.beginPath(); ctx.ellipse(e.x, e.y, rr, rr * .3, 0, 0, TAU); ctx.stroke(); }
    }
  }
  return { update, drawGirl, drawFish, drawFx, state: () => ({ girl: { ...g }, fish: { ...fsh } }),
    dispose() { r.dispose(); r.forceContextLoss(); } };
}
