import json
import time
import tracemalloc
from pathlib import Path

from radis import SpectrumFactory

BASELINE_FILE = Path(__file__).parent / "baseline.json"

# Allow up to 20% variation before flagging regression
THRESHOLD_TIME = 0.20
THRESHOLD_MEMORY = 0.20


def measure(database="HITRAN-CO", use_cache=True):
    """
    Measure load time and peak memory usage for a representative database load.
    """
    sf = SpectrumFactory(wavenum_min=2000, wavenum_max=2100)

    tracemalloc.start()
    t0 = time.perf_counter()

    sf.load_databank(database, db_use_cached=use_cache)

    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "elapsed_time_sec": round(elapsed, 4),
        "peak_memory_mb": round(peak / 1024**2, 2),
    }


def save_baseline(results):
    """
    Save baseline performance metrics.
    """
    with open(BASELINE_FILE, "w") as f:
        json.dump(results, f, indent=2)


def load_baseline():
    """
    Load stored baseline metrics if available.
    """
    if not BASELINE_FILE.exists():
        return None

    with open(BASELINE_FILE) as f:
        return json.load(f)


def compare(current, baseline):
    """
    Compare current metrics to baseline using configurable thresholds.
    """
    time_base = baseline.get("elapsed_time_sec", 0)
    mem_base = baseline.get("peak_memory_mb", 0)

    time_diff = (
        (current["elapsed_time_sec"] - time_base) / time_base
        if time_base > 0
        else 0
    )

    mem_diff = (
        (current["peak_memory_mb"] - mem_base) / mem_base
        if mem_base > 0
        else 0
    )

    return {
        "time_regression": time_diff > THRESHOLD_TIME,
        "memory_regression": mem_diff > THRESHOLD_MEMORY,
        "time_change_percent": round(time_diff * 100, 2),
        "memory_change_percent": round(mem_diff * 100, 2),
    }


if __name__ == "__main__":
    current = measure()
    baseline = load_baseline()

    if baseline is None:
        print("No baseline found. Saving current results.")
        save_baseline(current)
    else:
        result = compare(current, baseline)
        print("Current:", current)
        print("Baseline:", baseline)
        print("Comparison:", result)

