import json, os, glob, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://mentria-ai.github.io/radio-catalog/"
MOOD_ALBUMS = {"heroic": "Heroic Sessions", "adventure": "Adventure Sessions", "dark_intense": "Dark Intense Sessions", "emotional_sweeping": "Emotional Sessions", "ethereal_ambient": "Ethereal Sessions", "interlude": "Interludes"}

def main():
    old = json.load(open(os.path.join(ROOT, "catalog.json")))
    ai = [t for t in old if not t.get("album") or str(t.get("source", "mentria")) == "mentria"]
    missing = [t["file"] for t in ai if not os.path.exists(os.path.join(ROOT, "tracks", t["file"]))]
    if missing: print("skipping", len(missing), "generated entries whose audio is not in tracks/:", ", ".join(missing[:6]))
    ai = [t for t in ai if t["file"] not in missing]
    out = []
    for t in ai:
        t = dict(t)
        mood = t.get("mood") or "interlude"
        t["album"] = "mentria-" + mood
        t["album_title"] = MOOD_ALBUMS.get(mood, mood.replace("_", " ").title())
        t["artist"] = "Mentria Infinite Radio"
        t["source"] = "mentria"
        t["license"] = "MIT"
        t["credit"] = "Generated with ACE-Step by mentria.ai"
        t["url"] = BASE + "tracks/" + t["file"]
        out.append(t)
    ext = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "albums", "*.json"))):
        al = json.load(open(path))
        for tr in al["tracks"]:
            out.append({"id": tr["id"], "file": tr["file"], "title": tr["title"], "artist": tr.get("artist") or al.get("artist") or "", "album": al["id"], "album_title": al["title"], "source": al["source"], "license": al["license"], "credit": tr.get("credit") or "", "source_url": tr.get("url"), "mood": al.get("mood", "upbeat"), "energy": al.get("energy", 0.7), "duration_sec": tr.get("duration_sec", 0), "type": "track", "art": tr.get("art"), "url": BASE + "tracks/" + tr["file"]})
            ext += 1
    json.dump(out, open(os.path.join(ROOT, "catalog.json"), "w"), indent=1)
    by = collections.Counter((t["source"], t["album"]) for t in out)
    print("catalog:", len(out), "tracks;", len(ai), "generated,", ext, "external;", len(by), "albums")
    for (s, a), n in sorted(by.items()): print("  %-8s %-32s %d" % (s, a, n))

main()
