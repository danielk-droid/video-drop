"""pack_survive.py IN OUT : PNG from bl_survive.py -> small webp for build_survive.py, each trimmed to where the engine expects it"""
import glob, os, sys
import numpy as np
from PIL import Image
src, out = sys.argv[1:]; os.makedirs(out, exist_ok=True); OW = 300
for p in sorted(glob.glob(os.path.join(src, "*.png"))):
    n = os.path.basename(p)[:-4]; im = Image.open(p)
    if n.startswith("bg_"): im = im.convert("RGB").resize((1080, 1920), Image.LANCZOS); im.save(os.path.join(out, n + ".webp"), quality=93, method=4); continue
    if n.startswith("drum_"):                                             # keep the axle in the middle
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    else:
        a = np.asarray(im)[..., 3] > 40; ys, xs = np.nonzero(a); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)); k = .5
        if n.startswith("obj_"):                                          # stands in the middle of the bottom edge of a 300 px square
            k = min(.5, (OW - 4) / im.width, (OW - 4) / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); q = Image.new("RGBA", (OW, OW)); q.paste(im, ((OW - im.width) // 2, OW - im.height)); im = q
        else: im = im.resize((1080 if n == "rail" else round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im.save(os.path.join(out, n + ".webp"), quality=93, alpha_quality=100, method=4)
print("DONE", len(os.listdir(out)), "files", round(sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) / 1e6, 2), "MB")
