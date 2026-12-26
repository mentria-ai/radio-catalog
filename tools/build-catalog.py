import json, os, glob, collections, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://mentria-ai.github.io/radio-catalog/"
EXCLUDED_SOURCES = {"mentria"}
REQUIRED = ("artist", "license", "credit", "source_url")

def main():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "albums", "*.json"))):
        al = json.load(open(path))
        if al["source"] in EXCLUDED_SOURCES:
            print("skipping", al["id"], "- generated tracks are not published")
            continue
        for tr in al["tracks"]:
            out.append({"id": tr["id"], "file": tr["file"], "title": tr["title"], "artist": tr.get("artist") or al.get("artist") or "", "album": al["id"], "album_title": al["title"], "source": al["source"], "license": al["license"], "credit": tr.get("credit") or "", "source_url": tr.get("url"), "mood": al.get("mood", "upbeat"), "energy": al.get("energy", 0.7), "duration_sec": tr.get("duration_sec", 0), "type": "track", "art": tr.get("art"), "url": BASE + "tracks/" + tr["file"]})
    problems = []
    for t in out:
        problems += ["%s: no %s" % (t["file"], k) for k in REQUIRED if not t[k]]
        if not os.path.exists(os.path.join(ROOT, "tracks", t["file"])): problems.append(t["file"] + ": no audio in tracks/")
        if t["art"] and not os.path.exists(os.path.join(ROOT, t["art"])): problems.append(t["file"] + ": no art at " + t["art"])
    if problems: sys.exit("catalog not written:\n  " + "\n  ".join(problems))
    json.dump(out, open(os.path.join(ROOT, "catalog.json"), "w"), indent=1)
    by = collections.Counter((t["source"], t["album"]) for t in out)
    print("catalog:", len(out), "tracks;", len(by), "albums")
    for (s, a), n in sorted(by.items()): print("  %-8s %-32s %d" % (s, a, n))

main()
