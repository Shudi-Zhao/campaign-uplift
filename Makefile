# Raw data and the environment live outside the repo. Override with UPLIFT_LOCAL_DIR.
UPLIFT_LOCAL_DIR ?= $(HOME)/data_projects/campaign-uplift-local
export UPLIFT_LOCAL_DIR
# Python used to build the environment. Override with PYTHON=/path/to/python3.13.
PYTHON ?= python3.13
PY := $(UPLIFT_LOCAL_DIR)/venv/bin/python

.PHONY: setup data phase1 phase2 phase3 final-test scale phase4 charts test

setup:
	$(PYTHON) -m venv $(UPLIFT_LOCAL_DIR)/venv
	$(PY) -m pip install -r requirements-lock.txt
	$(PY) -m pip install -e .

data:
	$(PY) -I -m uplift.data

phase1: data
	$(PY) -I -m uplift.phase1

phase2:
	$(PY) -I -m uplift.simulate

phase3:
	$(PY) -I -m uplift.phase3

# Opens the held-back customers. Each run is logged, so it needs a reason.
final-test:
	$(PY) -I -m uplift.final_test $(REASON)

scale:
	$(PY) -I -m uplift.scale

phase4: final-test scale charts

charts:
	$(PY) -I -m uplift.charts

test:
	$(PY) -I -m pytest -q
