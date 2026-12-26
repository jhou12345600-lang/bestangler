// BestAngler 登入首頁 V4「晨光・巨魚之約」即時場景。
// 一個 SceneDirector 管：時鐘、女孩動作（IDLE → NOTICE → REACT → SETTLE）、大海鰱事件（水下接近 → 上浮 → 出水 → 弧形飛躍 → 入水 → 游離）、
// 水面（反射、漣漪、水下輪廓）、水花粒子、畫質分級、靜態海報算圖、銷毀。
// 畫在自己的 <canvas>（放在遊戲畫布後面），遊戲的 2D 畫布只畫標誌與文字，HTML 面板放最上層。
import {
  WebGLRenderer, Scene, OrthographicCamera, PerspectiveCamera, DirectionalLight, HemisphereLight, AnimationMixer, LoopRepeat,
  Mesh, PlaneGeometry, MeshBasicMaterial, ShadowMaterial, ShaderMaterial, PMREMGenerator, Texture, CanvasTexture, EquirectangularReflectionMapping,
  SRGBColorSpace, ACESFilmicToneMapping, PCFSoftShadowMap, Vector2, Vector3, Vector4, Quaternion, Euler, Matrix4, Plane, Raycaster, MathUtils,
  SkinnedMesh, BufferGeometry, BufferAttribute, Points, AdditiveBlending, NormalBlending, DoubleSide, AnimationUtils, Color, LinearFilter
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const LOOP = 14;                 // seconds; the whole performance
const G = 9.8;

// ---------------- the timeline (design targets from the V4 brief; all events on one clock) ----------------
const TL = { passA: 1.0, rise: 3.0, notice: 3.35, breach: 4.5, settle: 6.5, away: 8.2 };
const V0 = new Vector3(-0.85, 5.1, 0.25);         // launch velocity (m/s): about a 1.3 m leap, ~1.04 s in the air
const AIR = 2 * V0.y / G;

export async function create(o) {
  // o: { canvas, girl, fish (urls), bg: HTMLImageElement, bgHz: horizon row of bg (0..1), rock: HTMLImageElement,
  //      tier: 'high'|'standard'|'low', onLost(), seed }
  // The canvas covers the whole window. resize() takes the visible rectangle in the stage's logical px (it may reach
  // past the 0..LW x 0..LH page on every side: safe areas, tall phones, wide screens); the camera is built for the page
  // and widened with a view offset, so the composition stays put and the extra space simply shows more of the world.
  const canvas = o.canvas;
  const r = new WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'default', preserveDrawingBuffer: !!o.still });
  r.outputColorSpace = SRGBColorSpace; r.toneMapping = ACESFilmicToneMapping; r.toneMappingExposure = 1.05;
  r.autoClear = false; r.localClippingEnabled = true; r.shadowMap.type = PCFSoftShadowMap;
  let lost = false, disposed = false;
  const onLostEv = e => { e.preventDefault(); lost = true; if (!disposed && o.onLost) o.onLost(); };
  canvas.addEventListener('webglcontextlost', onLostEv, false);

  const loader = new GLTFLoader();
  const [GL, FL] = await Promise.all([loader.loadAsync(o.girl), loader.loadAsync(o.fish)]);
  const texOf = (img, srgb = true) => { const t = img instanceof HTMLCanvasElement ? new CanvasTexture(img) : new Texture(img); if (srgb) t.colorSpace = SRGBColorSpace; t.minFilter = LinearFilter; t.generateMipmaps = false; t.needsUpdate = true; return t; };
  const zen = img => { try { const c = document.createElement('canvas'); c.width = 8; c.height = 4; const g = c.getContext('2d'); g.drawImage(img, 0, 0, img.width, img.height * .08, 0, 0, 8, 4);
    const d = g.getImageData(0, 0, 8, 4).data; let r = 0, gg = 0, b = 0; for (let i = 0; i < d.length; i += 4) { r += d[i]; gg += d[i + 1]; b += d[i + 2]; } const n = d.length / 4;
    return new Color().setRGB(r / n / 255, gg / n / 255, b / n / 255, SRGBColorSpace); } catch (e) { return new Color(.55, .6, .65); } };
  let bgTex = texOf(o.bg); const rockTex = texOf(o.rock);
  // environment light from the backdrop itself (sky and far shore colour the skin, the leather and the scales):
  // sky above the equator, lake colour below it
  const envCanvas = (img, hz) => { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d');
    const hy = Math.max(1, Math.round(img.height * hz)); g.drawImage(img, 0, 0, img.width, hy, 0, 0, 256, 64);
    g.drawImage(img, 0, img.height - 2, img.width, 2, 0, 64, 256, 64); return c; };
  const pm = new PMREMGenerator(r);
  const envSrc = texOf(envCanvas(o.bg, o.bgHz || .5)); envSrc.mapping = EquirectangularReflectionMapping;
  let env = pm.fromEquirectangular(envSrc).texture; envSrc.dispose();

  // ---------------- 2D layers (stage logical px; y down) ----------------
  const ortho = new OrthographicCamera(0, 1, 0, -1, -10, 10);
  const bgScene = new Scene(), rockScene = new Scene();
  const quad = (tex, scene, z = 0) => { const m = new Mesh(new PlaneGeometry(1, 1), new MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })); m.position.z = z; scene.add(m); return m; };
  const bgQ = quad(bgTex, bgScene, 0);
  const rockQ = quad(rockTex, rockScene, 0);
  const place = (m, x, y, w, h) => { m.position.x = x + w / 2; m.position.y = -(y + h / 2); m.scale.set(w, h, 1); };

  // ---------------- 3D world: water at y = 0; the girl stands on the rock top at y = R ----------------
  const R = 0.35;
  const cam = new PerspectiveCamera(40, 1, .05, 3000);
  const main = new Scene(); main.environment = env;
  const girlScene = new Scene(); girlScene.environment = env;
  const sun = new Vector3(-0.42, 0.62, -0.66).normalize();       // morning sun: high, front-left, behind the subjects (as in the backdrop)
  const mkLights = (scene, shadow) => {
    const d = new DirectionalLight(0xffe3bd, 2.2); d.position.copy(sun).multiplyScalar(10); scene.add(d); scene.add(d.target);
    const f = new DirectionalLight(0xcfe0ff, .9); f.position.set(.8, .9, 1.6); scene.add(f);          // sky fill from the viewer's side
    scene.add(new HemisphereLight(0xd6e6ff, 0x47605a, .85));                                            // bounce from the lake
    if (shadow) { d.castShadow = true; d.shadow.mapSize.set(1024, 1024); d.shadow.bias = -.0006; d.shadow.radius = 5; Object.assign(d.shadow.camera, { left: -1.4, right: 1.4, top: 2.2, bottom: -1, near: .5, far: 30 }); }
    return d;
  };
  const fishSun = mkLights(main, false), girlSun = mkLights(girlScene, true);

  // ---- girl
  const girl = GL.scene; girlScene.add(girl);
  girl.traverse(c => { if (c.isMesh) { c.castShadow = true; c.frustumCulled = false; c.material.envMapIntensity = .7; if (c.material.name === 'girl1_eye') c.material.roughness = .35; } });
  const shadowCatch = new Mesh(new PlaneGeometry(2.4, 2.4), new ShadowMaterial({ opacity: .32 })); shadowCatch.rotation.x = -Math.PI / 2; shadowCatch.receiveShadow = true; girlScene.add(shadowCatch);
  // soft contact shadow under her feet (always; the real shadow map adds the cast shadow on the high tier)
  const blobTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
    const gr = g.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, 'rgba(0,0,0,.55)'); gr.addColorStop(.55, 'rgba(0,0,0,.22)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return new CanvasTexture(c); })();
  const blob = new Mesh(new PlaneGeometry(.62, .3), new MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, toneMapped: false }));
  blob.rotation.x = -Math.PI / 2; blob.renderOrder = -1; girlScene.add(blob);
  girlSun.target = girl;
  const gm = new AnimationMixer(girl);
  const clip = n => GL.animations.find(a => a.name === n);
  const base = clip('base');
  const add = n => { const c = AnimationUtils.makeClipAdditive(clip(n).clone(), 0, base, 24); const a = gm.clipAction(c); a.setLoop(LoopRepeat); a.play(); a.weight = 0; return a; };
  const idleA = gm.clipAction(clip('idle')); idleA.setLoop(LoopRepeat); idleA.play();
  const lookLo = add('lookH_low'), lookHi = add('lookH_high'), lookB = add('lookB'), leanA = add('lean');
  const GIRL_YAW = MathUtils.degToRad(38);        // natural 3/4: her face is seen at ~35-40 deg in idle, turned towards the lake on the right

  // ---- tarpon: three meshes on ONE skeleton: above water, under water (tinted, seen through the surface), reflection
  const fish = FL.scene; main.add(fish);
  const fm = new AnimationMixer(fish); const swim = fm.clipAction(FL.animations[0]); swim.setLoop(LoopRepeat); swim.play();
  let fishMesh = null; fish.traverse(c => { if (c.isSkinnedMesh) fishMesh = c; });
  const bones = {}; fish.traverse(c => { if (c.isBone) bones[c.name] = c; });
  const restQ = {}; for (const n of ['Jaw', 'fin_Right', 'fin_Left']) if (bones[n]) restQ[n] = bones[n].quaternion.clone();
  const above = new Plane(new Vector3(0, 1, 0), 0), below = new Plane(new Vector3(0, -1, 0), 0);
  const fishMat = fishMesh.material; fishMat.clippingPlanes = [above]; fishMat.envMapIntensity = 1.0; fishMat.roughness = .38; fishMat.metalness = .35;
  fishMesh.frustumCulled = false; fishMesh.renderOrder = 4;
  // twins share the skeleton; they get world-space skinning (bindMatrixInverse = identity) and their own matrixWorld (identity / mirror)
  const twin = (mat, order) => {
    const m = new SkinnedMesh(fishMesh.geometry, mat); m.bind(fishMesh.skeleton, fishMesh.bindMatrix); m.bindMode = 'detached';
    m.bindMatrixInverse.identity(); m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; m.updateMatrixWorld = () => {};
    m.frustumCulled = false; m.renderOrder = order; main.add(m); return m; };
  const underMat = fishMat.clone(); underMat.clippingPlanes = [below]; underMat.color = new Color(.26, .4, .42); underMat.transparent = true; underMat.depthWrite = false; underMat.envMapIntensity = .3;
  const reflMat = fishMat.clone(); reflMat.clippingPlanes = [below]; reflMat.side = DoubleSide; reflMat.transparent = true; reflMat.opacity = .34; reflMat.depthWrite = false;
  const fishUnder = twin(underMat, 1), fishRefl = twin(reflMat, 1);
  const MIRROR = new Matrix4().makeScale(1, -1, 1);

  // ---- water: one big plane; reflection = the backdrop mirrored about the horizon, rippled; Fresnel; sun glitter; event ripples
  const NR = 8;
  const ripples = Array.from({ length: NR }, () => new Vector4(0, 0, -99, 0));
  const water = new Mesh(new PlaneGeometry(4000, 4000, 1, 1), new ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { tBg: { value: bgTex }, uBg: { value: new Vector4() }, uBgY: { value: new Vector2() }, uView: { value: new Vector4(0, 0, 720, 1280) }, uHz: { value: 0 }, uTime: { value: 0 },
      uRip: { value: ripples }, uSun: { value: sun }, uCam: { value: new Vector3() }, uDeep: { value: new Color(.05, .135, .15) }, uZenith: { value: new Color(.55, .6, .65) }, uDetail: { value: 1 } },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `
      uniform sampler2D tBg; uniform vec4 uBg; uniform vec2 uBgY; uniform vec4 uView; uniform float uHz, uTime, uDetail; uniform vec4 uRip[${NR}];
      uniform vec3 uSun, uCam, uDeep, uZenith; varying vec3 vW;
      float h2(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
      float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x), mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x), f.y); }
      float hgt(vec2 p){
        float h = .5*vn(p*1.6 + vec2(uTime*.18, uTime*.07)) + .25*vn(p*3.7 - vec2(uTime*.11, -uTime*.23)) + .12*uDetail*vn(p*8.3 + uTime*.3);
        for (int i=0;i<${NR};i++){ vec4 R = uRip[i]; float age = uTime - R.z; if (age < 0. || age > 4.) continue;
          float d = length(p - R.xy), fr = .9*age + .05; float env = exp(-pow((d - fr)/(.18 + .35*age), 2.)) * exp(-age*1.1) * R.w;
          h += env * sin(16.*(d - fr)); }
        return h; }
      void main(){
        vec2 p = vW.xz; float e = .06;
        float h0 = hgt(p); vec3 n = normalize(vec3(-(hgt(p+vec2(e,0.))-h0)/e*.06, 1., -(hgt(p+vec2(0.,e))-h0)/e*.06));
        vec3 v = normalize(uCam - vW); float cosT = clamp(dot(v, n), 0., 1.);
        float F = .02 + .98*pow(1.-cosT, 5.);
        // screen position (stage logical px, y down), mirrored about the horizon for the reflection
        vec2 s = vec2(uView.x + gl_FragCoord.x / uBg.z, uView.y + uView.w - gl_FragCoord.y / uBg.z);    // uBg.z = device px per logical px
        float dist = length(uCam - vW);
        vec2 rs = vec2(s.x, uHz - (s.y - uHz));
        rs += n.xz * vec2(60., 90.) * clamp(8./dist, .15, 1.);
        vec2 uv = vec2((rs.x - uBg.x) / uBg.y, clamp((rs.y - uBgY.x) / uBgY.y, 0., (uHz - 3. - uBgY.x) / uBgY.y));
        vec3 refl = texture2D(tBg, vec2(clamp(uv.x, 0., 1.), 1. - uv.y)).rgb;    // sRGB texture: the GPU decodes it to linear
        refl = mix(refl, uZenith, clamp(-(rs.y - uBgY.x) / 260., 0., 1.));      // mirrored ray beyond the top of the painting: open sky
        refl *= .78;                                                             // water absorbs part of the reflected light
        vec3 deep = uDeep * (.85 + .3*vn(p*.35));
        vec3 col = mix(deep, refl, clamp(F * 1.05 + .04, 0., 1.));
        vec3 hv = normalize(uSun + v); float sp = pow(max(dot(n, hv), 0.), 240.);
        col += vec3(1., .9, .72) * sp * 3.2;                           // sun glitter
        float a = mix(.6, .93, clamp(F*1.4, 0., 1.));
        gl_FragColor = vec4(col, a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  water.rotation.x = -Math.PI / 2; water.renderOrder = 2; main.add(water); water.material.uniforms.uZenith.value = zen(o.bg);

  // ---- splash: droplets + mist (world space, gravity), pooled
  const NP = 260;
  const pPos = new Float32Array(NP * 3), pVel = new Float32Array(NP * 3), pLife = new Float32Array(NP), pAge = new Float32Array(NP).fill(9), pSize = new Float32Array(NP), pKind = new Float32Array(NP);
  const pGeo = new BufferGeometry(); pGeo.setAttribute('position', new BufferAttribute(pPos, 3)); pGeo.setAttribute('aAge', new BufferAttribute(pAge, 1));
  pGeo.setAttribute('aLife', new BufferAttribute(pLife, 1)); pGeo.setAttribute('aSize', new BufferAttribute(pSize, 1)); pGeo.setAttribute('aKind', new BufferAttribute(pKind, 1));
  const pMat = new ShaderMaterial({ transparent: true, depthWrite: false, blending: NormalBlending, uniforms: { uScale: { value: 600 } },
    vertexShader: `attribute float aAge, aLife, aSize, aKind; uniform float uScale; varying float vA; varying float vK;
      void main(){ vec4 mv = modelViewMatrix * vec4(position,1.); gl_Position = projectionMatrix * mv; float t = aAge / max(aLife, .001);
        vA = aAge < aLife ? (1. - t) : 0.; vK = aKind; gl_PointSize = aSize * (aKind > .5 ? (1. + 1.8*t) : 1.) * uScale / -mv.z; }`,
    fragmentShader: `varying float vA; varying float vK; void main(){ vec2 c = gl_PointCoord - .5; float d = length(c); if (vA <= 0. || d > .5) discard;
      float a = vK > .5 ? smoothstep(.5, .0, d) * .35 : smoothstep(.5, .32, d) * .9; vec3 col = vec3(.93, .97, 1.) * (vK > .5 ? .95 : 1.05);
      gl_FragColor = vec4(col, a * vA); }` });
  const parts = new Points(pGeo, pMat); parts.frustumCulled = false; parts.renderOrder = 5; main.add(parts);
  let pNext = 0, partBudget = 1;
  const rnd = (() => { let s = (o.seed || 7) >>> 0; return () => ((s = Math.imul(s ^ (s >>> 15), 2246822507) ^ Math.imul(s ^ (s >>> 13), 3266489909)) >>> 0) / 4294967296; })();
  function burst(x, z, n, power, mist) {
    n = Math.round(n * partBudget);
    for (let i = 0; i < n; i++) {
      const k = pNext = (pNext + 1) % NP, a = rnd() * TAU, sp = (.35 + rnd() * .9) * power, up = (1.2 + rnd() * 2.4) * power;
      pPos[k * 3] = x + Math.cos(a) * .12; pPos[k * 3 + 1] = .02; pPos[k * 3 + 2] = z + Math.sin(a) * .12;
      pVel[k * 3] = Math.cos(a) * sp; pVel[k * 3 + 1] = up; pVel[k * 3 + 2] = Math.sin(a) * sp * .7;
      pAge[k] = 0; pLife[k] = .6 + rnd() * .5; pSize[k] = .035 + rnd() * .05; pKind[k] = 0;
    }
    for (let i = 0; i < Math.round(mist * partBudget); i++) {
      const k = pNext = (pNext + 1) % NP;
      pPos[k * 3] = x + (rnd() - .5) * .5; pPos[k * 3 + 1] = .08 + rnd() * .25; pPos[k * 3 + 2] = z + (rnd() - .5) * .3;
      pVel[k * 3] = (rnd() - .5) * .5; pVel[k * 3 + 1] = .3 + rnd() * .4; pVel[k * 3 + 2] = (rnd() - .5) * .3;
      pAge[k] = 0; pLife[k] = .9 + rnd() * .5; pSize[k] = .28 + rnd() * .25; pKind[k] = 1;
    }
  }
  let ripI = 0;
  const ripple = (x, z, amp, delay = 0) => { ripples[ripI].set(x, z, water.material.uniforms.uTime.value + delay, amp); ripI = (ripI + 1) % NR; };   // in the water's clock

  // ---------------- layout: camera from the composition targets ----------------
  let L = null, stageW = 720, stageH = 1280, kpx = 1, V = { x: 0, y: 0, w: 720, h: 1280 };
  const ray = new Raycaster(), ndc = new Vector2();
  const toStage = p => [V.x + (p.x + 1) / 2 * V.w, V.y + (1 - p.y) / 2 * V.h];   // NDC -> stage logical px
  const onPlane = (sx, sy, y) => {            // stage logical px -> world point on the plane y
    ndc.set((sx - V.x) / V.w * 2 - 1, -((sy - V.y) / V.h * 2 - 1)); ray.setFromCamera(ndc, cam);
    const t = (y - ray.ray.origin.y) / ray.ray.direction.y; return ray.ray.origin.clone().addScaledVector(ray.ray.direction, t);
  };
  let B = new Vector3(), girlPos = new Vector3();
  function setLayout(lay, bgImg) {
    L = lay;
    if (bgImg && bgImg !== o.bg) { o.bg = bgImg; bgTex.dispose(); bgTex = texOf(bgImg); bgQ.material.map = bgTex; water.material.uniforms.tBg.value = bgTex; water.material.uniforms.uZenith.value = zen(bgImg); }
  }
  function resize(cssW, cssH, LW, LH, pr, view) {
    stageW = LW; stageH = LH; V = view || { x: 0, y: 0, w: LW, h: LH }; kpx = cssW * pr / V.w;
    r.setPixelRatio(1); r.setSize(Math.round(cssW * pr), Math.round(cssH * pr), false);
    canvas.style.width = cssW + 'px'; canvas.style.height = cssH + 'px';
    ortho.left = V.x; ortho.right = V.x + V.w; ortho.top = -V.y; ortho.bottom = -(V.y + V.h); ortho.updateProjectionMatrix();
    // camera: focal length f (logical px), horizon line from the backdrop, girl height/feet from the composition
    const f = L.f, hz = L.horizon, gh = L.girlH, [gx, gy] = L.feet;
    cam.fov = MathUtils.radToDeg(2 * Math.atan(LH / 2 / f)); cam.aspect = LW / LH;
    const pitch = Math.atan((LH / 2 - hz) / f);                 // horizon above centre -> looking down
    cam.position.set(0, R + 1.62 * (gy - hz) / gh, 0); cam.rotation.set(-pitch, 0, 0);
    cam.setViewOffset(LW, LH, V.x, V.y, V.w, V.h); cam.updateMatrixWorld(true);       // the page's camera, widened to the visible rectangle
    girlPos = onPlane(gx, gy, R); girl.position.copy(girlPos); girl.rotation.y = GIRL_YAW;
    shadowCatch.position.set(girlPos.x, R + .002, girlPos.z); blob.position.set(girlPos.x + .02, R + .003, girlPos.z + .02);
    girlSun.position.copy(girlPos).addScaledVector(sun, 10); girlSun.target.updateMatrixWorld();
    B = onPlane(L.breach[0], L.breach[1], 0);
    // 2D layers: the backdrop quad covers the whole view; outside its picture the texture's edge pixels continue (lake below)
    place(bgQ, V.x, V.y, V.w, V.h);
    const [bx, by, bw, bh] = L.bg; bgTex.repeat.set(V.w / bw, V.h / bh); bgTex.offset.set((V.x - bx) / bw, (by + bh - V.y - V.h) / bh);
    place(rockQ, L.rock[0], L.rock[1], L.rock[2], L.rock[3]);
    const U = water.material.uniforms; U.uBg.value.set(L.bg[0], L.bg[2], kpx, 0); U.uBgY.value.set(L.bg[1], L.bg[3]); U.uView.value.set(V.x, V.y, V.w, V.h); U.uHz.value = hz; U.uCam.value.copy(cam.position);
    pMat.uniforms.uScale.value = f * kpx;
  }

  // ---------------- director ----------------
  let t = 0, cycle = 0, calm = false, cycleCalm = false, tier = o.tier || 'high';
  const fired = new Set();
  const fire = (k, fn) => { if (!fired.has(k)) { fired.add(k); fn(); } };
  function setTier(tr) {
    tier = tr; r.shadowMap.enabled = tr === 'high'; girl.traverse(c => { if (c.isMesh) c.castShadow = tr === 'high'; }); shadowCatch.visible = tr === 'high'; blob.material.opacity = tr === 'high' ? .55 : 1;
    partBudget = tr === 'high' ? 1 : tr === 'standard' ? .6 : .35; water.material.uniforms.uDetail.value = tr === 'low' ? 0 : 1;
    r.shadowMap.needsUpdate = true; girlScene.traverse(c => { if (c.material) c.material.needsUpdate = true; });
  }
  setTier(tier);
  // fish pose at time tt (seconds in the loop): position, velocity, visibility, under-water depth
  const H = (p0, v0, p1, v1, u, d) => {             // cubic Hermite, u in [0,1], d = duration (for velocities)
    const u2 = u * u, u3 = u2 * u;
    const a = 2 * u3 - 3 * u2 + 1, b = u3 - 2 * u2 + u, c = -2 * u3 + 3 * u2, e = u3 - u2;
    return new Vector3().addScaledVector(p0, a).addScaledVector(v0, b * d).addScaledVector(p1, c).addScaledVector(v1, e * d);
  };
  function fishAt(tt) {
    const E = B.clone().add(new Vector3(V0.x * AIR, 0, V0.z * AIR));
    const P0 = B.clone().add(new Vector3(2.4, -.45, -1.8)), P1 = B.clone().add(new Vector3(.95, -.2, -.55)), P3 = E.clone().add(new Vector3(-1.3, -.9, -.9));
    const vA = new Vector3(-.75, .05, .45), vB = new Vector3(-.6, .06, .25);
    if (tt < TL.passA || tt > TL.away + .6) return null;
    if (tt < TL.rise) { const u = (tt - TL.passA) / (TL.rise - TL.passA); return { p: H(P0, vA, P1, vB, u, TL.rise - TL.passA), v: vA.clone().lerp(vB, u), air: false }; }
    // rise in two parts: it sinks a little while it gathers speed, then a short burst straight up through the surface (0.35 s)
    const P2 = B.clone().add(new Vector3(.32, -.5, -.12)), v2 = new Vector3(-.9, .9, .3), tB = TL.breach - .35;
    const seg = (q0, w0, q1, w1, a0, a1) => { const d = a1 - a0, u = (tt - a0) / d; const p = H(q0, w0, q1, w1, u, d); const p2 = H(q0, w0, q1, w1, Math.min(1, u + .01), d); return { p, v: p2.sub(p).multiplyScalar(1 / (.01 * d)), air: false }; };
    if (tt < tB) return seg(P1, vB, P2, v2, TL.rise, tB);
    if (tt < TL.breach) return seg(P2, v2, B, V0, tB, TL.breach);
    const ta = tt - TL.breach;
    if (ta < AIR) return { p: B.clone().addScaledVector(V0, ta).add(new Vector3(0, -.5 * G * ta * ta, 0)), v: new Vector3(V0.x, V0.y - G * ta, V0.z), air: true };
    const d = TL.away - (TL.breach + AIR), u = Math.min(1, (tt - TL.breach - AIR) / d);
    const vE = new Vector3(V0.x, -V0.y * .35, V0.z), vEnd = new Vector3(-.4, -.05, -.4);
    const p = H(E, vE, P3, vEnd, u, d), p2 = H(E, vE, P3, vEnd, Math.min(1, u + .01), d);
    return { p, v: p2.sub(p).multiplyScalar(1 / (.01 * d)), air: false, fade: tt > TL.away ? 1 - (tt - TL.away) / .6 : 1 };
  }
  const tq = new Quaternion(), te = new Euler(), look = new Vector3(), up = new Vector3(0, 1, 0), m4 = new Matrix4();
  let lastFish = null;
  function update(dt) {
    if (lost) return;
    dt = Math.min(dt, .1);
    const prev = t; t += dt;
    if (t >= LOOP) { t -= LOOP; cycle++; fired.clear(); cycleCalm = calm; }
    // ---- fish
    const F = cycleCalm ? null : fishAt(t);
    fish.visible = !!F; fishUnder.visible = !!F; fishRefl.visible = !!F && F.air;
    if (F) {
      fish.position.copy(F.p);
      const vh = Math.hypot(F.v.x, F.v.z) || 1e-4;
      const yaw = Math.atan2(-F.v.z, F.v.x), pitch = Math.atan2(F.v.y, vh);       // the model's head is +X
      fish.rotation.set(0, 0, 0); fish.rotateY(yaw); fish.rotateZ(F.air ? pitch : clamp(pitch * .6, -.3, .3));   // under water it levels out (the tail never pokes up)
      fish.rotateX(Math.sin(t * 5.2) * (F.air ? .18 : .06));                      // roll
      swim.timeScale = F.air ? 1.9 : t < TL.breach && t > TL.rise ? 1.55 : 1.0;
      const depth = Math.max(0, -F.p.y);
      underMat.opacity = clamp(.95 - depth * 1.1, 0, .85) * (F.fade ?? 1); underMat.needsUpdate = false;
      fishMat.opacity = 1;
      // pre-breach ripples above the rising fish, then the two contact events (nose through the surface)
      if (t > TL.rise && t < TL.breach) { for (const [k, tt] of [['r1', 3.45], ['r2', 3.85], ['r3', 4.22]]) if (t >= tt) fire(k, () => ripple(F.p.x, F.p.z, .22)); }
      if (t >= TL.breach) fire('breach', () => { burst(B.x, B.z, 46, 1.0, 10); ripple(B.x, B.z, 1); ripple(B.x + .2, B.z + .05, .55, .12); });
      if (t >= TL.breach + .14) fire('tailout', () => burst(B.x + .25, B.z, 14, .55, 3));
      if (t >= TL.breach + AIR) fire('entry', () => { const E = fishAt(TL.breach + AIR - .001).p; burst(E.x, E.z, 40, .9, 9); ripple(E.x, E.z, 1); ripple(E.x - .15, E.z, .5, .15); });
      if (t >= TL.breach + AIR + .12) fire('tailin', () => { const E = fishAt(TL.breach + AIR).p; burst(E.x + .3, E.z, 12, .5, 2); });
    }
    fm.update(F ? dt : 0);
    const tt = performance.now() / 1000;
    if (bones.Jaw) bones.Jaw.quaternion.copy(restQ.Jaw).multiply(tq.setFromEuler(te.set(0, 0, MathUtils.degToRad(3) * (.5 + .5 * Math.sin(tt * TAU / 1.8)))));
    for (const [n, s] of [['fin_Right', 1], ['fin_Left', -1]]) if (bones[n]) bones[n].quaternion.copy(restQ[n]).multiply(tq.setFromEuler(te.set(s * MathUtils.degToRad(9) * Math.sin(tt * TAU * 1.6 + s), 0, 0)));
    fish.updateMatrixWorld(true);
    if (F) { fishUnder.matrixWorld.identity(); fishRefl.matrixWorld.copy(MIRROR); }
    lastFish = F;
    // ---- particles
    for (let k = 0; k < NP; k++) {
      if (pAge[k] >= pLife[k]) continue;
      pAge[k] += dt;
      if (pKind[k] < .5) { pVel[k * 3 + 1] -= G * dt; } else { pVel[k * 3 + 1] *= .97; }
      pPos[k * 3] += pVel[k * 3] * dt; pPos[k * 3 + 1] += pVel[k * 3 + 1] * dt; pPos[k * 3 + 2] += pVel[k * 3 + 2] * dt;
      if (pKind[k] < .5 && pPos[k * 3 + 1] < 0) pAge[k] = pLife[k];           // fell back into the lake
    }
    pGeo.attributes.position.needsUpdate = true; pGeo.attributes.aAge.needsUpdate = true; pGeo.attributes.aLife.needsUpdate = true; pGeo.attributes.aSize.needsUpdate = true; pGeo.attributes.aKind.needsUpdate = true;
    water.material.uniforms.uTime.value += dt;
    // shift ripple times into the water's own clock
    // ---- girl: NOTICE (head first, body after), REACT (lean), SETTLE
    const w = (a, b) => ease((t - a) / (b - a));
    let wh = 0, wb = 0, wl = 0;
    if (!cycleCalm) {
      wh = t < TL.settle ? w(TL.notice, TL.notice + .35) : 1 - w(TL.settle, TL.settle + 1.2);
      wb = t < TL.settle - .2 ? w(TL.notice + .12, TL.notice + .75) : 1 - w(TL.settle - .2, TL.settle + 1.3);
      wl = t < TL.breach + AIR ? w(TL.breach + .08, TL.breach + .45) : 1 - w(TL.breach + AIR, TL.breach + AIR + .8);
    }
    const hi = F && F.air ? clamp(F.p.y / 1.2, 0, 1) : 0;
    lookLo.weight = wh * (1 - hi); lookHi.weight = wh * hi; lookB.weight = wb; leanA.weight = wl * .9;
    gm.update(dt);
  }

  function render() {
    if (lost || !L) return;
    r.setScissorTest(false); r.clear();
    r.render(bgScene, ortho);
    r.clearDepth(); r.render(main, cam);
    r.clearDepth(); r.render(rockScene, ortho);
    r.clearDepth(); r.render(girlScene, cam);
    // three always asks the browser for an alpha canvas; translucent water/mist fragments would leave see-through pixels.
    // force the final alpha to 1 (colours untouched) so the stage never shows through the scene
    const gl = r.getContext(); gl.colorMask(false, false, false, true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.colorMask(true, true, true, true);
  }
  // still image for the static poster (girl in idle, calm lake)
  function still(at = .5) { const c = calm; calm = true; cycleCalm = true; t = at; gm.setTime(at); update(0); render(); calm = c; return canvas; }
  return {
    setLayout, resize, setTier, render, still,
    frame(dt) { update(dt); render(); },
    setCalm(v) { calm = v; if (v && !fish.visible) cycleCalm = true; },
    // jump to a moment (tests, posters): events before it count as done, so nothing fires late
    seek(tt) { t = clamp(tt, 0, LOOP - .001); fired.clear(); cycleCalm = calm;
      const at = { r1: 3.45, r2: 3.85, r3: 4.22, breach: TL.breach, tailout: TL.breach + .14, entry: TL.breach + AIR, tailin: TL.breach + AIR + .12 };
      for (const k in at) if (t > at[k] + .02) fired.add(k); gm.setTime(t); },
    state: () => ({ t, cycle, tier, calm: cycleCalm, fish: lastFish ? { x: +lastFish.p.x.toFixed(3), y: +lastFish.p.y.toFixed(3), z: +lastFish.p.z.toFixed(3), air: lastFish.air } : null,
      looks: [lookLo.weight, lookHi.weight, lookB.weight, leanA.weight].map(v => +v.toFixed(3)), girl: girlPos.toArray().map(v => +v.toFixed(3)), breach: B.toArray().map(v => +v.toFixed(3)),
      particles: Array.from(pAge).filter((a, i) => a < pLife[i]).length }),
    project(v) { return toStage(v.clone().project(cam)); },
    // screen box (stage logical px) of the fish at loop time tt, from its head and tail points (tests: overlap with logo / UI)
    fishBoxAt(tt) { const F = fishAt(tt); if (!F) return null; const d = F.v.clone().normalize(), pts = [.2, -.3, -.8, -1.35].map(k => F.p.clone().addScaledVector(d, k)).concat([F.p.clone().add(new Vector3(0, .25, 0))]);
      const up = pts.filter(q => q.y >= 0); if (!up.length) return null;      // only what is above the water can cross the UI
      const s = up.map(q => toStage(q.project(cam))); const xs = s.map(a => a[0]), ys = s.map(a => a[1]);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; },
    timeline: () => ({ ...TL, air: AIR, loop: LOOP }),
    get lost() { return lost; },
    dispose() {
      disposed = true; canvas.removeEventListener('webglcontextlost', onLostEv);
      r.dispose(); bgTex.dispose(); rockTex.dispose(); blobTex.dispose(); env.dispose(); pm.dispose();
      for (const s of [main, girlScene, bgScene, rockScene]) s.traverse(c => { if (c.geometry) c.geometry.dispose(); if (c.material) { const m = c.material; (Array.isArray(m) ? m : [m]).forEach(x => { for (const k in x) if (x[k] && x[k].isTexture) x[k].dispose(); x.dispose(); }); } });
      try { r.forceContextLoss(); } catch (e) {}
    },
  };
}
