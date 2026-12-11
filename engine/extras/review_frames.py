"""Self-review a rendered video for slow parts (optional extra; nothing in the nightly run calls this yet).

Why: drama Ep. 2 lost viewers steadily (TikTok 34% at 8s, 22% at 16s, 11% at 24s) and the
biggest drop in every format is the first 2 seconds. Looking at a preview sheet shows how a
frame looks, not where a video drags. This reads the finished MP4 and reports:
  - first second: is there motion and sound from frame 0?
  - frozen stretches (picture barely changes) and silent stretches (no voice, music or sound)
  - cuts (new shots) and the longest gap between them (drama rule: a new turn about every 8 s;
    not checked for survive videos, which are one continuous shot)
It only reads the video and prints a report; it never edits, renders or blocks anything.
Needs only ffmpeg/ffprobe and numpy (already used by the engine).

usage:
  python3 engine/extras/review_frames.py /tmp/ep06.mp4 --kind drama
  python3 engine/extras/review_frames.py /tmp/part91.mp4 --kind survive
"""
import argparse, json, subprocess, sys
import numpy as np

FPS, FW, FH, SR = 10, 72, 128, 8000

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])

def frames(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={FW}:{FH},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, FH, FW).astype(np.float32)

def audio_db(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True)
    a = np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768
    if a.size == 0: return None
    win = SR // FPS
    a = a[: len(a) // win * win].reshape(-1, win)
    return 20 * np.log10(np.sqrt((a ** 2).mean(1)) + 1e-9)

def runs(mask, min_len):
    """(start_s, length_s) of True runs at least min_len seconds long"""
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None: start = i
        if not m and start is not None:
            if (i - start) / FPS >= min_len: out.append((start / FPS, (i - start) / FPS))
            start = None
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--kind", choices=["drama", "survive"], default="drama")
    ap.add_argument("--still", type=float, default=1.5, help="flag frozen stretches at least this long (s)")
    ap.add_argument("--silent", type=float, default=1.2, help="flag silent stretches at least this long (s)")
    a = ap.parse_args()
    max_gap = 8.0 if a.kind == "drama" else None   # survive videos are one continuous shot

    dur = probe(a.video)
    f = frames(a.video)
    diff = np.abs(np.diff(f, axis=0)).mean((1, 2))           # 0..255 change per 0.1 s
    db = audio_db(a.video)
    warn = []
    print(f"{a.video}: {dur:.1f}s ({a.kind})")

    # 1. first second
    first_motion = diff[:FPS].max() if diff.size else 0
    first_sound = db[: FPS // 2].max() if db is not None else -120
    print(f"first second: motion {first_motion:.1f} | loudest sound in first 0.5s {first_sound:.0f} dB")
    if first_motion < 1.0: warn.append("first second is nearly still: start on motion or the surprise")
    if first_sound < -40: warn.append("no sound in the first 0.5s: put the voice, a hit or music on frame 0")

    # 2. frozen and silent stretches
    still = runs(diff < 0.6, a.still)
    for s, l in still: warn.append(f"frozen picture {s:.1f}-{s + l:.1f}s ({l:.1f}s): add movement, a zoom or cut sooner")
    if db is not None:
        silent = runs(db < -45, a.silent)
        for s, l in silent:
            if s + l < dur - 0.3:                              # silence at the very end is fine
                warn.append(f"silence {s:.1f}-{s + l:.1f}s ({l:.1f}s): shorten the pause unless it sets up a reveal")

    # 3. cuts and pacing
    cuts = [round((i + 1) / FPS, 1) for i, d in enumerate(diff) if d > 25]
    merged = [c for i, c in enumerate(cuts) if i == 0 or c - cuts[i - 1] > 0.3]
    marks = [0.0] + merged + [dur]
    gaps = np.diff(marks)
    k = int(np.argmax(gaps)) if len(gaps) else 0
    print(f"cuts: {len(merged)} ({', '.join(f'{c:g}' for c in merged[:30])}{' ...' if len(merged) > 30 else ''})")
    if len(gaps):
        print(f"longest stretch without a cut: {gaps[k]:.1f}s at {marks[k]:.1f}-{marks[k + 1]:.1f}s")
        if max_gap and gaps[k] > max_gap: warn.append(f"{gaps[k]:.1f}s with no new shot at {marks[k]:.1f}s: add a turn or a cutaway (aim under {max_gap:g}s)")

    if a.kind == "drama" and not 30 <= dur <= 60: warn.append(f"length {dur:.1f}s is outside the 30-60s drama range")

    print("\n".join(["CHECK:"] + ["  - " + w for w in warn]) if warn else "No slow parts found.")

if __name__ == "__main__":
    main()
