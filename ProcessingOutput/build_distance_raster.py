# This worked ok at naming the land but not perfectly so I checked the region manually to correct misspelling or special characters and other naming errors
import argparse
import sys
import time
import zipfile
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd


# Region & defaults 

LON_MIN     = 100.0
LON_MAX     = 250.0
LAT_MIN     = 0.0
LAT_MAX     = 45.0
DEFAULT_RES = 0.01
EARTH_R_M   = 6_371_008.8   # WGS84 mean radius, metres

# Coastline densification spacing.  0.02° ≈ 2 km, sufficient for 0.005° raster.
COAST_SAMPLE_DEG = 0.02


# Natural Earth download sources 
NE_BASE = "https://naciscdn.org/naturalearth/10m"
NE_SOURCES = {
    "countries":     f"{NE_BASE}/cultural/ne_10m_admin_0_countries.zip",
    "minor_islands": f"{NE_BASE}/physical/ne_10m_minor_islands.zip",
    "land":          f"{NE_BASE}/physical/ne_10m_land.zip",
    "reefs":         f"{NE_BASE}/physical/ne_10m_reefs.zip",
}

# OSM high-resolution land polygons (optional, ~700 MB download, ~2 GB extracted)
# Only downloaded when --osm flag is passed.
OSM_LAND_URL  = "https://osmdata.openstreetmap.de/download/land-polygons-complete-4326.zip"
OSM_LAND_DIR  = "osm_land"
OSM_LAND_SHP  = "land-polygons-complete-4326/land_polygons.shp"


# ── Built-in named Pacific islands table ─────────────────────────────────────
# Each row: (lon_360, lat, name, country, sovereign, island_group, radius_deg)
#
# The pipeline assigns the named entry to every NE land polygon whose centroid
# falls within `radius_deg` of the listed coordinate.  Smaller radius = more
# precise; use ~0.5x the island's largest dimension.
#
# Add rows freely.  Longitude is in 0-360 convention (e.g. 202 = 158°W).

NAMED_ISLANDS = [
    # ── Main Hawaiian Islands ─────────────────────────────────────────────────
    (204.53, 19.70, "Hawaiʻi (Big Island)", "United States", "United States", "Hawaiian Islands",  0.80),
    (203.48, 20.80, "Maui",                  "United States", "United States", "Hawaiian Islands",  0.40),
    (203.74, 21.10, "Kahoʻolawe",            "United States", "United States", "Hawaiian Islands",  0.18),
    (203.31, 20.83, "Lānaʻi",                "United States", "United States", "Hawaiian Islands",  0.20),
    (203.10, 21.13, "Molokaʻi",              "United States", "United States", "Hawaiian Islands",  0.30),
    (202.08, 21.47, "Oʻahu",                 "United States", "United States", "Hawaiian Islands",  0.35),
    (200.57, 21.98, "Kauaʻi",                "United States", "United States", "Hawaiian Islands",  0.30),
    (200.20, 21.91, "Niʻihau",               "United States", "United States", "Hawaiian Islands",  0.15),
    # ── Northwestern Hawaiian Islands (NWHI) ─────────────────────────────────
    (199.77, 21.86, "Lehua Rock",            "United States", "United States", "NWHI",              0.05),
    (199.47, 21.87, "Kaʻula Rock",           "United States", "United States", "NWHI",              0.05),
    (193.80, 23.57, "Nihoa",                 "United States", "United States", "NWHI",              0.07),
    (191.75, 23.57, "Necker Island (Mokumanamana)", "United States", "United States", "NWHI",      0.07),
    (189.49, 23.77, "French Frigate Shoals", "United States", "United States", "NWHI",              0.25),
    (186.60, 25.42, "Gardner Pinnacles",     "United States", "United States", "NWHI",              0.07),
    (183.93, 25.46, "Maro Reef",             "United States", "United States", "NWHI",              0.10),
    (182.63, 25.42, "Laysan Island",         "United States", "United States", "NWHI",              0.12),
    (181.75, 25.77, "Lisianski Island",      "United States", "United States", "NWHI",              0.10),
    (180.08, 27.83, "Pearl and Hermes Atoll","United States", "United States", "NWHI",              0.20),
    (177.38, 28.21, "Midway Atoll",          "United States", "United States", "NWHI",              0.15),
    (174.12, 28.41, "Kure Atoll",            "United States", "United States", "NWHI",              0.12),
    # ── Johnston & Wake ───────────────────────────────────────────────────────
    (190.52, 16.73, "Johnston Atoll",        "United States", "United States", "US Pacific Islands", 0.15),
    (166.62, 19.29, "Wake Island",           "United States", "United States", "US Pacific Islands", 0.10),
    # ── Other US Pacific unincorporated islands ───────────────────────────────
    (197.97,  5.87, "Palmyra Atoll",         "United States", "United States", "US Pacific Islands", 0.12),
    (202.10,  6.39, "Kingman Reef",          "United States", "United States", "US Pacific Islands", 0.10),
    (200.05, -0.37, "Jarvis Island",         "United States", "United States", "US Pacific Islands", 0.08),
    (183.64,  0.81, "Howland Island",        "United States", "United States", "US Pacific Islands", 0.07),
    (183.52,  0.19, "Baker Island",          "United States", "United States", "US Pacific Islands", 0.07),
    # ── Guam & CNMI ──────────────────────────────────────────────────────────
    (144.79, 13.46, "Guam",                  "Guam",          "United States", "Mariana Islands",    0.25),
    (145.75, 15.19, "Rota",                  "Northern Mariana Islands", "United States", "Mariana Islands", 0.15),
    (145.65, 14.53, "Aguijan",               "Northern Mariana Islands", "United States", "Mariana Islands", 0.08),
    (145.55, 14.99, "Tinian",                "Northern Mariana Islands", "United States", "Mariana Islands", 0.15),
    (145.67, 15.19, "Saipan",                "Northern Mariana Islands", "United States", "Mariana Islands", 0.20),
    (145.83, 16.36, "Anatahan",              "Northern Mariana Islands", "United States", "Mariana Islands", 0.08),
    (146.87, 17.67, "Agrihan",               "Northern Mariana Islands", "United States", "Mariana Islands", 0.08),
    (145.76, 18.13, "Pagan",                 "Northern Mariana Islands", "United States", "Mariana Islands", 0.10),
    (144.90, 20.55, "Farallon de Pajaros",   "Northern Mariana Islands", "United States", "Mariana Islands", 0.07),
    # ── Marshall Islands (selection) ─────────────────────────────────────────
    (171.37,  7.09, "Kwajalein Atoll",       "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.50),
    (167.48,  8.72, "Bikini Atoll",          "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.30),
    (166.88,  9.15, "Enewetak Atoll",        "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.25),
    (169.77, 11.35, "Rongelap Atoll",        "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.25),
    (172.10,  6.97, "Maloelap Atoll",        "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.20),
    (171.08,  5.59, "Jaluit Atoll",          "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.30),
    (171.71,  7.47, "Wotje Atoll",           "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.20),
    (172.33,  9.43, "Ailuk Atoll",           "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.15),
    (172.80,  5.87, "Arno Atoll",            "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.20),
    (171.38,  4.57, "Ebon Atoll",            "Marshall Islands", "Marshall Islands", "Marshall Islands", 0.15),
    # ── FSM ──────────────────────────────────────────────────────────────────
    (158.23,  6.93, "Pohnpei",               "Federated States of Micronesia", "Federated States of Micronesia", "Micronesia", 0.20),
    (151.85,  7.45, "Chuuk (Truk) Lagoon",   "Federated States of Micronesia", "Federated States of Micronesia", "Micronesia", 0.30),
    (138.13,  9.53, "Yap",                   "Federated States of Micronesia", "Federated States of Micronesia", "Micronesia", 0.20),
    (163.03,  5.33, "Kosrae",                "Federated States of Micronesia", "Federated States of Micronesia", "Micronesia", 0.12),
    # ── Palau ─────────────────────────────────────────────────────────────────
    (134.49,  7.35, "Babeldaob",             "Palau", "Palau", "Palau", 0.20),
    (134.46,  7.34, "Koror",                 "Palau", "Palau", "Palau", 0.08),
    (134.08,  5.34, "Angaur",                "Palau", "Palau", "Palau", 0.07),
    (134.16,  5.78, "Peleliu",               "Palau", "Palau", "Palau", 0.08),
    # ── Nauru ─────────────────────────────────────────────────────────────────
    (166.93,  0.53, "Nauru",                 "Nauru", "Nauru", "Micronesia", 0.08),
    # ── Kiribati (Gilbert) ────────────────────────────────────────────────────
    (173.02,  1.34, "Tarawa Atoll",          "Kiribati", "Kiribati", "Gilbert Islands", 0.15),
    (173.48,  3.37, "Marakei",               "Kiribati", "Kiribati", "Gilbert Islands", 0.07),
    (173.67,  3.47, "Abaiang",               "Kiribati", "Kiribati", "Gilbert Islands", 0.12),
    (172.63, -1.37, "Nonouti",               "Kiribati", "Kiribati", "Gilbert Islands", 0.15),
    # ── Kiribati (Line Islands) ───────────────────────────────────────────────
    (195.00,  2.80, "Fanning Island (Tabuaeran)", "Kiribati", "Kiribati", "Line Islands", 0.12),
    (202.87,  1.97, "Kiritimati (Christmas Island)", "Kiribati", "Kiribati", "Line Islands", 0.30),
    # ── Tuvalu ────────────────────────────────────────────────────────────────
    (179.20, -8.52, "Funafuti",              "Tuvalu", "Tuvalu", "Tuvalu", 0.15),
    # ── Tokelau ───────────────────────────────────────────────────────────────
    (172.52, -9.17, "Fakaofo",               "Tokelau", "New Zealand", "Tokelau", 0.07),
    (171.85, -9.38, "Nukunonu",              "Tokelau", "New Zealand", "Tokelau", 0.10),
    (172.30, -8.55, "Atafu",                 "Tokelau", "New Zealand", "Tokelau", 0.06),
    # ── American Samoa ────────────────────────────────────────────────────────
    (189.30,-14.28, "Tutuila",               "American Samoa", "United States", "Samoa", 0.15),
    (189.67,-11.05, "Swains Island",         "American Samoa", "United States", "Samoa", 0.06),
    (190.05,-14.21, "Manuʻa Islands",        "American Samoa", "United States", "Samoa", 0.20),
    # ── Samoa ─────────────────────────────────────────────────────────────────
    (188.23,-13.59, "Upolu",                 "Samoa", "Samoa", "Samoa", 0.20),
    (187.58,-13.59, "Savaiʻi",               "Samoa", "Samoa", "Samoa", 0.25),
    # ── Tonga ─────────────────────────────────────────────────────────────────
    (184.85,-21.13, "Tongatapu",             "Tonga", "Tonga", "Tonga", 0.20),
    (185.07,-18.65, "Haʻapai Group",         "Tonga", "Tonga", "Tonga", 0.40),
    (185.15,-15.57, "Vavaʻu Group",          "Tonga", "Tonga", "Tonga", 0.30),
    # ── Cook Islands ─────────────────────────────────────────────────────────
    (200.22,-21.23, "Rarotonga",             "Cook Islands", "New Zealand", "Cook Islands", 0.12),
    (200.15,-18.85, "Aitutaki",              "Cook Islands", "New Zealand", "Cook Islands", 0.10),
    # ── French Polynesia ─────────────────────────────────────────────────────
    (210.43,-17.53, "Tahiti",                "French Polynesia", "France", "Society Islands", 0.25),
    (210.77,-17.55, "Moorea",                "French Polynesia", "France", "Society Islands", 0.15),
    (211.90,-16.52, "Bora Bora",             "French Polynesia", "France", "Society Islands", 0.12),
    (221.53, -9.80, "Nuku Hiva",             "French Polynesia", "France", "Marquesas",       0.20),
    # ── Japan (major islands) ────────────────────────────────────────────────
    (135.50, 34.00, "Honshu",                "Japan", "Japan", "Japan",          3.00),
    (130.50, 33.50, "Kyushu",                "Japan", "Japan", "Japan",          1.20),
    (133.00, 34.30, "Shikoku",               "Japan", "Japan", "Japan",          0.80),
    (141.35, 42.80, "Hokkaido",              "Japan", "Japan", "Japan",          2.00),
    (127.80, 26.50, "Okinawa",               "Japan", "Japan", "Ryukyu Islands", 0.40),
    (124.15, 24.45, "Iriomote",              "Japan", "Japan", "Ryukyu Islands", 0.20),
    (123.79, 24.34, "Yonaguni",              "Japan", "Japan", "Ryukyu Islands", 0.10),
    (132.22, 33.87, "Tsushima",              "Japan", "Japan", "Japan",          0.20),
    (139.77, 27.09, "Izu Oshima",            "Japan", "Japan", "Izu Islands",    0.12),
    (142.19, 27.59, "Chichijima (Bonin)",    "Japan", "Japan", "Ogasawara Islands", 0.12),
    (141.28, 24.78, "Iwo Jima (Ioto)",       "Japan", "Japan", "Volcano Islands", 0.08),
    (153.98, 24.30, "Minami Torishima (Marcus Island)", "Japan", "Japan", "Japan", 0.07),
    # ── Taiwan ────────────────────────────────────────────────────────────────
    (121.00, 23.50, "Taiwan",                "Taiwan", "Taiwan", "Taiwan", 1.20),
    (119.55, 23.57, "Penghu (Pescadores)",   "Taiwan", "Taiwan", "Taiwan", 0.20),
    # ── Philippines (major) ──────────────────────────────────────────────────
    (121.77, 13.00, "Luzon",                 "Philippines", "Philippines", "Philippines", 3.00),
    (123.88, 11.20, "Visayas",               "Philippines", "Philippines", "Philippines", 2.50),
    (124.68,  8.02, "Mindanao",              "Philippines", "Philippines", "Philippines", 2.50),
    (120.04,  9.62, "Palawan",               "Philippines", "Philippines", "Philippines", 0.80),
    # ── PNG / Solomon / Vanuatu / Fiji ────────────────────────────────────────
    (147.00, -6.50, "Papua New Guinea",      "Papua New Guinea", "Papua New Guinea", "Melanesia", 5.00),
    (150.00, -5.50, "New Britain",           "Papua New Guinea", "Papua New Guinea", "Melanesia", 1.20),
    (155.60, -6.20, "Bougainville",          "Papua New Guinea", "Papua New Guinea", "Melanesia", 0.60),
    (160.00, -9.00, "Guadalcanal",           "Solomon Islands",  "Solomon Islands",  "Melanesia", 0.60),
    (168.32,-17.73, "Efate",                 "Vanuatu", "Vanuatu", "Melanesia", 0.25),
    (167.70,-15.37, "Espiritu Santo",        "Vanuatu", "Vanuatu", "Melanesia", 0.55),
    (165.50,-21.50, "Grande Terre (New Caledonia)", "New Caledonia", "France", "Melanesia", 0.80),
    (178.00,-17.80, "Viti Levu",             "Fiji", "Fiji", "Melanesia", 0.40),
    (179.57,-17.70, "Vanua Levu",            "Fiji", "Fiji", "Melanesia", 0.40),
]


# Download helpers 

def download_ne_data(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    for name, url in NE_SOURCES.items():
        dest = data_dir / f"ne_10m_{name}"
        if dest.exists() and list(dest.glob("*.shp")):
            print(f"  [cache] {name}")
            continue
        zip_path = data_dir / f"ne_10m_{name}.zip"
        print(f"  Downloading {name} …", end=" ", flush=True)
        try:
            urllib.request.urlretrieve(url, zip_path)
        except Exception as e:
            print(f"\n  ERROR: {e}")
            print(f"  Download manually from: {url}")
            print(f"  Extract to: {dest}/")
            sys.exit(1)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(dest)
        zip_path.unlink()
        print("done")


def download_osm_land(data_dir: Path):
    dest_dir = data_dir / OSM_LAND_DIR
    shp_path = data_dir / OSM_LAND_DIR / OSM_LAND_SHP
    if shp_path.exists():
        print(f"  [cache] OSM land polygons")
        return
    dest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = data_dir / "osm_land.zip"
    print(f"  Downloading OSM land polygons (~700 MB) …")
    print(f"  URL: {OSM_LAND_URL}")
    print(f"  This may take several minutes on a slow connection.")
    try:
        def progress(block, block_size, total):
            if total > 0:
                pct = block * block_size / total * 100
                print(f"\r    {min(pct,100):.0f}%", end="", flush=True)
        urllib.request.urlretrieve(OSM_LAND_URL, zip_path, reporthook=progress)
        print()
    except Exception as e:
        print(f"\n  ERROR downloading OSM land: {e}")
        print(f"  Download manually from: {OSM_LAND_URL}")
        print(f"  Extract so that the .shp is at: {data_dir / OSM_LAND_DIR / OSM_LAND_SHP}")
        print(f"  Then re-run with --osm")
        return
    print(f"  Extracting …", end=" ", flush=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest_dir)
    zip_path.unlink()
    print("done")


# Geometry helpers 

def shift_geom_360(geom):
    """Shift Shapely geometry from ±180 to 0–360 longitude."""
    if geom is None or geom.is_empty:
        return geom
    from shapely.ops import transform as shp_t
    try:
        return shp_t(lambda x, y: (np.asarray(x) % 360, np.asarray(y)), geom)
    except Exception:
        return geom


def densify_ring(coords, spacing):
    pts = []
    for i in range(len(coords) - 1):
        x0, y0 = coords[i]; x1, y1 = coords[i + 1]
        n = max(2, int(np.hypot(x1 - x0, y1 - y0) / spacing))
        pts.extend(zip(np.linspace(x0, x1, n, endpoint=False),
                       np.linspace(y0, y1, n, endpoint=False)))
    return pts


def densify_polygon(poly, spacing=COAST_SAMPLE_DEG):
    pts = densify_ring(list(poly.exterior.coords), spacing)
    for ring in poly.interiors:
        pts.extend(densify_ring(list(ring.coords), spacing))
    return np.array(pts, dtype=np.float32) if pts else np.empty((0, 2), dtype=np.float32)


# ── Named-island matching ─────────────────────────────────────────────────────

def build_named_index():
    return [
        {"lon": r[0], "lat": r[1], "name": r[2], "country": r[3],
         "sovereign": r[4], "island_group": r[5], "radius": r[6]}
        for r in NAMED_ISLANDS
    ]


def match_named(cx, cy, named_index):
    """Return closest named entry within its radius, or None."""
    best, best_d = None, 1e9
    for e in named_index:
        d = np.hypot(cx - e["lon"], cy - e["lat"])
        if d <= e["radius"] and d < best_d:
            best_d = d; best = e
    return best


# ── Load land features ────────────────────────────────────────────────────────

def load_land_features(data_dir: Path, use_osm: bool = False):
    """
    Build named land polygon features for the region.

    Geometry sources (in loading order, deduplication by centroid):
      1. NE minor islands  — island-level names; good coverage of named Pacific islands
      2. NE reefs          — reef/atoll structures, including NWHI features that
                             are absent from the land/minor_islands layers
      3. NE countries      — country-level fallback for large land masses
      4. OSM land polygons — (optional, --osm flag) finest resolution available;
                             catches tiny exposed rocks NE misses entirely

    Named island table is applied as a centroid-based override at every layer.
    feature_type column: "land" / "reef" / "osm"
    """
    import geopandas as gpd
    from shapely.geometry import box as shp_box
    clip_box    = shp_box(LON_MIN, LAT_MIN, LON_MAX, LAT_MAX)
    named_index = build_named_index()

    features = []
    all_pts  = []
    all_fids = []
    feat_id  = 0

    def add(poly, name, country, sovereign, group, source, ftype="land"):
        nonlocal feat_id
        pts = densify_polygon(poly)
        if len(pts) == 0:
            return
        cx, cy = poly.centroid.x, poly.centroid.y
        features.append({
            "id": feat_id, "name": name, "country": country,
            "sovereign": sovereign, "island_group": group,
            "feature_type": ftype,
            "source": source,
            "approx_lon_center": round(float(cx), 4),
            "approx_lat_center": round(float(cy), 4),
        })
        all_pts.append(pts)
        all_fids.extend([feat_id] * len(pts))
        feat_id += 1

    def clip_polys(geom):
        """Clip geometry to region, return list of Polygon."""
        if geom is None or geom.is_empty:
            return []
        try:
            cl = geom.intersection(clip_box)
        except Exception:
            return []
        if cl.is_empty:
            return []
        if cl.geom_type == "Polygon":
            return [cl]
        if cl.geom_type == "MultiPolygon":
            return list(cl.geoms)
        return []

    # ── Layer 1: NE minor islands ─────────────────────────────────────────────
    mi_path = data_dir / "ne_10m_minor_islands" / "ne_10m_minor_islands.shp"
    minor_centroids = set()   # (round2, round2) to avoid double-counting

    if mi_path.exists():
        print("  NE minor islands …")
        mi = gpd.read_file(mi_path)
        mi["geom360"] = mi.geometry.apply(shift_geom_360)
        name_col = next((c for c in ["name", "NAME", "Name"] if c in mi.columns), None)

        for _, row in mi.iterrows():
            for poly in clip_polys(row["geom360"]):
                if poly.area < 1e-9:
                    continue
                cx, cy = poly.centroid.x, poly.centroid.y
                ck = (round(cx, 2), round(cy, 2))
                minor_centroids.add(ck)

                named = match_named(cx, cy, named_index)
                if named:
                    add(poly, named["name"], named["country"],
                        named["sovereign"], named["island_group"],
                        "named_table+minor_islands")
                else:
                    raw = str(row[name_col]).strip() if name_col else ""
                    iname = raw if raw and raw.lower() not in ("nan", "", "none") \
                            else f"Island ({cx:.2f}°E, {cy:.2f}°N)"
                    add(poly, iname, "Unknown", "Unknown", "", "ne_minor_islands")

        print(f"    {feat_id} features after minor islands")

    # ── Layer 2: NE reefs ─────────────────────────────────────────────────────
    # ne_10m_reefs covers reef structures including atoll rims that appear as
    # LineString or Polygon geometry.  Many NWHI features (French Frigate Shoals,
    # Pearl & Hermes, Maro Reef, Gardner Pinnacles, Kure) are in this dataset
    # even when absent from the land/minor_islands layers.
    reef_path = data_dir / "ne_10m_reefs" / "ne_10m_reefs.shp"
    if reef_path.exists():
        print("  NE reefs …")
        reefs = gpd.read_file(reef_path)
        reefs["geom360"] = reefs.geometry.apply(shift_geom_360)
        reef_name_col = next((c for c in ["name","NAME","Name"] if c in reefs.columns), None)
        n_reef = 0

        for _, row in reefs.iterrows():
            geom = row.get("geom360")
            if geom is None or geom.is_empty:
                continue
            # NE reefs can be LineString or Polygon; buffer lines to tiny polygons
            if geom.geom_type in ("LineString", "MultiLineString"):
                try:
                    geom = geom.buffer(0.001)   # ~100 m buffer to make a polygon
                except Exception:
                    continue
            for poly in clip_polys(geom):
                if poly.area < 1e-10:
                    continue
                cx, cy = poly.centroid.x, poly.centroid.y
                ck = (round(cx, 2), round(cy, 2))
                if ck in minor_centroids:
                    continue   # already covered
                minor_centroids.add(ck)  # register so countries layer skips it

                named = match_named(cx, cy, named_index)
                if named:
                    add(poly, named["name"], named["country"],
                        named["sovereign"], named["island_group"],
                        "named_table+reefs", ftype="reef")
                else:
                    raw = str(row[reef_name_col]).strip() if reef_name_col else ""
                    rname = raw if raw and raw.lower() not in ("nan","","none")                             else f"Reef ({cx:.2f}°E, {cy:.2f}°N)"
                    add(poly, rname, "Unknown", "Unknown", "", "ne_reefs", ftype="reef")
                n_reef += 1

        print(f"    {n_reef} reef features added  ({feat_id} total so far)")
    else:
        print("  WARNING: ne_10m_reefs not found — NWHI atolls may be missing")
        print("           Run again; it should have been downloaded automatically.")

    # ── Layer 3: NE countries (polygon-level) ─────────────────────────────────
    print("  NE countries …")
    cntry_path = data_dir / "ne_10m_countries" / "ne_10m_admin_0_countries.shp"
    countries = gpd.read_file(cntry_path)
    countries["geom360"] = countries.geometry.apply(shift_geom_360)

    for _, crow in countries.iterrows():
        country   = str(crow.get("NAME",      crow.get("ADMIN",     "Unknown")))
        sovereign = str(crow.get("SOVEREIGNT", country))

        for poly in clip_polys(crow["geom360"]):
            if poly.area < 1e-10:
                continue
            cx, cy = poly.centroid.x, poly.centroid.y
            ck = (round(cx, 2), round(cy, 2))
            if ck in minor_centroids:
                continue

            named = match_named(cx, cy, named_index)
            if named:
                add(poly, named["name"], named["country"],
                    named["sovereign"], named["island_group"],
                    "named_table+countries", ftype="land")
            else:
                add(poly, country, country, sovereign, "", "ne_countries", ftype="land")

    print(f"    {feat_id} total features after countries layer")

    # ── Layer 4: OSM land polygons (optional, --osm flag) ─────────────────────
    # Much finer resolution than NE; captures tiny exposed rocks/islets.
    # Skipped by default because the download is ~700 MB.
    if use_osm:
        osm_shp = data_dir / OSM_LAND_DIR / OSM_LAND_SHP
        if osm_shp.exists():
            print("  OSM land polygons (this may take a few minutes to load) …")
            # OSM uses ±180 lon, so load in two bbox passes:
            #   Pass 1: lon 100–180E   (western Pacific / Indian Ocean)
            #   Pass 2: lon -180 to -110W = 180–250E  (central/eastern Pacific)
            osm_e = gpd.read_file(osm_shp, bbox=(100,  LAT_MIN, 180,  LAT_MAX))
            osm_w = gpd.read_file(osm_shp, bbox=(-180, LAT_MIN, -110, LAT_MAX))
            osm_all = pd.concat([osm_e, osm_w], ignore_index=True)
            osm_all["geom360"] = osm_all.geometry.apply(shift_geom_360)

            n_osm = 0
            for geom in osm_all["geom360"]:
                for poly in clip_polys(geom):
                    if poly.area < 1e-10:
                        continue
                    cx, cy = poly.centroid.x, poly.centroid.y
                    ck = (round(cx, 2), round(cy, 2))
                    if ck in minor_centroids:
                        continue   # already covered by higher-priority layers
                    minor_centroids.add(ck)

                    named = match_named(cx, cy, named_index)
                    if named:
                        add(poly, named["name"], named["country"],
                            named["sovereign"], named["island_group"],
                            "named_table+osm", ftype="osm")
                    else:
                        add(poly, f"Land ({cx:.2f}°E, {cy:.2f}°N)",
                            "Unknown", "Unknown", "", "osm", ftype="osm")
                    n_osm += 1

            print(f"    {n_osm} OSM features added  ({feat_id} total)")
        else:
            print("  WARNING: OSM land polygons not found at expected path.")
            print(f"           Expected: {data_dir / OSM_LAND_DIR / OSM_LAND_SHP}")
            print("           Re-run with --osm to trigger download.")

    if not features:
        raise RuntimeError(
            "No land features loaded. Check that Natural Earth data downloaded correctly."
        )

    coast_pts    = np.vstack(all_pts).astype(np.float32)
    feat_ids_arr = np.array(all_fids, dtype=np.int32)
    lookup_df    = pd.DataFrame(features)

    print(f"  → {len(lookup_df):,} features, {len(coast_pts):,} coastline sample points")
    return coast_pts, feat_ids_arr, lookup_df


# ── Raster computation ────────────────────────────────────────────────────────

def build_raster(coast_pts, feat_ids, resolution, output_dir, workers, chunk_rows):
    from scipy.spatial import KDTree

    lons     = np.arange(LON_MIN + resolution / 2, LON_MAX, resolution, dtype=np.float32)
    lats_asc = np.arange(LAT_MIN + resolution / 2, LAT_MAX, resolution, dtype=np.float32)
    n_lon, n_lat = len(lons), len(lats_asc)
    lats_raster  = lats_asc[::-1].copy()   # N→S for raster

    print(f"  Grid: {n_lon:,} × {n_lat:,} = {n_lon*n_lat/1e6:.1f}M cells")
    print(f"  Est. output RAM: {n_lon*n_lat*8/1e9:.1f} GB (two float32 arrays)")

    # Memory-mapped temp files — safe for high-res runs
    dist_mm = np.lib.format.open_memmap(
        output_dir / "_dist_tmp.npy", mode="w+",
        dtype=np.float32, shape=(n_lat, n_lon))
    id_mm = np.lib.format.open_memmap(
        output_dir / "_id_tmp.npy", mode="w+",
        dtype=np.float32, shape=(n_lat, n_lon))
    dist_mm[:] = -9999.0
    id_mm[:]   = -1.0

    print("  Building KD-tree …", end=" ", flush=True)
    lon_r = np.radians(coast_pts[:, 0].astype(np.float64))
    lat_r = np.radians(coast_pts[:, 1].astype(np.float64))
    xyz = np.column_stack([
        np.cos(lat_r) * np.cos(lon_r),
        np.cos(lat_r) * np.sin(lon_r),
        np.sin(lat_r),
    ])
    tree = KDTree(xyz, leafsize=32)
    print(f"done ({len(xyz):,} pts)")

    t0 = time.time()
    for c0 in range(0, n_lat, chunk_rows):
        c1 = min(c0 + chunk_rows, n_lat)
        chunk_lats = lats_raster[c0:c1]

        lat_g, lon_g = np.meshgrid(chunk_lats, lons, indexing="ij")
        lr = np.radians(lat_g.ravel().astype(np.float64))
        lo = np.radians(lon_g.ravel().astype(np.float64))
        qxyz = np.column_stack([
            np.cos(lr) * np.cos(lo),
            np.cos(lr) * np.sin(lo),
            np.sin(lr),
        ])

        chord, nn = tree.query(qxyz, workers=workers)
        angles = 2.0 * np.arcsin(np.clip(chord / 2.0, 0, 1))
        dist_m = (EARTH_R_M * angles).astype(np.float32)

        rows = c1 - c0
        dist_mm[c0:c1, :] = dist_m.reshape(rows, n_lon)
        id_mm[c0:c1, :]   = feat_ids[nn].astype(np.float32).reshape(rows, n_lon)

        elapsed = time.time() - t0
        pct = c1 / n_lat
        eta = elapsed / pct * (1 - pct) if pct > 0 else 0
        print(f"  {c1}/{n_lat} rows ({pct*100:.0f}%)  {elapsed:.0f}s  ~{eta:.0f}s left")

    # On-land cells: dist < 500 m → set to 0
    dist_mm[dist_mm < 500] = 0.0
    dist_mm.flush(); id_mm.flush()
    print(f"  Done in {time.time()-t0:.0f}s")
    return dist_mm, id_mm, lons, lats_raster


# ── Output writers ────────────────────────────────────────────────────────────

def write_geotiff(dist_mm, id_mm, lons, lats_raster, resolution, output_dir):
    import rasterio
    from rasterio.transform import from_bounds
    from rasterio.crs import CRS

    n_lat, n_lon = dist_mm.shape
    out_path  = output_dir / "distance_to_land.tif"
    transform = from_bounds(LON_MIN, LAT_MIN, LON_MAX, LAT_MAX, n_lon, n_lat)

    # rasterio requires a single dtype for the whole file.
    # Both bands written as float32.  Feature IDs are small integers (<< 16.7M)
    # that round-trip exactly in float32.
    # When reading: feat_ids = src.read(2).astype(int)
    with rasterio.open(
        out_path, "w",
        driver="GTiff",
        height=n_lat, width=n_lon,
        count=2,
        dtype="float32",
        crs=CRS.from_epsg(4326),
        transform=transform,
        compress="lzw",
        tiled=True,
        blockxsize=256, blockysize=256,
        nodata=-9999.0,
    ) as dst:
        CHUNK = 256
        for r0 in range(0, n_lat, CHUNK):
            r1 = min(r0 + CHUNK, n_lat)
            win = rasterio.windows.Window(0, r0, n_lon, r1 - r0)
            dst.write(dist_mm[r0:r1, :], 1, window=win)
            dst.write(id_mm[r0:r1, :],   2, window=win)

        dst.update_tags(1, description="Distance to nearest land (metres); 0 = on land")
        dst.update_tags(2, description="Feature ID — join to land_lookup.csv; cast to int when reading")
        dst.update_tags(
            REGION=f"Lon {LON_MIN}-{LON_MAX}E Lat {LAT_MIN}-{LAT_MAX}N",
            RESOLUTION=f"{resolution} degrees",
            SOURCE="Natural Earth 10m + named island table v2",
            DATUM="WGS84 EPSG:4326; longitudes in 0-360 convention",
        )

    print(f"  GeoTIFF: {out_path}  ({out_path.stat().st_size/1e6:.0f} MB)")


def write_netcdf(dist_mm, id_mm, lons, lats_raster, output_dir):
    try:
        import netCDF4 as nc4
    except ImportError:
        print("  netCDF4 not installed — skipping (pip install netCDF4)")
        return

    n_lat, n_lon = dist_mm.shape
    out_path = output_dir / "distance_to_land.nc"
    CHUNK = 256

    with nc4.Dataset(out_path, "w", format="NETCDF4") as ds:
        ds.title  = "Distance to nearest land — Pacific/Indo-Pacific v2"
        ds.source = "Natural Earth 10m + named island table, build_distance_raster.py v2"
        ds.Conventions = "CF-1.8"
        ds.note   = "Longitudes in 0-360 convention."

        ds.createDimension("lat", n_lat)
        ds.createDimension("lon", n_lon)

        lv = ds.createVariable("lat", "f4", ("lat",))
        lv.units = "degrees_north"; lv[:] = lats_raster

        lov = ds.createVariable("lon", "f4", ("lon",))
        lov.units = "degrees_east"; lov[:] = lons

        dv = ds.createVariable("distance_m", "f4", ("lat", "lon"),
                               zlib=True, complevel=4, fill_value=-9999.0)
        dv.units = "m"; dv.long_name = "Distance to nearest land (0 = on land)"
        for r0 in range(0, n_lat, CHUNK):
            r1 = min(r0 + CHUNK, n_lat)
            dv[r0:r1, :] = dist_mm[r0:r1, :]

        iv = ds.createVariable("land_feature_id", "i4", ("lat", "lon"),
                               zlib=True, complevel=4, fill_value=-1)
        iv.long_name = "Nearest land feature ID (join to land_lookup.csv)"
        for r0 in range(0, n_lat, CHUNK):
            r1 = min(r0 + CHUNK, n_lat)
            iv[r0:r1, :] = id_mm[r0:r1, :].astype(np.int32)

    print(f"  NetCDF:  {out_path}  ({out_path.stat().st_size/1e6:.0f} MB)")


def write_lookup(lookup_df, output_dir):
    out = output_dir / "land_lookup.csv"
    lookup_df.to_csv(out, index=False)
    print(f"  Lookup:  {out}  ({len(lookup_df):,} features)")

    # Print summary of named features for verification
    named = lookup_df[lookup_df["source"].str.contains("named_table")]
    print(f"           ({len(named):,} features matched to named island table)")
    hi = lookup_df[lookup_df["island_group"].isin(["Hawaiian Islands", "NWHI"])]
    if len(hi):
        print(f"           Hawaiian Islands / NWHI features:")
        for _, r in hi.iterrows():
            print(f"             id={r['id']:4d}  {r['name']:<40s}  ({r['approx_lon_center']:.2f}°E, {r['approx_lat_center']:.2f}°N)")


def write_overrides_template(lookup_df, output_dir):
    """Write editable override CSV for features that still have generic names."""
    out = output_dir / "island_name_overrides.csv"
    if out.exists():
        print(f"  Overrides: {out} (already exists, not overwriting)")
        return

    generic = lookup_df[
        lookup_df["source"].str.contains("ne_countries") &
        ~lookup_df["source"].str.contains("named_table")
    ][["id", "name", "country", "sovereign", "island_group",
       "approx_lon_center", "approx_lat_center"]].copy()
    generic["new_name"]         = ""
    generic["new_country"]      = ""
    generic["new_island_group"] = ""
    generic["notes"]            = ""
    generic.to_csv(out, index=False)
    print(f"  Overrides: {out}  ({len(generic):,} features needing review)")
    print(f"    Fill in 'new_name' etc., then run: python output/post_patch_names.py")


def write_helper_scripts(output_dir):
    # post_patch_names.py
    patch = '''\
"""
post_patch_names.py  — re-apply island_name_overrides.csv to land_lookup.csv
Run after editing the overrides file; no need to recompute distances.
Usage: python post_patch_names.py [--output-dir ./output]
"""
import argparse, pandas as pd
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--output-dir", default="./output")
args = ap.parse_args()
out = Path(args.output_dir)

lookup   = pd.read_csv(out / "land_lookup.csv")
override = pd.read_csv(out / "island_name_overrides.csv")
patched  = 0
for _, row in override.iterrows():
    mask = lookup["id"] == row["id"]
    if not mask.any(): continue
    if pd.notna(row.get("new_name")) and str(row["new_name"]).strip():
        lookup.loc[mask, "name"] = str(row["new_name"]).strip(); patched += 1
    if pd.notna(row.get("new_country")) and str(row["new_country"]).strip():
        lookup.loc[mask, "country"] = str(row["new_country"]).strip()
    if pd.notna(row.get("new_island_group")) and str(row["new_island_group"]).strip():
        lookup.loc[mask, "island_group"] = str(row["new_island_group"]).strip()
lookup.to_csv(out / "land_lookup.csv", index=False)
print(f"Patched {patched} features -> {out / 'land_lookup.csv'}")
'''
    (output_dir / "post_patch_names.py").write_text(patch)

    # quickstart_python.py
    pyqs = '''\
"""
quickstart_python.py — load and explore the distance-to-land raster (v2)
pip install rasterio xarray numpy pandas matplotlib
"""
import numpy as np, pandas as pd, matplotlib.pyplot as plt, rasterio

with rasterio.open("output/distance_to_land.tif") as src:
    dist_m   = src.read(1)
    feat_ids = src.read(2).astype(np.int32)   # cast band 2 back to int
    T = src.transform
n_lat, n_lon = dist_m.shape
lons = T.c + T.a * (np.arange(n_lon) + 0.5)
lats = T.f + T.e * (np.arange(n_lat) + 0.5)

lookup = pd.read_csv("output/land_lookup.csv").set_index("id")

def query(lon360, lat):
    col = np.clip(int((lon360 - lons[0]) / T.a), 0, n_lon-1)
    row = np.clip(int((lats[0] - lat)    / abs(T.e)), 0, n_lat-1)
    fid  = feat_ids[row, col]
    info = lookup.loc[fid] if fid in lookup.index else None
    name  = info["name"]         if info is not None else "?"
    cntry = info["country"]      if info is not None else "?"
    grp   = info.get("island_group","") if info is not None else ""
    print(f"  ({lon360:6.2f}E, {lat:5.2f}N)  {dist_m[row,col]/1000:7.1f} km  ->  {name}  [{cntry}]  {grp}")

print("-- Hawaiian Islands & Pacific test points --")
query(202.08, 21.47)  # Oahu
query(204.53, 19.70)  # Hawaii (Big Island)
query(203.48, 20.80)  # Maui
query(177.38, 28.21)  # Midway Atoll
query(174.12, 28.41)  # Kure Atoll
query(180.08, 27.83)  # Pearl and Hermes Atoll
query(186.60, 25.42)  # Gardner Pinnacles
query(189.49, 23.77)  # French Frigate Shoals
query(190.52, 16.73)  # Johnston Atoll
query(166.62, 19.29)  # Wake Island
query(165.00, 20.00)  # open ocean

dist_km = np.where(dist_m > 0, dist_m/1000, np.nan)
fig, ax = plt.subplots(figsize=(16,5))
im = ax.imshow(dist_km, extent=[lons[0], lons[-1], lats[-1], lats[0]],
               origin="upper", cmap="Blues", vmin=0,
               vmax=np.nanpercentile(dist_km, 99), aspect="auto")
plt.colorbar(im, ax=ax, label="km to land")
ax.set_title("Distance to nearest land — Pacific/Indo-Pacific (v2)")
plt.tight_layout(); plt.savefig("distance_map.png", dpi=150); plt.show()
'''
    (output_dir / "quickstart_python.py").write_text(pyqs)

    # quickstart.R
    rqs = '''\
# quickstart.R (v2)
# install.packages(c("terra","ggplot2","dplyr"))
library(terra); library(ggplot2); library(dplyr)

r      <- rast("output/distance_to_land.tif")
names(r) <- c("distance_m", "land_feature_id")
lookup <- read.csv("output/land_lookup.csv")

query <- function(lon360, lat) {
  pt   <- vect(matrix(c(lon360, lat), ncol=2), crs="+proj=longlat +datum=WGS84")
  vals <- extract(r, pt)
  fid  <- as.integer(round(vals$land_feature_id))
  info <- lookup[lookup$id == fid, ]
  cat(sprintf("(%6.2fE, %5.2fN)  %7.1f km  ->  %-35s [%s] %s\\n",
    lon360, lat, vals$distance_m/1000,
    if(nrow(info)>0) info$name[1] else "?",
    if(nrow(info)>0) info$country[1] else "?",
    if(nrow(info)>0) info$island_group[1] else ""))
}

cat("-- Hawaiian Islands & Pacific test points --\\n")
query(202.08, 21.47); query(203.48, 20.80); query(204.53, 19.70)
query(177.38, 28.21); query(174.12, 28.41); query(190.52, 16.73)
query(166.62, 19.29); query(165.00, 20.00)

sub <- spatSample(r[["distance_m"]], 400000, "regular", as.df=TRUE, xy=TRUE)
names(sub) <- c("lon","lat","dist_m")
sub$dist_km <- sub$dist_m / 1000
sub <- sub[!is.na(sub$dist_km) & sub$dist_km > 0, ]
ggplot(sub, aes(lon, lat, fill=dist_km)) +
  geom_raster() +
  scale_fill_gradientn(colours=c("white","#c6dbef","#2171b5","#08306b"),
                       name="km", na.value="grey70") +
  coord_equal() +
  labs(title="Distance to nearest land (v2)", x="Lon (0-360E)", y="Lat (N)") +
  theme_minimal()
ggsave("distance_map.png", width=14, height=5, dpi=150)
'''
    (output_dir / "quickstart.R").write_text(rqs)
    print(f"  Helper scripts written to {output_dir}/")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Distance-to-land raster v2 — with named Pacific islands.")
    ap.add_argument("--resolution",  type=float, default=DEFAULT_RES,
                    help="Grid resolution in degrees (default 0.01 = ~1 km)")
    ap.add_argument("--workers",     type=int,   default=4,
                    help="KD-tree query threads (default 4)")
    ap.add_argument("--chunk-rows",  type=int,   default=100,
                    help="Lat rows per chunk (lower = less RAM)")
    ap.add_argument("--data-dir",    default="./data",
                    help="Cache directory for downloaded datasets")
    ap.add_argument("--output-dir",  default="./output",
                    help="Output directory")
    ap.add_argument("--no-netcdf",   action="store_true",
                    help="Skip NetCDF output")
    ap.add_argument("--osm",         action="store_true",
                    help="Download and use OSM land polygons (~700 MB) for finest resolution")
    args = ap.parse_args()

    data_dir   = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    n_lon = int((LON_MAX - LON_MIN) / args.resolution)
    n_lat = int((LAT_MAX - LAT_MIN) / args.resolution)

    print("=" * 62)
    print("  Distance-to-Land Raster  v3  (named islands + reef layer)")
    print(f"  Region  : Lon {LON_MIN}–{LON_MAX}°E, Lat {LAT_MIN}–{LAT_MAX}°N")
    print(f"  Res     : {args.resolution}° (~{args.resolution*111:.0f} km at equator)")
    print(f"  Grid    : {n_lon:,} × {n_lat:,} = {n_lon*n_lat/1e6:.1f}M cells")
    print(f"  Workers : {args.workers}")
    print("=" * 62)

    print("\n[1/4] Natural Earth data …")
    download_ne_data(data_dir)
    if args.osm:
        download_osm_land(data_dir)

    print("\n[2/4] Building land features …")
    coast_pts, feat_ids, lookup_df = load_land_features(data_dir, use_osm=args.osm)

    print("\n[3/4] Computing distances …")
    dist_mm, id_mm, lons, lats_raster = build_raster(
        coast_pts, feat_ids, args.resolution,
        output_dir, args.workers, args.chunk_rows)

    print("\n[4/4] Writing outputs …")
    write_lookup(lookup_df, output_dir)
    write_geotiff(dist_mm, id_mm, lons, lats_raster, args.resolution, output_dir)
    if not args.no_netcdf:
        write_netcdf(dist_mm, id_mm, lons, lats_raster, output_dir)
    write_overrides_template(lookup_df, output_dir)
    write_helper_scripts(output_dir)

    for tmp in ["_dist_tmp.npy", "_id_tmp.npy"]:
        p = output_dir / tmp
        if p.exists(): p.unlink()

    print("\n✓  Complete!")
    print(f"\n  Files in {output_dir}/:")
    for f in sorted(output_dir.iterdir()):
        print(f"    {f.name:50s}  {f.stat().st_size/1e6:6.1f} MB")
    print("""
  Verify island names:
    python output/quickstart_python.py
    -- or --
    source("output/quickstart.R")

  Fix any remaining generic names:
    edit  output/island_name_overrides.csv
    run   python output/post_patch_names.py
""")


if __name__ == "__main__":
    main()
