"""Pack the Blender PNGs into small WebP files the nightly build loads.  python pack.py RENDER_DIR [OUT_DIR]"""
import glob, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets") if len(sys.argv) < 3 else sys.argv[2]

def pack(p):
    n = os.path.basename(p)[:-4]; dst = os.path.join(OUT, n + ".webp")
    if os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(p): return
    im = Image.open(p); im = im.convert("RGB") if n.startswith("set_") or n.endswith(".id") else im.convert("RGBA")
    im.save(dst, quality=90 if n.startswith("set_") else 88, alpha_quality=95, method=5, exact=True)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    every = [p for p in glob.glob(os.path.join(sys.argv[1], "*.png")) if not p.endswith(".beam.png")]; names = {os.path.basename(p) for p in every}
    done = [p for p in every if os.path.basename(p).startswith(("set_", "prop_")) or os.path.basename(p).replace(".id.png", ".png").replace(".L.png", ".png").replace(".R.png", ".png")[:-4] + ".id.png" in names]     # both halves rendered
    with ThreadPoolExecutor(4) as ex: list(ex.map(pack, done))
    f = [os.path.join(OUT, x) for x in os.listdir(OUT) if x.endswith(".webp")]; print(len(f), "pictures", round(sum(map(os.path.getsize, f)) / 1e6, 1), "MB")
