# stage 2: warp each reference face onto the 3D head's front view (MediaPipe landmarks, piecewise affine), fix a winking eye,
# feather the edge and match the edge colour to the model's own skin -> warp_<cid>.png (RGBA, alpha = blend weight)
import sys, json, numpy as np, cv2
from scipy.spatial import Delaunay
L = json.load(open('../lm.json')); L.update(json.load(open('lm_card.json')))
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
R_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]       # subject's right eye (viewer's left)
L_EYE = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
R_BROW = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]; L_BROW = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]

def ring(p, c, k):  # points pushed out from the centre (extrapolation ring beyond the oval)
    return c + (p - c) * k

def warp(cid, opts):
    src = np.array(L[f'ref_{cid}.png'], np.float32); dst = np.array(L[f'front_{cid}.png'], np.float32)
    ref = cv2.imread(f'ref_{cid}.png'); alb = cv2.imread(f'../front_{cid}_alb.png', cv2.IMREAD_UNCHANGED)
    H, W = alb.shape[:2]
    if opts.get('eyeScale'):   # anime eyes are bigger than the 3D eye sockets: paint them bigger (eyes + brows scaled about each eye's centre)
        dst = dst.copy(); k = opts['eyeScale']
        for eye, brow in ((R_EYE, R_BROW), (L_EYE, L_BROW)):
            c = dst[eye].mean(0); idx = eye + brow
            # also the ring of points round the eye socket, so the triangles stay valid
            near = [j for j in range(len(dst)) if np.linalg.norm(dst[j] - c) < np.linalg.norm(dst[eye[0]] - dst[eye[8]]) * .9 and j not in idx]
            dst[idx] = c + (dst[idx] - c) * k; dst[near] = c + (dst[near] - c) * (1 + (k - 1) * .6)
    cs, cd = src[OVAL].mean(0), dst[OVAL].mean(0)
    S = np.vstack([src, ring(src[OVAL], cs, 1.18), ring(src[OVAL], cs, 1.4)]); D = np.vstack([dst, ring(dst[OVAL], cd, 1.18), ring(dst[OVAL], cd, 1.4)])
    tri = Delaunay(D).simplices
    out = np.zeros((H, W, 3), np.float32); cov = np.zeros((H, W), np.float32)
    for t in tri:
        s, d = S[t], D[t]
        x, y, w, h = cv2.boundingRect(d.astype(np.float32))
        if w <= 0 or h <= 0: continue
        M = cv2.getAffineTransform(s.astype(np.float32), (d - [x, y]).astype(np.float32))
        patch = cv2.warpAffine(ref, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT101)
        m = np.zeros((h, w), np.float32); cv2.fillConvexPoly(m, np.int32(np.round(d - [x, y])), 1.0, cv2.LINE_AA)
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0: continue
        pm = m[y0 - y:y1 - y, x0 - x:x1 - x]; pp = patch[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - pm[..., None]) + pp * pm[..., None]; cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], pm)
    # a winking / closed eye in the art: use the open one, mirrored about the face's centre line (the 3D eyes are open)
    def openness(e): p = src[e]; return (np.linalg.norm(src[159 if e is R_EYE else 386] - src[145 if e is R_EYE else 374])) / (np.linalg.norm(src[e[0]] - src[e[8]]) + 1e-6)
    oR, oL = openness(R_EYE), openness(L_EYE)
    if opts.get('wink'): oR, oL = (0, 1) if opts['wink'] == 'R' else (1, 0)
    if min(oR, oL) < .55 * max(oR, oL):
        closed, opened = (R_EYE + R_BROW, L_EYE + L_BROW) if oR < oL else (L_EYE + L_BROW, R_EYE + R_BROW)
        mx = (dst[33][0] + dst[263][0]) / 2 + (dst[133][0] + dst[362][0]) / 2; mx /= 2
        flip = cv2.flip(out, 1); shift = int(round(2 * mx - (W - 1)))
        Mf = np.float32([[1, 0, shift], [0, 1, 0]]); flip = cv2.warpAffine(flip, Mf, (W, H), borderMode=cv2.BORDER_REFLECT101)
        em = np.zeros((H, W), np.float32); hull = cv2.convexHull(np.int32(dst[closed])); cv2.fillConvexPoly(em, hull, 1.0)
        em = cv2.dilate(em, np.ones((25, 25), np.uint8)); em = cv2.GaussianBlur(em, (0, 0), 9)
        out = out * (1 - em[..., None]) + flip * em[..., None]
        print(cid, 'wink fixed', 'right' if oR < oL else 'left', round(oR, 2), round(oL, 2))
    # a face turned away in the art: its far half is squeezed (smeared when stretched to a front view); take it from the near half, mirrored
    mxl = ((dst[33][0] + dst[263][0]) / 2 + (dst[133][0] + dst[362][0]) / 2) / 2
    nearR = abs(src[1][0] - src[234][0]); nearL = abs(src[454][0] - src[1][0])   # 234: subject's right cheek (viewer's left), 454: subject's left
    turn = (nearL - nearR) / max(nearL, nearR)
    if abs(turn) > opts.get('symAt', .18) and opts.get('sym', True):
        flip = cv2.warpAffine(cv2.flip(out, 1), np.float32([[1, 0, int(round(2 * mxl - (W - 1)))], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT101)
        half = abs(dst[454][0] - dst[234][0]) / 2; xs = np.arange(W, dtype=np.float32)
        side = -1 if nearR < nearL else 1          # far side on screen: -1 = viewer's left
        t = np.clip(((xs - mxl) * side - half * opts.get('symFrom', .18)) / (half * .3), 0, 1); t = t * t * (3 - 2 * t)
        # keep the eyes and mouth of the far side if asked (only cheeks / temple / jaw)
        wsym = np.tile(t[None, :], (H, 1)) * opts.get('symAmt', 1.0)
        out = out * (1 - wsym[..., None]) + flip * wsym[..., None]
        print(cid, 'far side mirrored', 'viewer-left' if side < 0 else 'viewer-right', round(turn, 2))
    # blend mask: the face oval (and a little beyond to the hairline), feathered
    mask = np.zeros((H, W), np.float32); cv2.fillConvexPoly(mask, cv2.convexHull(np.int32(ring(dst[OVAL], cd, opts.get('grow', .99)))), 1.0)
    # nothing above the brows unless asked (hat brims, shadows of the art); and never the art's sky
    browY = min(dst[R_BROW][:, 1].min(), dst[L_BROW][:, 1].min()) - opts.get('above', 18)
    mask[:int(max(0, browY)), :] = 0
    mask = cv2.erode(mask, np.ones((9, 9), np.uint8))
    sky = ((out[..., 0] > out[..., 2] + 25) & (out[..., 0] > 120)).astype(np.float32)   # BGR: blue clearly above red
    mask *= 1 - cv2.dilate(sky, np.ones((15, 15), np.uint8))
    mask = cv2.GaussianBlur(mask, (0, 0), opts.get('feather', 14)) * cov
    # edge colour = the model's own skin (albedo), centre = the art
    a3 = alb[..., :3].astype(np.float32)
    dist = cv2.distanceTransform((mask > .5).astype(np.uint8), cv2.DIST_L2, 5); dmax = dist.max() or 1
    we = np.clip(1 - dist / (opts.get('edge', .45) * dmax), 0, 1)[..., None]
    bm = cv2.GaussianBlur(a3, (0, 0), 22); bo = cv2.GaussianBlur(out, (0, 0), 22)
    ratio = np.clip((bm + 4) / (bo + 4), .5, 2.0)
    tone = opts.get('tone', 0.0)   # how much of the model's overall skin tone to take in the centre too (0 = keep the art's colours)
    corr = out * ratio ** np.clip(we + tone, 0, 1)
    rgba = np.dstack([np.clip(corr, 0, 255), np.clip(mask * 255, 0, 255)]).astype(np.uint8)
    cv2.imwrite(f'warp_{cid}.png', rgba)
    # preview: blend over the lit render
    lit = cv2.imread(f'../front_{cid}.png', cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)
    cv2.imwrite(f'prev_{cid}.jpg', np.clip(lit * (1 - mask[..., None]) + np.clip(corr, 0, 255) * mask[..., None], 0, 255).astype(np.uint8))
    ck = [np.clip(corr[int(dst[k][1]) - 6:int(dst[k][1]) + 6, int(dst[k][0]) - 6:int(dst[k][0]) + 6].reshape(-1, 3), 0, 255) for k in (50, 280)]
    med = np.median(np.vstack(ck), 0)[::-1]; json.dump([round(float(v)) for v in med], open(f'skin_{cid}.json', 'w')); print(cid, 'skin', med.round())

OPTS = json.load(open('opts_card.json'))
for cid in (sys.argv[1:] or ['johnson', 'giloria', 'anthony', 'ruolan', 'kaori']):
    warp(cid, OPTS.get(cid, {}) if isinstance(OPTS, dict) else {})
