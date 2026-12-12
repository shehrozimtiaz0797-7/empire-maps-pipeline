"""Makes 2 vertical (9:16) Shorts stories from an episode story.
story.json "shorts": [{"scenes": [0, 1, 2], "title": "...", "end": "..."}, ...]   (optional;
default: the first 3 scenes, and 3 scenes near the end). Each Short gets a closing scene
"poori dastan channel par" with its own narration line.
usage: python make_shorts.py dastan/stories/epNN_x.json  -> writes epNN_x_short1.json, epNN_x_short2.json
"""
import copy, json, os, sys

END_LINE = "یہ تو صرف ایک جھلک تھی... پوری داستان دیکھیے ہمارے چینل، داستانِ سلطنت پر۔"


def main(path):
    st = json.load(open(path))
    n = len(st["scenes"])
    specs = st.get("shorts") or [
        {"scenes": [0, 1, 2]},
        {"scenes": [max(3, n - 5), max(4, n - 4), max(5, n - 3)]},
    ]
    base = os.path.splitext(path)[0]
    th = st.get("thumb", {})
    for k, sp in enumerate(specs[:2], 1):
        idx = [i for i in sp["scenes"] if 0 <= i < n]
        sh = copy.deepcopy(st)
        sh.pop("shorts", None)
        sh["aspect"] = "9:16"
        sh["lines"] = [st["lines"][i] for i in idx] + [sp.get("end", END_LINE)]
        scenes = [copy.deepcopy(st["scenes"][i]) for i in idx]
        # carry what is already on the map before the first chosen scene (sprites, still tokens, territories)
        hidden, carried, terr = set(), [], {}
        for sc in st["scenes"][:idx[0]]:
            hidden |= set(sc.get("hide", []))
            for kk in sc.get("territory", {}):
                terr[kk] = 0.0
            for kk in sc.get("territory_off", {}):
                terr.pop(kk, None)
            if sc["type"] == "map":
                carried += [dict(it, t=0.0) for it in sc.get("items", []) if ("sprite" in it or ("token" in it and "at" in it))]
        carried = [it for it in carried if it.get("id") not in hidden]
        first_map = next((s for s in scenes if s["type"] == "map"), None)
        if first_map is not None:
            first_map["items"] = carried + first_map.get("items", [])
            first_map["territory"] = {**terr, **first_map.get("territory", {})}
        last_map = next((s for s in reversed(scenes) if s["type"] == "map"), None)
        if last_map:
            lat, lon, w = last_map["cam"][-1]
            outro = {"type": "map", "cam": [[lat, lon, w], [lat, lon, w * 1.6]],
                     "title": ["POORI DASTAN", "DASTAN-E-SALTANAT PAR"], "glow": [lat, lon]}
        else:
            outro = {"type": "map", "cam": [[40.0, 30.0, 300], [40.0, 30.0, 450]], "title": ["POORI DASTAN", "DASTAN-E-SALTANAT PAR"]}
        scenes.append(outro)
        sh["scenes"] = scenes
        name = sp.get("title") or (" ".join(th.get("lines", [])) or st["title"].split("|")[0]).strip()
        sh["title"] = f"{name} | {st['title'].split('|')[-1].strip()} #shorts"[:95]
        sh["description"] = (f"{name}. Poori dastan (Episode) channel par dekhein.\n\n" + st.get("description", ""))[:4500]
        sh["tags"] = (st.get("tags", []) + ["shorts", "history shorts urdu"])[:20]
        sh["tail"] = 2.5
        out = f"{base}_short{k}.json"
        json.dump(sh, open(out, "w"), ensure_ascii=False, indent=1)
        print(out, len(sh["lines"]), "lines,", sum(len(l.split()) for l in sh["lines"]), "words")


if __name__ == "__main__":
    main(sys.argv[1])
