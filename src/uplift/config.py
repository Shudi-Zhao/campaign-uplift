"""Settings, paths and random seeds. Change them here and nowhere else."""

import os
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO_DIR / "docs" / "results"

# Raw data, the environment and large files live outside the repo.
LOCAL_DIR = Path(
    os.environ.get(
        "UPLIFT_LOCAL_DIR", Path.home() / "data_projects" / "campaign-uplift-local"
    )
)
RAW_DIR = LOCAL_DIR / "raw"
WORK_DIR = LOCAL_DIR / "work"

HILLSTROM_URL = (
    "http://www.minethatdata.com/"
    "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"
)
CRITEO_URL = (
    "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/"
    "criteo-research-uplift-v2.1.csv.gz"
)

# One seed per job, so changing one never changes another.
SEED_HILLSTROM_SPLIT = 20261227
SEED_CRITEO_SPLIT = 20261228
SEED_BOOTSTRAP = 20261229
SEED_CHECKS = 20261230
SEED_CV = 20261231
SEED_POLICY = 20270101
