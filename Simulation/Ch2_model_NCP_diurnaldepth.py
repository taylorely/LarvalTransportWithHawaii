# =============================================================================
# Ch.2 NCP Larval Connectivity Model changing the depth daily
# Authors: Taylor Ely and Johanna Wren
# =============================================================================

# Libraries 
import numpy as np
import numpy.ma as ma
import netCDF4
from netCDF4 import Dataset
import xarray as xr
import pandas as pd
from scipy import interpolate
import math
from pathlib import Path
import itertools
import traceback
import multiprocessing
import logging
import sys

from parcels import (FieldSet, ParticleSet, JITParticle, ScipyParticle,
                     AdvectionRK4, DiffusionUniformKh, Variable, Field,
                     GeographicPolar, Geographic)
from datetime import timedelta as timedelta
import datetime
from parcels.tools.converters import TimeConverter
import glob
from datetime import datetime
import datetime

import pytz
from os import path

# =============================================================================
# Species Life histories
# =============================================================================

# ── Species definitions ───────────────────────────────────────────────────────
# Keys are the genus folder name used in the release CSV paths.
#
# csv_format controls the release filename pattern:
#   "releasedfrom"  →  {prefix}_releasefrom{region}_{year}.csv
#                      regions: hawaii, south, west
#   "merged"        →  {prefix}_merged{region}_{year}.csv
#                      regions: gloss, noaa
SPECIES_CONFIG = {
    "caranx": {
        "pld":          140,          # planktonic larval duration (days)
        "depth":        20,          # release depth (m)
        "daydepth":     6,
        "nightdepth":	20,
        "life_history": "AprNov_peakMayAug_186_alltides_alllunar",
        "csv_prefix":   "caranx",   # e.g. Anigrofuscus_mergedgloss_1993.csv
        "csv_format":   "releasefrom",         # uses mergedgloss / mergednoaa
        "regions":      ["hawaii", "south", "west"],
        "output_genus": "Caranx",
    },
    "moray": {
        "pld":          365,
        "depth":        60,
        "daydepth":     250,
        "nightdepth":	60,
        "life_history": "MaySep_1823_alltides_alllunar",
        "csv_prefix":   "Gzebra",        # e.g. Clunula_releasefromhawaii_1993.csv
        "csv_format":   "releasedfrom",   # uses releasefromhawaii / south / west
        "regions":      ["hawaii", "south", "west"],
        "output_genus": "Gymnomuraena",
    }
}

# Years 
YEARS = list(range(1993, 2003))    # 1993 – 2002 inclusive
# Note: regions are now defined per-species inside SPECIES_CONFIG above

# Base path for release CSVs 
RELEASE_CSV_BASE = "/Users/taylorely/Documents/GradStuff/Ch.2/particle_release"

OUTPUT_FILE = ("/Users/taylorely/Documents/GradStuff/Ch.2/Simulations/{output_genus}/"
               "{output_genus}_{year}_{region}"
               "_pld{pld}_depth{depth}_{life_history}.zarr")

# Diffusivity 
KH = 10.0   # eddy diffusivity (m²/s)

# =============================================================================
# Kernels
# =============================================================================

def DeleteErrorParticle(particle, fieldset, time):
    if particle.state == StatusCode.ErrorOutOfBounds:
        particle.delete()

def DeleteParticle(particle, fieldset, time):
    print('deleted particle')
    particle.delete()

def Ageing(particle, fieldset, time):
    particle.age += particle.dt
    if particle.age >= fieldset.pld:
        particle.delete()

class AgeingParticle(JITParticle):
    age = Variable('age', dtype=np.float32, initial=0.0)
    tday = Variable('tday', dtype=np.float32, initial=0.0)  # seconds since midnight
    releaseSite = Variable('releaseSite', dtype=np.int32)
    
def DiurnalDepthJump(particle, fieldset, time):

    # Advance UTC-based clock
    particle.tday += particle.dt
    if particle.tday >= fieldset.seconds_per_day:
        particle.tday -= fieldset.seconds_per_day

    # Convert longitude to time offset (seconds)
    # 360 degrees = 24 hours → 15 deg = 1 hour
    lon_offset = (particle.lon / 360.0) * fieldset.seconds_per_day

    # Local solar time in seconds
    local_t = particle.tday + lon_offset

    # Wrap safely (NO modulo)
    if local_t >= fieldset.seconds_per_day:
        local_t -= fieldset.seconds_per_day
    else:
        if local_t < 0.0:
            local_t += fieldset.seconds_per_day

    # Night: 18:00–06:00 local solar time
    if local_t >= 64800.0:        # ≥ 18:00
        particle.depth = fieldset.night_depth
    else:
        if local_t <= 21600.0:    # ≤ 06:00
            particle.depth = fieldset.night_depth
        else:
            particle.depth = fieldset.day_depth
# =============================================================================
# Build HYCOM 
# =============================================================================

def hycom_glob(year: int) -> list:
    """
    Return a sorted list of HYCOM netCDF file paths covering `year` and
    `year + 1`.  Handles decade boundaries automatically.
    """
    y1, y2 = year, year + 1
    # If the two years share the same first 3 digits (e.g. 199x/199x)
    # we can use a character-class glob; otherwise fall back to two separate globs.
    s1, s2 = str(y1), str(y2)
    if s1[:3] == s2[:3]:                          # e.g. 1993/1994, 1999→same prefix 199
        pattern = f"/Volumes/LAPS/redo_HYCOM/HYCOM_{s1[:3]}[{s1[3]}{s2[3]}]*"
    elif s1[:2] == s2[:2]:                         # e.g. 1999/2000 → 19 shared
        # Just glob both years separately and merge
        p1 = sorted(glob.glob(f"/Volumes/LAPS/redo_HYCOM/HYCOM_{y1}*"))
        p2 = sorted(glob.glob(f"/Volumes/LAPS/redo_HYCOM/HYCOM_{y2}*"))
        return p1 + p2
    else:
        p1 = sorted(glob.glob(f"/Volumes/LAPS/redo_HYCOM/HYCOM_{y1}*"))
        p2 = sorted(glob.glob(f"/Volumes/LAPS/redo_HYCOM/HYCOM_{y2}*"))
        return p1 + p2
    return sorted(glob.glob(pattern))

# =============================================================================
# Run a year + region
# =============================================================================

def run_simulation(genus: str, cfg: dict, year: int, region: str):
    """Execute one OceanParcels simulation for the given combination."""

    pld         = cfg["pld"]
    depth       = cfg["depth"]
    daydepth    = cfg["daydepth"]
    nightdepth  = cfg["nightdepth"]
    life_history = cfg["life_history"]
    csv_prefix  = cfg["csv_prefix"]
    output_genus = cfg["output_genus"]

    # Paths 
    if cfg["csv_format"] == "merged":
        csv_file = f"{csv_prefix}_merged{region}_{year}.csv"
    else:  # "releasedfrom"
        csv_file = f"{csv_prefix}_releasefrom{region}_{year}.csv"
    csv_path = f"{RELEASE_CSV_BASE}/{genus}/{csv_file}"

    out_path = OUTPUT_FILE.format(
        output_genus=output_genus, year=year, region=region,
        pld=pld, depth=depth, life_history=life_history)

    print(f"\n{'='*70}")
    print(f"  STARTING: {output_genus} | year={year} | region={region}")
    print(f"  CSV    : {csv_path}")
    print(f"  OUTPUT : {out_path}")
    print(f"{'='*70}")

    #  Skip if output already exists 
    if path.exists(out_path):
        print(f"  [SKIP] Output already exists: {out_path}")
        return

    # 1. Build fieldset 
    fname = hycom_glob(year)
    if not fname:
        print(f"  [ERROR] No HYCOM files found for year {year}/{year+1}. Skipping.")
        return

    with Dataset(fname[0]) as nc:
        nc_t0 = nc.variables['time'][0]
    print(f"  First NC time (seconds since 1970): {nc_t0}")

    filenames  = {'U': fname, 'V': fname}
    variables  = {'U': 'water_u', 'V': 'water_v'}
    dimensions = {
        'U': {'lat': 'latitude', 'lon': 'longitude', 'depth': 'LEV', 'time': 'time'},
        'V': {'lat': 'latitude', 'lon': 'longitude', 'depth': 'LEV', 'time': 'time'},
    }
    fieldset = FieldSet.from_netcdf(
        filenames, variables, dimensions,
        interp_method={'U': 'freeslip', 'V': 'freeslip', 'settle': 'nearest'})

    # 2. Diffusivity 
    fieldset.add_constant_field('Kh_zonal',      KH, mesh='spherical')
    fieldset.add_constant_field('Kh_meridional', KH, mesh='spherical')

    # 3. PLD constant 
    fieldset.add_constant('pld', pld * 86400)

    # 4. Release locations
    infile = pd.read_csv(csv_path)
    
    # Set day vs night release depth
    fieldset.add_constant("day_depth", daydepth)
    fieldset.add_constant("night_depth", nightdepth)
    fieldset.add_constant("seconds_per_day", 86400.0)
    
    infile['lon'] = infile['lon'] % 360          # convert -180:180 → 0:360

    npart     = infile.numberparticles
    habitime2 = infile.release_time.values - nc_t0

    habilon   = np.repeat(infile.lon,     npart)
    habilat   = np.repeat(infile.lat,     npart)
    habisite  = np.repeat(infile.site_id, npart)
    habidepth = np.repeat(depth,          len(habilon))
    habitime  = np.repeat(habitime2,      npart)

    print(f"  Fieldset time range : {fieldset.U.grid.time_full.min():.0f} – "
          f"{fieldset.U.grid.time_full.max():.0f}")
    print(f"  Release  time range : {habitime.min():.0f} – {habitime.max():.0f}")

    pset = ParticleSet.from_list(
        fieldset=fieldset,
        pclass=AgeingParticle,
        lon=habilon, lat=habilat, depth=habidepth,
        releaseSite=habisite, time=habitime)

    # 5. Kernels 
    kernels = pset.Kernel(AdvectionRK4) + pset.Kernel(DiffusionUniformKh) + pset.Kernel(DiurnalDepthJump) + pset.Kernel(Ageing) + pset.Kernel(DeleteErrorParticle)
    # 6. Execute 
    model_dt = timedelta(hours=1)
    save_dt  = timedelta(days=1)

    first_release = habitime.min()
    last_release  = habitime.max()
    run_time = timedelta(seconds=(last_release - first_release) + pld * 86400)

    output_file = pset.ParticleFile(name=out_path, outputdt=save_dt)
    pset.set_variable_write_status('depth', False)

    pset.execute(kernels,
                 runtime=run_time,
                 dt=model_dt,
                 output_file=output_file)

    print(f"  [DONE] {output_genus} | year={year} | region={region}")

# =============================================================================
# Run multiple at once
# =============================================================================

def run_species_worker(genus: str, cfg: dict):
    """
    Entry point for each worker process.
    Runs all year x region combos for one species, sequentially.
    Writes a dedicated log file: <output_genus>_run.log
    """
    output_genus = cfg["output_genus"]

    # Per-species log file sits next to the zarr outputs
    log_path = f"/Users/taylorely/Documents/GradStuff/Ch.2/Simulations/{output_genus}/{output_genus}_run.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_path, mode="a"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,   # override any root logger already set in this process
    )
    log = logging.getLogger(output_genus)

    combos = [
        (year, region)
        for year in YEARS
        for region in cfg["regions"]
    ]
    total     = len(combos)
    completed = 0
    failed    = []

    log.info(f"[{output_genus}] Starting {total} runs "
             f"({len(cfg['regions'])} regions x {len(YEARS)} years)")

    for year, region in combos:
        try:
            run_simulation(genus, cfg, year, region)
            completed += 1
            log.info(f"[{output_genus}] Progress: {completed}/{total} done")
        except Exception as e:
            msg = f"year={year} | region={region} -> {e}"
            log.error(f"[{output_genus}] FAILED: {msg}")
            log.error(traceback.format_exc())
            failed.append(msg)

    # Per-species summary
    log.info(f"[{output_genus}] ===== FINISHED: {completed}/{total} succeeded =====")
    if failed:
        log.info(f"[{output_genus}] Failed runs ({len(failed)}):")
        for f in failed:
            log.info(f"  * {f}")

    return {"genus": output_genus, "completed": completed,
            "total": total, "failed": failed}


# =============================================================================
# Actually run now
# =============================================================================

N_PARALLEL = 4   # reduce if needed

if __name__ == "__main__":

    species_list = list(SPECIES_CONFIG.items())
    total_runs   = sum(len(cfg["regions"]) * len(YEARS)
                       for _, cfg in species_list)

    print(f"\n{'='*70}")
    print(f"  Launching {N_PARALLEL} parallel species workers")
    print(f"  Total runs across all workers: {total_runs}")
    for genus, cfg in species_list:
        n = len(cfg["regions"]) * len(YEARS)
        print(f"    {cfg['output_genus']}: {n} runs  "
              f"({', '.join(cfg['regions'])})")
    print(f"{'='*70}\n")

    # 'spawn' is the default (and safest) start method on macOS
    multiprocessing.set_start_method("spawn", force=True)

    with multiprocessing.Pool(processes=N_PARALLEL) as pool:
        results = pool.starmap(run_species_worker, species_list)

    # Overall summary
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
