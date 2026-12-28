"""Self-check for the 3d look (no voice model needed): python3 check_look3d.py OUTDIR story14.json [more.json ...]
Runs every story through the cut planner, the sound mix and one picture per camera shot, and saves a contact sheet per story."""
import glob, json, os, sys
import numpy as np
from PIL import Image
import build_drama as E, look3d

def fake_voices(spec):
    t, out, r = 0.0, [], np.random.RandomState(1)
    for s in spec["shots"]:
        n = int(len(s.get("say", "")) * .062 * E.SR); x = np.arange(n) / E.SR
        a = .5 * r.randn(n) * np.clip(np.sin(x * 17), 0, 1) if n else None
        s = dict(s, start=t, lead=s.get("lead", 0.0), audio=a, speech=n / E.SR); t += s["lead"] + s["speech"] + s.get("pause", .2); s["end"] = t; out.append(s)
    return out

E.voices = fake_voices
np.seterr(invalid="raise")
missing = [n for n in look3d.SETS if not os.path.exists(os.path.join(look3d.A, f"set_{n}.webp"))]; assert not missing, f"no picture for sets {missing}"
for who, look in look3d.LOOK.items():
    P = look3d.Person(who, E.CAST[who]); assert len(P.sig) == len(look.get("sig", "").split()), who + ": unknown signature piece"
    for q in P.sig:
        need = [f"acc_{q}_{P.style}_{y}" for y in (-26, 0, 26)] if q in look3d.ON_HEAD else [f"neck_{q}_{P.build}"]
        assert all(os.path.exists(os.path.join(look3d.A, n + ".webp")) for n in need), f"{who}: art missing for {q}"
os.makedirs(sys.argv[1], exist_ok=True)
for path in sys.argv[2:]:
    spec = json.load(open(path)); name = os.path.basename(path)[:-5]; shots = look3d.on_beat(fake_voices(spec))
    for s in shots: s["env"] = np.abs(np.random.RandomState(2).randn(int((s["end"] - s["start"]) * 30) + 2))
    if any(s["cam"] == "two" for s in shots): shots = [dict(s, cam="scene") for s in shots]
    cuts = look3d.plan(shots)
    talk = [s["end"] - s["start"] - s["lead"] - s["speech"] for s in shots]; assert min(talk) > .09, name + ": a line is cut off"
    assert all(abs(s["start"] / look3d.BEAT - round(s["start"] / look3d.BEAT)) < 1e-6 for s in shots), name + ": a line starts off the beat"
    assert cuts[0][0] == 0 and abs(cuts[-1][1] - shots[-1]["end"]) < 1e-6, name
    assert all(abs(a[1] - b[0]) < 1e-6 for a, b in zip(cuts, cuts[1:])), name + ": gap between camera shots"
    assert min(b - a for a, b, *_ in cuts) > .5, name + ": a camera shot is too short to read"
    mix = look3d.soundtrack(spec, shots, shots[-1]["end"], E); assert np.isfinite(mix).all() and np.abs(mix).max() <= .9
    times = [f"{a + (b - a) * .7:.2f}" for a, b, *_ in cuts]; os.environ["STILLS"] = ",".join(times); out = os.path.join(sys.argv[1], name)
    look3d.build(spec, out, E)
    files = [f"{out}.{float(t):05.2f}.png" for t in times]; cols = 8; sheet = Image.new("RGB", (216 * cols, 384 * -(-len(files) // cols)))
    for k, f in enumerate(files): sheet.paste(Image.open(f).resize((216, 384), Image.LANCZOS), (216 * (k % cols), 384 * (k // cols))); os.remove(f)
    sheet.save(out + ".sheet.png"); print(f"{name}: ok, {len(shots)} lines, {len(cuts)} camera shots", flush=True)
