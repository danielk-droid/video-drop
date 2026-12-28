"""pack_rig.py IN... OUT : the PNG parts from bl_rig.py -> webp for the engine"""
import glob, os, sys
from PIL import Image
*src, out = sys.argv[1:]; n = 0
for d in src:
    for p in glob.glob(os.path.join(d, "rig_*.png")):
        q = os.path.join(out, os.path.basename(p)[:-4] + ".webp"); Image.open(p).save(q, quality=93, alpha_quality=100, method=4); n += os.path.getsize(q)
print("DONE", round(n / 1e6, 1), "MB")
