# python contact.py <frames_dir> <out.jpg> [cols]  - one sheet with every PNG, labelled
import sys, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in fs]
w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
sh = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
for i, (f, im) in enumerate(zip(fs, ims)):
    sh.paste(im, ((i % cols) * w, (i // cols) * h)); ImageDraw.Draw(sh).text(((i % cols) * w + 4, (i // cols) * h + 4), f, fill=(255, 255, 0))
sh.save(out, quality=88); print(out, sh.size)
