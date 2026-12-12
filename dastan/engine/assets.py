"""AI pictures for a story, made with Cloudflare Workers AI (FLUX schnell, free daily quota).

kinds:
  sprite   -> 3D game object, background removed (RGBA png, trimmed)
  portrait -> head-and-shoulders picture, cut later into a round token
  scene    -> full picture (throne hall, parchment map)

Each picture is cached by a hash of its prompt in ASSET_CACHE, so reruns reuse the same pictures.
usage: python assets.py story.json out_dir
"""
import base64, hashlib, json, os, sys, time, urllib.request
import numpy as np, cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.environ.get("ASSET_CACHE", os.path.join(ROOT, "asset_cache"))
ACC, TOK = os.environ.get("CF_ACCOUNT_ID", ""), os.environ.get("CF_API_TOKEN", "")
MODEL = "@cf/black-forest-labs/flux-1-schnell"

SUFFIX = {
    "sprite": ", single object only, centered, whole object visible with space around it, isolated on a plain pure white "
              "background, soft even light, no ground, no text, no frame",
    "portrait": ", no text, no frame, no logo",
    "scene": ", no text, no letters, no watermark",
}


def flux(prompt, out):
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/{MODEL}"
    body = json.dumps({"prompt": prompt, "steps": 8}).encode()
    for k in range(4):
        try:
            req = urllib.request.Request(url, body, {"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                res = json.loads(r.read())
            img = base64.b64decode(res["result"]["image"])
            open(out, "wb").write(img)
            return True
        except Exception as e:  # noqa: BLE001
            print(f"  flux try {k + 1}: {str(e)[:160]}")
            time.sleep(6 * (k + 1))
    return False


_rembg = None


def cut_out(bgr):
    """Background removal: rembg if available, else flood fill of the white background from the borders."""
    global _rembg
    try:
        if _rembg is None:
            from rembg import new_session, remove  # noqa: F401
            _rembg = new_session("isnet-general-use")
        from rembg import remove
        rgba = remove(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), session=_rembg)
        rgba = np.array(rgba)
        return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA)
    except Exception as e:  # noqa: BLE001
        print(f"  rembg not used ({str(e)[:80]}), flood fill")
    h, w = bgr.shape[:2]
    m = np.zeros((h + 2, w + 2), np.uint8)
    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1)]:
        cv2.floodFill(bgr.copy(), m, (sx, sy), 0, (14, 14, 14), (14, 14, 14), cv2.FLOODFILL_MASK_ONLY | (255 << 8) | 8)
    bg = m[1:-1, 1:-1]
    a = 255 - bg
    a = cv2.erode(a, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(a, (3, 3), 0)
    return np.dstack([bgr, a])


def trim(rgba, pad=6):
    a = rgba[..., 3]
    ys, xs = np.where(a > 20)
    if not len(xs):
        return rgba
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(a.shape[0], ys.max() + pad), max(0, xs.min() - pad), min(a.shape[1], xs.max() + pad)
    return rgba[y0:y1, x0:x1]


def main(story_path, out_dir):
    st = json.load(open(story_path))
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    made = 0
    for name, a in st["assets"].items():
        kind = a.get("kind", "sprite")
        prompt = a["prompt"] + SUFFIX.get(kind, "")
        h = hashlib.sha1(prompt.encode()).hexdigest()[:12]
        raw = os.path.join(CACHE, f"{name}_{h}.jpg")
        if not os.path.exists(raw):
            if not (ACC and TOK):
                print(f"{name}: no Cloudflare secrets, placeholder")
                continue
            print(f"{name}: generating")
            if not flux(prompt, raw):
                print(f"{name}: FAILED, placeholder will be used")
                continue
            made += 1
        img = cv2.imread(raw)
        if kind == "sprite":
            out = trim(cut_out(img))
            cv2.imwrite(os.path.join(out_dir, name + ".png"), out)
        else:
            cv2.imwrite(os.path.join(out_dir, name + ".png"), img)
        print(f"{name}: ok ({kind})")
    print(f"assets: {made} new pictures")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
