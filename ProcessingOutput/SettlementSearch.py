# =============================================================================
# Settlement Search 
# Processes all species × year × region zarr outputs from the simulation loop.
# =============================================================================

import numpy as np
import pandas as pd
import xarray as xr
import rasterio
from pathlib import Path
import multiprocessing
import logging
import sys
import traceback
from os import path

# =============================================================================
# Species naming
# =============================================================================

SPECIES_CONFIG = {
    "acanthurus": {
        "output_genus": "Acanthurus",
        "csv_genus":    "acanthurus",
        "csv_prefix":   "Anigrofuscus",
        "csv_format":   "merged",   
        "lifehistory":  "pld80_depth60_NovDec_1218_ebbtides_alllunar",
        "regions":      ["gloss", "noaa"],
        "AGE_MIN":      30,    # days — pre-settlement minimum
        "AGE_MAX":      80,    # days — PLD maximum
    },
    "chaetodon": {
        "output_genus": "Chaetodon",
        "csv_genus":    "chaetodon",
        "csv_prefix":   "Clunula",
        "csv_format":   "releasefrom",   
        "lifehistory":  "pld57_depth20_MarJul_beforesunset_alltide_beforefullmoon",
        "regions":      ["hawaii", "south", "west"],
        "AGE_MIN":      20,
        "AGE_MAX":      57,
    },
    "heterocentrotus": {
        "output_genus": "Heterocentrotus",
        "csv_genus":    "heterocentrotus",
        "csv_prefix":   "Hmammilatus",
        "csv_format":   "merged",   
        "lifehistory":  "pld64_depth20_JulDec_night214_lowtide_newfullmoon",
        "regions":      ["gloss", "noaa"],
        "AGE_MIN":      38,
        "AGE_MAX":      64,
    },
    "echinometra": {
        "output_genus": "Echinometra",
        "csv_genus":    "echinometra",
        "csv_prefix":   "Emathaei",
        "csv_format":   "releasefrom",   
        "lifehistory":  "pld176_depth2_MayDec_6am8pm_alltide_alllunar",
        "regions":      ["hawaii", "south", "west"],
        "AGE_MIN":      24,
        "AGE_MAX":      176,
    },
    "caranx": {
        "output_genus": "Caranx",
        "csv_genus":    "caranx",
        "csv_prefix":   "caranx",
        "csv_format":   "releasefrom",   
        "lifehistory":  "pld140_depth20_AprNov_peakMayAug_186_alltides_alllunar",
        "regions":      ["hawaii", "south", "west"],
        "AGE_MIN":      32,
        "AGE_MAX":      140,
    },
    "gymnomuraena": {
        "output_genus": "Gymnomuraena",
        "csv_genus":    "moray",
        "csv_prefix":   "Gzebra",
        "csv_format":   "releasefrom",   
        "lifehistory":  "pld365_depth60_MaySep_1823_alltides_alllunar",
        "regions":      ["hawaii", "south", "west"],
        "AGE_MIN":      80,
        "AGE_MAX":      365,
    }
}

# Years 
YEARS = list(range(1993, 2003))    # 1993 – 2002

# Shared paths (never change) 
SIM_BASE    = "/Volumes/Conus/Simulations"
RESULTS_BASE = "/Users/taylorely/Documents/GradStuff/Ch.2/Model_Results_fix_release"
RELEASE_CSV_BASE = "/Users/taylorely/Documents/GradStuff/Ch.2/particle_release"
RELEASE_NAMES_XLSX = "/Users/taylorely/Documents/GradStuff/Ch.2/TableS1.xlsx"
TIF_PATH    = "/Users/taylorely/Documents/GradStuff/Ch.2/distance_to_shore/osm/output/distance_to_land.tif"
LOOKUP_PATH = "/Users/taylorely/Documents/GradStuff/Ch.2/distance_to_shore/osm/output/land_lookup.csv"

# Settlement threshold 
SETTLE_KM        = 10     # km — distance to land to count as settled
CHUNK_PARTICLES  = 1000   # reduce if you hit memory issues

# Parallel
N_PARALLEL = 4   # reduce if needed

# Release site names
RELEASE_SITES = {
     1: "Big Island",            2: "Maui Nui",           3: "Oahu",
     4: "Kauai",                 5: "Niihau",              6: "NWHI",
     7: "Baker Island",          8: "Howland Island",      9: "Johnston",
    10: "Kingman",              11: "Kiritibati",          12: "Kiritimati",
    13: "Marshall Islands",     14: "Micronesia",          15: "Palmyra",
    16: "Wake Island",          17: "China",               18: "Guam",
    19: "Indonesia",            20: "Japan",               21: "Northern Mariana Islands",
    22: "Palau",                23: "Philippines",         24: "South of Guam",
    25: "Taiwan",
}

# =============================================================================
# run a year + region
# =============================================================================

def _to_datetime_str(dt64) -> str:
    """Convert numpy.datetime64 to 'YYYY-MM-DD HH:MM:SS' string."""
    try:
        s = str(dt64)  # e.g. '1996-03-15T06:00:00.000000000'
        return s[:19].replace('T', ' ')  # → '1996-03-15 06:00:00'
    except Exception:
        return ''


def load_release_names() -> pd.DataFrame:
    """Named release locations (Island Name / Island Chain Name / Regional Name)."""
    df = pd.read_excel(RELEASE_NAMES_XLSX)
    needed = {"lat", "lon", "Island Name", "Island Chain Name", "Regional Name"}
    missing = needed - set(df.columns)
    if missing:
        raise KeyError(f"{RELEASE_NAMES_XLSX} missing columns: {sorted(missing)}")
    return df


def _find_release_csv(cfg: dict, year: int, region: str) -> str:
    kind   = "merged" if cfg["csv_format"] == "merged" else "releasefrom"
    folder = Path(f"{RELEASE_CSV_BASE}/{cfg['csv_genus']}")
    prefix = cfg.get("csv_prefix")
    if prefix:
        csv = folder / f"{prefix}_{kind}{region}_{year}.csv"
        if not csv.exists():
            raise FileNotFoundError(f"Release CSV not found: {csv}")
        return str(csv)
    hits = sorted(folder.glob(f"*_{kind}{region}_{year}.csv"))
    if len(hits) != 1:
        raise FileNotFoundError(
            f"Expected exactly 1 release CSV matching {folder}/*_{kind}{region}_{year}.csv, "
            f"found {len(hits)}: {[h.name for h in hits]}")
    return str(hits[0])


def load_release_table(cfg: dict, year: int, region: str, names: pd.DataFrame) -> dict:
    """
    Rebuild per-particle release info from the release CSV, in the same order the
    simulation script created particles (np.repeat over rows by numberparticles).
    Time is Unix seconds; lon/lat are the raw CSV values (-180:180).
    Island name / country / group come from the named-locations table, matched on
    release coordinates.
    """
    inf = pd.read_csv(_find_release_csv(cfg, year, region))
    n = inf["numberparticles"].values

    # Match each CSV row to a named release location by coordinate
    tl = names[["lon", "lat"]].to_numpy(dtype=float)
    idx = np.empty(len(inf), dtype=int)
    for k, (lo, la) in enumerate(zip(inf["lon"].values, inf["lat"].values)):
        d = np.hypot(tl[:, 0] - lo, tl[:, 1] - la)
        j = int(np.argmin(d))
        if d[j] > 1e-4:
            raise ValueError(f"No named release location within 1e-4 deg of "
                             f"lon={lo}, lat={la} (nearest is {d[j]:.5f} deg away)")
        idx[k] = j

    return {
        "lon":     np.repeat(inf["lon"].values, n),
        "lat":     np.repeat(inf["lat"].values, n),
        "time":    np.repeat(inf["release_time"].values, n),
        "site":    np.repeat(inf["site_id"].values, n),
        "name":    np.repeat(names["Island Name"].to_numpy()[idx], n),
        "country": np.repeat(names["Regional Name"].to_numpy()[idx], n),
        "group":   np.repeat(names["Island Chain Name"].to_numpy()[idx], n),
    }

def _lookup_land(feat_id: int, lookup) -> tuple:
    """
    Return (name, country, group) from the land lookup table for a raster feature ID.
    Returns ('Unknown', 'Unknown', '') if the ID is missing or invalid.
    """
    if feat_id >= 0 and feat_id in lookup.index:
        info = lookup.loc[feat_id]
        return (str(info.get('name',                'Unknown')),
                str(info.get('country_with_hawaii', 'Unknown')),
                str(info.get('island_group',        '')))
    return 'Unknown', 'Unknown', ''

def run_settlement(species: str, cfg: dict, year: int, region: str,
                   dist_band, id_band, transform, lookup, release_names, log):
    """
    Process one zarr output file and write CSV results.
    dist_band, id_band, transform, lookup — loaded once per worker, passed in.
    """
    output_genus = cfg["output_genus"]
    lifehistory  = cfg["lifehistory"]
    AGE_MIN      = cfg["AGE_MIN"]
    AGE_MAX      = cfg["AGE_MAX"]

    # Paths 
    zarr_path = (f"{SIM_BASE}/{output_genus}/"
                 f"{output_genus}_{year}_{region}_{lifehistory}.zarr")
    out_dir   = f"{RESULTS_BASE}/{output_genus}_results"
    out_csv   = (f"{out_dir}/particle_closest_to_land_fix_release_"
                 f"{output_genus}_{year}_{region}.csv")

    # Skip if already done 
    if path.exists(out_csv):
        log.info(f"  [SKIP] Already exists: {out_csv}")
        return

    # Check zarr exists 
    if not path.exists(zarr_path):
        log.warning(f"  [MISSING] Zarr not found, skipping: {zarr_path}")
        return

    log.info(f"  Processing: {output_genus} | {year} | {region}")
    log.info(f"    zarr : {zarr_path}")

    # Load zarr 
    ds = xr.open_zarr(zarr_path, consolidated=False)

    lon_raw  = ds["lon"].values            # (n_particles, n_obs)
    lat_raw  = ds["lat"].values
    age_raw  = ds["age"].values            # seconds since each particle's release
    rel_raw  = ds["releaseSite"].values
    time_raw = ds["time"].values           # Unix seconds (absolute) per particle×obs

    release_site_1d = rel_raw[:, 0] if rel_raw.ndim == 2 else rel_raw

    # Release info from CSV (first zarr obs is NOT the release position)
    rel_tbl = load_release_table(cfg, year, region, release_names)
    traj = ds["trajectory"].values
    traj = traj[:, 0] if traj.ndim == 2 else traj
    tbl_idx = (traj - np.nanmin(traj)).astype(int)

    assert tbl_idx.max() < len(rel_tbl["lon"]), \
        "trajectory ids exceed CSV particle count"
    assert np.array_equal(rel_tbl["site"][tbl_idx], release_site_1d.astype(int)), \
        "release site mismatch: trajectory-to-CSV mapping is wrong"

    def release_info(global_p):
        j = tbl_idx[global_p]
        return (pd.to_datetime(rel_tbl["time"][j], unit="s").strftime("%Y-%m-%d %H:%M:%S"),
                float(rel_tbl["lon"][j]), float(rel_tbl["lat"][j]),
                str(rel_tbl["name"][j]), str(rel_tbl["country"][j]), str(rel_tbl["group"][j]))

    n_particles, n_obs = lon_raw.shape
    age_days_2d = age_raw / 86400.0      # seconds → days

    log.info(f"    Particles: {n_particles:,}  |  Timesteps: {n_obs}")

    # Raster query helper
    n_lat, n_lon = dist_band.shape

    def query_raster_batch(lons, lats):
        cols = ((lons - transform.c) / transform.a).astype(int)
        rows = ((lats - transform.f) / transform.e).astype(int)
        valid = (cols >= 0) & (cols < n_lon) & (rows >= 0) & (rows < n_lat)
        dist_km = np.full(len(lons), np.nan,  dtype=np.float32)
        feat_id = np.full(len(lons), -1,      dtype=np.int32)
        if valid.any():
            dist_km[valid] = dist_band[rows[valid], cols[valid]] / 1000.0
            feat_id[valid] = id_band[rows[valid],   cols[valid]]
        return dist_km, feat_id

    # Age-window mask 
    in_window = (
        (age_days_2d >= AGE_MIN) &
        (age_days_2d <= AGE_MAX) &
        np.isfinite(lon_raw) &
        np.isfinite(lat_raw)
    )

    # Main particle loop 
    records = []

    for p_start in range(0, n_particles, CHUNK_PARTICLES):
        p_end = min(p_start + CHUNK_PARTICLES, n_particles)

        lons_chunk    = lon_raw[p_start:p_end]
        lats_chunk    = lat_raw[p_start:p_end]
        ages_chunk    = age_days_2d[p_start:p_end]
        time_chunk    = time_raw[p_start:p_end]   # numpy.datetime64
        mask_chunk    = in_window[p_start:p_end]
        release_chunk = release_site_1d[p_start:p_end]

        p_idx, t_idx = np.where(mask_chunk)

        if len(p_idx) > 0:
            flat_dist_km, flat_feat_id = query_raster_batch(
                lons_chunk[p_idx, t_idx],
                lats_chunk[p_idx, t_idx],
            )
            flat_ages  = ages_chunk[p_idx, t_idx]
            flat_lons  = lons_chunk[p_idx, t_idx]
            flat_lats  = lats_chunk[p_idx, t_idx]

        for local_p in range(p_end - p_start):
            rel_id   = int(release_chunk[local_p]) if np.isfinite(release_chunk[local_p]) else -1
            rel_name = RELEASE_SITES.get(rel_id, f"Unknown (id={rel_id})")

            sel = np.where(p_idx == local_p)[0] if len(p_idx) > 0 else np.array([], dtype=int)

            if len(sel) == 0:
                rel_date, rel_lon, rel_lat, rel_land_name, rel_land_country, rel_land_group = \
                    release_info(p_start + local_p)
                records.append({
                    "particle_id":          p_start + local_p,
                    "release_site_id":      rel_id,
                    "release_site_name":    rel_name,
                    "date_released":        rel_date,
                    "lon_released":         round(rel_lon, 5) if np.isfinite(rel_lon) else np.nan,
                    "lat_released":         round(rel_lat, 5) if np.isfinite(rel_lat) else np.nan,
                    "release_land_name":    rel_land_name,
                    "release_land_country": rel_land_country,
                    "release_land_group":   rel_land_group,
                    "age_at_closest_days":  np.nan,
                    "lon_at_closest":       np.nan,
                    "lat_at_closest":       np.nan,
                    "distance_km":          np.nan,
                    "nearest_land_name":    "no data in window",
                    "nearest_land_country": "",
                    "nearest_land_group":   "",
                    "settlement_status":    "no data in window",
                })
                continue

            dists_here = flat_dist_km[sel]
            valid_sel  = sel[np.isfinite(dists_here)]

            if len(valid_sel) == 0:
                best_idx  = sel[0]
                best_dist = np.nan
            else:
                best_idx  = valid_sel[np.argmin(flat_dist_km[valid_sel])]
                best_dist = float(flat_dist_km[best_idx])

            best_lon  = float(flat_lons[best_idx])
            best_lat  = float(flat_lats[best_idx])
            best_age  = float(flat_ages[best_idx])
            best_fid  = int(flat_feat_id[best_idx])
            # Release time, coordinates and names from the release CSV + named table
            rel_date, rel_lon, rel_lat, rel_land_name, rel_land_country, rel_land_group = \
                release_info(p_start + local_p)

            land_name, land_country, land_group = _lookup_land(best_fid, lookup)

            if np.isnan(best_dist):
                status = "no raster data"
            elif best_dist <= SETTLE_KM:
                status = "settled"
            else:
                status = "not settled"

            records.append({
                "particle_id":          p_start + local_p,
                "release_site_id":      rel_id,
                "release_site_name":    rel_name,
                "date_released":        rel_date,
                "lon_released":         round(rel_lon, 5) if np.isfinite(rel_lon) else np.nan,
                "lat_released":         round(rel_lat, 5) if np.isfinite(rel_lat) else np.nan,
                "release_land_name":    rel_land_name,
                "release_land_country": rel_land_country,
                "release_land_group":   rel_land_group,
                "age_at_closest_days":  round(best_age,  3),
                "lon_at_closest":       round(best_lon,  5),
                "lat_at_closest":       round(best_lat,  5),
                "distance_km":          round(best_dist, 4) if np.isfinite(best_dist) else np.nan,
                "nearest_land_name":    str(land_name),
                "nearest_land_country": str(land_country),
                "nearest_land_group":   str(land_group),
                "settlement_status":    status,
            })

        if (p_start // CHUNK_PARTICLES) % 10 == 0 or p_end == n_particles:
            log.info(f"    {p_end:,} / {n_particles:,} particles "
                     f"({p_end/n_particles*100:.0f}%)")

    df = pd.DataFrame(records)

    # Save
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    log.info(f"    Saved: {out_csv}  ({len(df):,} rows)")

# =============================================================================
# Loads the raster and lookup table ONCE, then iterates year × region.
# =============================================================================

def run_species_worker(species: str, cfg: dict):
    output_genus = cfg["output_genus"]

    log_path = f"{RESULTS_BASE}/{output_genus}_results/{output_genus}_settlement.log"
    Path(f"{RESULTS_BASE}/{output_genus}_results").mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_path, mode="a"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )
    log = logging.getLogger(output_genus)

    # Load raster and lookup ONCE per worker 
    log.info(f"[{output_genus}] Loading raster: {TIF_PATH}")
    src       = rasterio.open(TIF_PATH)
    dist_band = src.read(1)
    id_band   = src.read(2).astype(np.int32)
    transform = src.transform
    src.close()

    log.info(f"[{output_genus}] Loading lookup: {LOOKUP_PATH}")
    lookup = pd.read_csv(LOOKUP_PATH).set_index("id")

    log.info(f"[{output_genus}] Loading release names: {RELEASE_NAMES_XLSX}")
    release_names = load_release_names()

    # Loop year × region
    combos    = [(year, region) for year in YEARS for region in cfg["regions"]]
    total     = len(combos)
    completed = 0
    failed    = []

    log.info(f"[{output_genus}] Starting {total} runs "
             f"({len(cfg['regions'])} regions x {len(YEARS)} years)")

    for year, region in combos:
        try:
            run_settlement(species, cfg, year, region,
                           dist_band, id_band, transform, lookup, release_names, log)
            completed += 1
            log.info(f"[{output_genus}] Progress: {completed}/{total}")
        except Exception as e:
            msg = f"year={year} | region={region} -> {e}"
            log.error(f"[{output_genus}] FAILED: {msg}")
            log.error(traceback.format_exc())
            failed.append(msg)

    log.info(f"[{output_genus}] ===== FINISHED: {completed}/{total} succeeded =====")
    if failed:
        for f in failed:
            log.info(f"  * {f}")

    return {"genus": output_genus, "completed": completed,
            "total": total, "failed": failed}


# =============================================================================
# actually run
# =============================================================================

if __name__ == "__main__":

    species_list = list(SPECIES_CONFIG.items())
    total_runs   = sum(len(cfg["regions"]) * len(YEARS) for _, cfg in species_list)

    print(f"\n{'='*70}")
    print(f"  Settlement Search — {total_runs} total runs across {N_PARALLEL} parallel workers")
    for species, cfg in species_list:
        n = len(cfg["regions"]) * len(YEARS)
        print(f"    {cfg['output_genus']}: {n} runs  ({', '.join(cfg['regions'])})")
    print(f"{'='*70}\n")

    multiprocessing.set_start_method("spawn", force=True)

    pool = multiprocessing.Pool(processes=N_PARALLEL)
    try:
        results = pool.starmap(run_species_worker, species_list)
    finally:
        pool.close()
        pool.join()

    print(f"\n{'='*70}")
    print("  ALL SPECIES COMPLETE")
    total_done   = sum(r["completed"] for r in results)
    total_failed = sum(len(r["failed"]) for r in results)
    print(f"  {total_done}/{total_runs} runs succeeded  |  {total_failed} failed")
    for r in results:
        status = "OK" if not r["failed"] else f"{len(r['failed'])} FAILED"
        print(f"    {r['genus']}: {r['completed']}/{r['total']}  [{status}]")
        for f in r["failed"]:
            print(f"      * {f}")
    print(f"{'='*70}\n")
