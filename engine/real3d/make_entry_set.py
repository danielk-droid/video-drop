"""room picture "entry" for story 22 = the hallway moved 380 px to the right (so the lamp is in view) with the key rack of props22_render.py on its wall.
usage: SHOT=rack python3 props22_render.py --out RACK --w 900 --samples 64 --frames 0; python3 make_entry_set.py RACK/f0000.png"""
import sys, os, numpy as np, cv2
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'drama', 'assets', 'real'); S, AX = 380, 60
im = cv2.imread(os.path.join(D, 'set_hallway.webp')).astype(np.float32); h, w = im.shape[:2]; out = np.empty_like(im); out[:, S:] = im[:, :w - S]
M = S + AX; x = np.arange(M); out[:, :M] = im[:, 2 * AX - (x - S)]                                       # wall, table and lamp are symmetrical about the lamp
# the floor: the bare boards left of the carpet, stretched
yy0 = 2112; red = lambda r: np.where((r[:, 2] > 60) & (r[:, 2] > 2.6 * r[:, 1]) & (r[:, 2] > 3 * r[:, 0]))[0]
ys = np.arange(yy0 + 90, h - 100, 10); line = np.polyfit(ys, [red(cv2.GaussianBlur(im[y:y + 1], (9, 1), 0)[0])[0] for y in ys], 1); print('carpet edge', np.polyval(line, [yy0, h]))
floor = out.copy()
for y in range(yy0, h):
    e = int(max(40, np.polyval(line, y))) - 4; src = np.linspace(0, e, e + S); floor[y, :S] = im[y, 0]; floor[y, S:] = im[y, :w - S]; floor[y, :e + S] = np.stack([np.interp(src, np.arange(w), im[y, :, c]) for c in range(3)], 1)
out[yy0:] = floor[yy0:]
for y in range(yy0, h): e = int(max(40, np.polyval(line, y))) + S - 12; out[y, :e] = cv2.GaussianBlur(out[y:y + 1, :e], (0, 0), 2.2)[0]
# the pictures left of and above the lamp go: plain wall
rng = np.random.default_rng(1)
def plain(x0, x1, y0, y1, c0, c1): v = cv2.GaussianBlur(out[y0:y1, c0:c1].mean(1, keepdims=True), (1, 0), sigmaX=.1, sigmaY=5).reshape(y1 - y0, 1, 3); g = np.clip((y1 - np.arange(y0, y1)) / 90, 0, 1)[:, None, None]; out[y0:y1, x0:x1] = (v + rng.normal(0, .8, (y1 - y0, x1 - x0, 1))) * g + out[y0:y1, x0:x1] * (1 - g)
plain(238, 640, 1068, 1420, 641, 690); plain(0, 186, 960, 1540, 188, 232)
# Mom's note leans on the lamp
from PIL import Image, ImageDraw, ImageFont
f = os.path.join(D, '..', '..', 'fonts', 'Poppins-Bold.ttf'); c = Image.new('RGB', (412, 250), (196, 176, 156)); d = ImageDraw.Draw(c); d.text((206, 90), 'LEAVE IT ON', font=ImageFont.truetype(f, 54), fill=(24, 20, 30), anchor='mm'); d.text((206, 170), 'love, Mom', font=ImageFont.truetype(f, 44), fill=(140, 24, 34), anchor='mm')
c = np.asarray(c.resize((103, 62), Image.LANCZOS))[..., ::-1].astype(np.float32); X, Y = S + AX - 45, 864 + 916 - 62; out[Y + 58:Y + 66, X + 2:X + 106] *= .55; out[Y:Y + 62, X:X + 103] = c
q = cv2.imread(sys.argv[1], -1).astype(np.float32); n = int(900 * 60 / 204.5); q = cv2.resize(q, (n, n), interpolation=cv2.INTER_AREA); al = q[..., 3:] / 255
cx, cy = int(-3.05 * 60 + AX + S), int(864 + 905 - 60 * 4.45); y0, x0 = cy - n // 2, cx - n // 2; c0 = max(0, -x0)
sh = cv2.GaussianBlur(np.pad(al[..., 0], 20), (0, 0), 6)[20 - 7:20 - 7 + n, 20 + 4:20 + 4 + n][..., None] * .55
t = out[y0:y0 + n, x0 + c0:x0 + n]; t *= 1 - sh[:, c0:]; t[:] = t * (1 - al[:, c0:]) + q[:, c0:, :3] * al[:, c0:] * np.array([.50, .62, .82], np.float32)
cv2.imwrite(os.path.join(D, 'set_entry.webp'), np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95])
