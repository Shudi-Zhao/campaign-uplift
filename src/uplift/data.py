"""Download the two public files, load them, and keep the held-back rows apart."""

import datetime as dt
import hashlib
import shutil
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from uplift import config

# Checksums stop a changed or damaged file from being used without notice.
# Criteo: matches the checksum shown by Hugging Face.
# Hillstrom: the source gives none, so this is the file as first downloaded.
FILES = {
    "hillstrom": {
        "url": config.HILLSTROM_URL,
        "path": config.RAW_DIR / "hillstrom" / "hillstrom.csv",
        "bytes": 3_964_977,
        "sha256": "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece",
    },
    "criteo": {
        "url": config.CRITEO_URL,
        "path": config.RAW_DIR / "criteo" / "criteo-uplift-v2.1.csv.gz",
        "bytes": 311_422_618,
        "sha256": "2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc",
    },
}


def sha256_of(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(name: str) -> Path:
    """Fetch one file if it is missing, then check its size and checksum."""
    spec = FILES[name]
    path = spec["path"]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(spec["url"], timeout=60) as src, open(part, "wb") as out:
            shutil.copyfileobj(src, out, length=1 << 20)
        part.rename(path)
    size, digest = path.stat().st_size, sha256_of(path)
    if size != spec["bytes"] or digest != spec["sha256"]:
        raise ValueError(f"{path} does not match the expected file: {size} bytes, {digest}")
    print(f"{name}: {size:,} bytes, sha256 {digest}")
    return path


def load_hillstrom_raw() -> pd.DataFrame:
    """All 64,000 customers. `customer` is the row number in the source file."""
    df = pd.read_csv(FILES["hillstrom"]["path"])
    df.insert(0, "customer", range(len(df)))
    return df


# Short codes for who got what.
NONE, MENS, WOMENS = 0, 1, 2
EMAIL_CODES = {"No E-Mail": NONE, "Mens E-Mail": MENS, "Womens E-Mail": WOMENS}


def hillstrom_features(df: pd.DataFrame) -> pd.DataFrame:
    """Pre-email columns as numbers. history_segment is left out: it repeats history."""
    x = df[["recency", "history", "mens", "womens", "newbie"]].astype(float)
    dummies = pd.get_dummies(df[["zip_code", "channel"]], dtype=float)
    return x.join(dummies)


CRITEO_FEATURES = [f"f{i}" for i in range(12)]
CRITEO_FLAGS = ["treatment", "conversion", "visit", "exposure"]


def load_criteo(columns: list[str] | None = None) -> pd.DataFrame:
    """The Criteo file, cached as parquet so later reads take seconds.

    Row order is kept. Features stay as 64-bit numbers and flags use one byte.
    """
    cache = config.WORK_DIR / "criteo.parquet"
    if not cache.exists():
        types = {c: pa.float64() for c in CRITEO_FEATURES} | {c: pa.int8() for c in CRITEO_FLAGS}
        table = pacsv.read_csv(
            FILES["criteo"]["path"], convert_options=pacsv.ConvertOptions(column_types=types)
        )
        cache.parent.mkdir(parents=True, exist_ok=True)
        part = cache.with_suffix(".part")
        pq.write_table(table, part)
        part.rename(cache)
    return pd.read_parquet(cache, columns=columns)


# --- Splits -----------------------------------------------------------------

HELD_BACK_SHARE = 0.5
CRITEO_TEST_ROWS = 4_000_000

ANALYSIS_PLAN = config.REPO_DIR / "docs" / "analysis-plan.md"
OPENINGS_LOG = config.RESULTS_DIR / "held-back-openings.csv"


def held_back_customers(groups: pd.Series, share: float, seed: int) -> np.ndarray:
    """Pick the held-back row numbers at random, the same share from each email group.

    Only the group is used, never the results, so the split cannot favor any method.
    """
    rng = np.random.default_rng(seed)
    picked = []
    for name in sorted(groups.unique()):
        rows = np.flatnonzero(groups.to_numpy() == name)
        picked.append(rng.choice(rows, size=round(len(rows) * share), replace=False))
    return np.sort(np.concatenate(picked))


def fingerprint(rows: np.ndarray) -> str:
    """A short proof of which rows were picked. It changes if any row changes."""
    return hashlib.sha256(np.sort(rows).astype("<i8").tobytes()).hexdigest()


def write_hillstrom_split() -> dict:
    """Save development and held-back customers in separate files."""
    df = load_hillstrom_raw()
    held = held_back_customers(df["segment"], HELD_BACK_SHARE, config.SEED_HILLSTROM_SPLIT)
    is_held = df["customer"].isin(held)
    config.WORK_DIR.mkdir(parents=True, exist_ok=True)
    df[~is_held].to_parquet(config.WORK_DIR / "hillstrom_dev.parquet", index=False)
    locked = config.WORK_DIR / "hillstrom_HELD_BACK.parquet"
    if locked.exists():
        locked.chmod(0o600)
    df[is_held].to_parquet(locked, index=False)
    locked.chmod(0o400)
    return {
        "seed": config.SEED_HILLSTROM_SPLIT,
        "held_back": int(is_held.sum()),
        "development": int((~is_held).sum()),
        "held_back_by_group": df[is_held]["segment"].value_counts().sort_index().to_dict(),
        "fingerprint": fingerprint(held),
    }


def has_hillstrom_dev() -> bool:
    """True once `make phase1` has split the customers."""
    return (config.WORK_DIR / "hillstrom_dev.parquet").exists()


def load_hillstrom_dev() -> pd.DataFrame:
    """The customers that may be used to build and choose methods."""
    return pd.read_parquet(config.WORK_DIR / "hillstrom_dev.parquet")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=config.REPO_DIR, capture_output=True, text=True, check=True
    ).stdout.strip()


def code_version() -> str:
    """The current commit, marked if the code has changes that are not committed."""
    edited = git("status", "--porcelain", "--", "src")
    return git("rev-parse", "--short", "HEAD") + ("-edited" if edited else "")


def committed_plan_version() -> str | None:
    """The commit holding the analysis plan, or None if it is missing or has edits."""
    plan = str(ANALYSIS_PLAN)
    if not ANALYSIS_PLAN.exists() or git("status", "--porcelain", "--", plan):
        return None
    return git("log", "-1", "--format=%H", "--", plan) or None


def open_held_back(reason: str) -> pd.DataFrame:
    """Open the held-back customers. Refuses until the analysis plan is committed.

    Every opening is written to a log that belongs in the repo.
    """
    plan = committed_plan_version()
    if plan is None:
        raise PermissionError("Commit docs/analysis-plan.md before opening the held-back data.")
    new = not OPENINGS_LOG.exists()
    with open(OPENINGS_LOG, "a") as log:
        if new:
            log.write("time,plan_commit,reason\n")
        log.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S},{plan},{reason.replace(',', ';')}\n")
    return pd.read_parquet(config.WORK_DIR / "hillstrom_HELD_BACK.parquet")


def criteo_test_rows(n_rows: int) -> np.ndarray:
    """Row numbers of the fixed Criteo test set.

    Picked at random across the whole file. The file is in blocks of treated and
    untreated rows, so taking the first or last rows would not be a fair sample.
    """
    rng = np.random.default_rng(config.SEED_CRITEO_SPLIT)
    return np.sort(rng.choice(n_rows, size=CRITEO_TEST_ROWS, replace=False))


if __name__ == "__main__":
    import sys

    for dataset in sys.argv[1:] or FILES:
        download(dataset)
