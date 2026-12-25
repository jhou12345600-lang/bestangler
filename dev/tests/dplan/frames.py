# frames.py KEY n1,n2,... out.jpg [repo]  — draw atlas frames at their feet placement, side by side
import json, sys
from PIL import Image, ImageDraw
key, ns, out = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3]
repo = sys.argv[4] if len(sys.argv) > 4 else '/home/claude/bestangler'
a = json.load(open(f'{repo}/assets.json')); m = a['meta']['ang'][key]; s = m['s']
atl = Image.open(f"{repo}/{a['img'][key]['f']}").convert('RGBA')
W, H, FX, FY = 420, 640, 250, 600
o = Image.new('RGB', (W * len(ns), H), (60, 90, 100)); d = ImageDraw.Draw(o)
for i, n in enumerate(ns):
    nums = sorted(map(int, m['fr'])); fn = max([k for k in nums if k <= n] or [nums[0]])
    f = m['fr'][str(fn)]
    t = atl.crop((int(f[0]), int(f[1]), int(f[0] + f[2]), int(f[1] + f[3]))).resize((max(1, round(f[2] / s)), max(1, round(f[3] / s))))
    o.paste(t, (i * W + FX + round(f[4]), FY + round(f[5])), t)
    d.line([(i * W, FY), (i * W + W, FY)], fill=(255, 0, 0))
    d.ellipse([i * W + FX + f[6] - 4, FY + f[7] - 4, i * W + FX + f[6] + 4, FY + f[7] + 4], outline=(255, 255, 0))
    if f[10]: d.ellipse([i * W + FX + f[8] - 5, FY + f[9] - 5, i * W + FX + f[8] + 5, FY + f[9] + 5], outline=(0, 255, 0))
    d.text((i * W + 5, 5), f'{key} {n}->{fn} nk{f[10]}', fill=(255, 255, 255))
o.save(out, quality=85)
