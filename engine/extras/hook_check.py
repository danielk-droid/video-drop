"""Score an opening line before rendering (optional extra; nothing in the nightly run calls this yet).

Why: 12/10 data showed an opener that needs earlier episodes ("I am your OTHER sister", Ep. 3)
held only 30% on YouTube, vs 45-50% for self-explaining openers. This checks a hook against
5 simple rules taken from hook formulas plus that result. It never changes any file.

usage:
  python3 engine/extras/hook_check.py "Brick proposed to a PHONE?!"
  python3 engine/extras/hook_check.py --episode engine/drama/ep06.json     # first line + last line
  python3 engine/extras/hook_check.py --survive "EGG, BRICK OR JELLY? / WHO SURVIVES?"
"""
import argparse, json, re, sys

CAST = ["egg", "brick", "phone", "sister", "goldie", "toaster", "mom", "ring", "box", "photo"]
OBJECTS = ["melon", "glass", "egg", "brick", "can", "ice", "wood", "jelly", "rubber", "steel",
           "phone", "weight", "press", "roller", "ball"]
CONTEXT = ["other", "again", "still", "back", "finally", "remember", "last time", "previously",
           "part 2", "as i said", "told you", "you know who"]          # need earlier episodes to mean anything
FILLER = ["so", "okay", "ok", "hi", "hello", "hey", "well", "um", "today", "welcome", "surprise"]
PRONOUN_START = ["he", "she", "they", "it", "this", "that", "him", "her"]

def words(t): return re.findall(r"[A-Za-z0-9']+", t)

def formulas(t):
    tl, f = t.lower(), []
    if "?" in t: f.append("question")
    if "?!" in t or any(w.isupper() and len(w) > 2 for w in words(t)): f.append("shock reveal")
    if re.search(r"\bor\b.*(gets|dies|loses|goes|is)", tl): f.append("stakes / threat")
    if re.search(r"only one|who survives|bet you|can you|can't|which one", tl): f.append("challenge")
    if re.match(r"\s*i\b|\s*i'm\b", tl): f.append("confession")
    return f or ["plain statement"]

def score(t, max_words, nouns):
    w, tl = words(t), t.lower()
    first = w[0].lower() if w else ""
    named = [n for n in nouns if re.search(r"\b" + n + r"s?\b", tl)]
    ctx = [c for c in CONTEXT if re.search(r"\b" + c + r"\b", tl)]
    checks = [
        ("short", len(w) <= max_words, f"{len(w)} words (aim for {max_words} or fewer)"),
        ("makes sense to a stranger", not ctx and not (first in PRONOUN_START and not named),
         "needs earlier context: " + ", ".join(ctx or [first]) if ctx or (first in PRONOUN_START and not named) else "stands alone"),
        ("tension", bool(re.search(r"[?!]", t)) or any(x.isupper() and len(x) > 2 for x in w)
         or bool(re.search(r"\b(or|only|never|\d+)\b", tl)), "has a question, caps, number or stakes word"),
        ("concrete", bool(named), "names " + ", ".join(named) if named else "names no character or object on screen"),
        ("no slow start", first not in FILLER, f"opens with '{first}'" if first in FILLER else "opens on the point"),
    ]
    return checks

def report(label, t, max_words, nouns):
    c = score(t, max_words, nouns)
    n = sum(ok for _, ok, _ in c)
    print(f"{label}: \"{t}\"  ->  {n}/5  [{', '.join(formulas(t))}]")
    for name, ok, why in c:
        print(f"   {'ok ' if ok else 'FIX'} {name}: {why}")
    return n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?")
    ap.add_argument("--episode")
    ap.add_argument("--survive")
    a = ap.parse_args()
    if a.episode:
        shots = json.load(open(a.episode))["shots"]
        spoken = [s for s in shots if s.get("say")]
        n = report("opening line", spoken[0]["say"], 9, CAST)
        last = spoken[-1]["say"]
        end_ok = bool(re.search(r"[?!]", last))
        print(f"cliffhanger: \"{last}\"  ->  {'ok' if end_ok else 'FIX: end on a question or a shock'}")
        print("PASS" if n >= 4 and end_ok else "REWRITE the weak line before rendering")
    elif a.survive:
        n = sum(report(f"hook line {i+1}", h.strip(), 5, OBJECTS) for i, h in enumerate(a.survive.split("/")))
        print("PASS" if n >= 7 else "consider a stronger hook")
    elif a.text:
        n = report("hook", a.text, 9, CAST + OBJECTS)
        print("PASS" if n >= 4 else "REWRITE")
    else:
        ap.print_help(); sys.exit(1)

if __name__ == "__main__":
    main()
