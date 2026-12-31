"""The watch-through. Nothing is shown to Dan or posted before this has been run on the FINAL file and every sheet has been looked at.
usage: review.py video.mp4 OUTDIR  -> sheet_1.png.. (every 5th frame, in order), sound.png, report.txt"""
import subprocess, sys, os, numpy as np, cv2, re
v, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); c = cv2.VideoCapture(v); fps = c.get(5); n = int(c.get(7)); fr = []; bad = []; prev = None; still = 0
for i in range(n):
    ok, im = c.read()
    if not ok: break
    g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (108, 192), interpolation=cv2.INTER_AREA).astype(np.float32); t = i / fps
    if g.std() < 6: bad.append('%.2fs: almost blank frame' % t)
    if prev is not None:
        still = still + 1 if np.abs(g - prev).mean() < .12 else 0
        if still == int(fps * 1.2): bad.append('%.2fs: picture has not moved for 1.2 s' % t)
    prev = g
    if i % 5 == 0: q = cv2.resize(im, (216, 384), interpolation=cv2.INTER_AREA); cv2.putText(q, '%.1f' % t, (5, 376), 0, .5, (0, 255, 255), 1, cv2.LINE_AA); fr.append(q)
per = 36
for k in range(0, len(fr), per):
    r = fr[k:k + per]; r += [np.zeros_like(r[0])] * (-len(r) % 9); cv2.imwrite(os.path.join(out, 'sheet_%d.png' % (k // per + 1)), np.vstack([np.hstack(r[j:j + 9]) for j in range(0, len(r), 9)]))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-filter_complex', '[0:a]asplit[a][b];[a]showwavespic=s=1600x240[w];[b]showspectrumpic=s=1600x400:legend=0[s];[w][s]vstack', '-frames:v', '1', os.path.join(out, 'sound.png')])
e = subprocess.run(['ffmpeg', '-hide_banner', '-i', v, '-af', 'silencedetect=n=-45dB:d=0.8,ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
bad += ['silence from %ss' % s for s in re.findall(r'silence_start: ([\d.]+)', e)]; lu = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+)', e)[-1])
if not -15.5 < lu < -12.5: bad.append('loudness %.1f LUFS' % lu)
if pk > -.5: bad.append('peak %.1f dB' % pk)
rep = '%s: %.1fs, %d fps, %.1f LUFS, peak %.1f dB, %d sheets\n' % (v, n / fps, fps, lu, pk, (len(fr) + per - 1) // per) + ('\n'.join('CHECK ' + b for b in bad) or 'no automatic warnings') + '\nNow look at every sheet and answer QUALITY.md line by line.\n'; open(os.path.join(out, 'report.txt'), 'w').write(rep); print(rep)
