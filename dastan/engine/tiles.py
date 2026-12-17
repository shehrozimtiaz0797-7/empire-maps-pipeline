"""Satellite base map for a story region (Web Mercator), styled like the "game map" Shorts:
vivid green land, dark navy sea, white coastline.

Imagery: Sentinel-2 cloudless 2016 by EOX IT Services GmbH (CC BY 4.0, https://s2maps.eu,
contains modified Copernicus Sentinel data 2016). Fallback: NASA GIBS Blue Marble (public domain).
Tiles are cached in TILE_CACHE so reruns do not download again.

usage: python tiles.py story.json out_dir
writes out_dir/base.jpg and out_dir/base.json (zoom, x0, y0, size)
"""
import json, math, os, sys, urllib.request, concurrent.futures as cf
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
import geo  # noqa: E402

CACHE = os.environ.get("TILE_CACHE", os.path.join(ROOT, "tile_cache"))
EOX = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/"
        "2004-08-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg")
UA = {"User-Agent": "dastan-e-saltanat-map/1.0 (github actions)"}


def merc(lon, lat, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    la = math.radians(max(-85, min(85, lat)))
    y = (1 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2 * n
    return x, y


def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        if len(data) < 500:
            return False
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
        return True
    except Exception:
        return False


def mosaic(src, z, tx0, ty0, tx1, ty1):
    img = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    got = np.zeros((ty1 - ty0 + 1, tx1 - tx0 + 1), bool)
    jobs = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                p = os.path.join(CACHE, src, str(z), str(ty), f"{tx}.jpg")
                url = (EOX if src == "eox" else GIBS).format(z=z, x=tx, y=ty)
                jobs[ex.submit(fetch, url, p)] = (tx, ty, p)
        ok = 0
        for fu in cf.as_completed(jobs):
            tx, ty, p = jobs[fu]
            if fu.result():
                t = cv2.imread(p)
                if t is not None:
                    t = cv2.resize(t, (256, 256)) if t.shape[:2] != (256, 256) else t
                    img[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = t
                    got[ty - ty0, tx - tx0] = True
                    ok += 1
    return img, ok, len(jobs), got


def land_mask(shape, z, x0, y0, year=2010):
    feats = geo.load_year(year, os.path.join(ROOT, "data"))
    m = np.zeros(shape[:2], np.uint8)
    for ft in feats:
        for poly in geo.polygons(ft.get("geometry")):
            ring = poly[0]
            pts = np.array([[merc(lo, la, z)[0] - x0, merc(lo, la, z)[1] - y0] for lo, la in ring], np.float32)
            if len(pts) < 3:
                continue
            cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    return m


def style(img, land):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    # dry orange/brown land -> lush green like the reference game maps (hue 0..180 in OpenCV)
    h = hsv[..., 0]
    dry = (h >= 4) & (h <= 40)
    h[dry] = h[dry] + (46 - h[dry]) * 0.7
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.45 + 12, 0, 255)
    hsv[..., 2] = np.clip((hsv[..., 2] / 255.0) ** 0.85 * 255 * 1.05, 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    # nudge toward the lush green of the reference maps
    green = np.full_like(out, (60, 130, 70))
    out = cv2.addWeighted(out, 0.82, green, 0.18, 0)
    # sea: dark navy with a little of the real texture
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    navy = np.zeros_like(out)
    navy[...] = (74, 40, 14)
    navy = cv2.add(navy, cv2.merge([lum // 10, lum // 14, lum // 18]))
    a = cv2.GaussianBlur(land, (5, 5), 0).astype(np.float32)[..., None] / 255.0
    out = (out * a + navy * (1 - a)).astype(np.uint8)
    # white coastline
    edge = cv2.morphologyEx(land, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    edge = cv2.dilate(edge, np.ones((3, 3), np.uint8))
    edge = cv2.GaussianBlur(edge, (3, 3), 0).astype(np.float32)[..., None] / 255.0
    out = (out * (1 - edge) + 255 * edge).astype(np.uint8)
    return out


def main(story_path, out_dir):
    st = json.load(open(story_path))
    r = st["region"]
    z = int(r.get("zoom", 10))
    xa, ya = merc(r["west"], r["north"], z)
    xb, yb = merc(r["east"], r["south"], z)
    tx0, ty0, tx1, ty1 = int(xa // 256), int(ya // 256), int(xb // 256), int(yb // 256)
    img, ok, n, got = mosaic("eox", z, tx0, ty0, tx1, ty1)
    src = "eox"
    print(f"tiles: EOX z{z} {ok}/{n}")
    if ok < n:
        zz = min(z, 8)
        f = 2 ** (z - zz)
        g, ok2, n2, _ = mosaic("gibs", zz, tx0 // f, ty0 // f, tx1 // f, ty1 // f)
        print(f"tiles: GIBS z{zz} {ok2}/{n2} (fallback)")
        g = cv2.resize(g, (g.shape[1] * f, g.shape[0] * f), interpolation=cv2.INTER_CUBIC)
        ox, oy = (tx0 - (tx0 // f) * f) * 256, (ty0 - (ty0 // f) * f) * 256
        g = g[oy:oy + img.shape[0], ox:ox + img.shape[1]]
        if ok < n * 0.5:
            img, src = g, "gibs"
        else:  # keep the sharp EOX tiles, fill only the missing ones (mostly open sea) from GIBS
            for ty, tx in zip(*np.nonzero(~got)):
                img[ty * 256:(ty + 1) * 256, tx * 256:(tx + 1) * 256] = g[ty * 256:(ty + 1) * 256, tx * 256:(tx + 1) * 256]
            src = "eox+gibs"
    x0, y0 = tx0 * 256, ty0 * 256
    land = land_mask(img.shape, z, x0, y0)
    out = style(img, land)
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, "base.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 93])
    cv2.imwrite(os.path.join(out_dir, "land.png"), land)
    json.dump({"zoom": z, "x0": x0, "y0": y0, "w": out.shape[1], "h": out.shape[0], "source": src},
              open(os.path.join(out_dir, "base.json"), "w"))
    print(f"base map {out.shape[1]}x{out.shape[0]} from {src}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
