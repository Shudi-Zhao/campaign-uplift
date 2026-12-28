# Raw data and the environment live outside the repo. Override with UPLIFT_LOCAL_DIR.
UPLIFT_LOCAL_DIR ?= $(HOME)/data_projects/campaign-uplift-local
export UPLIFT_LOCAL_DIR
PY := $(UPLIFT_LOCAL_DIR)/venv/bin/python

.PHONY: setup data phase1 phase2 phase3 charts test

setup:
	/opt/homebrew/bin/python3.13 -m venv $(UPLIFT_LOCAL_DIR)/venv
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

charts:
	$(PY) -I -m uplift.charts

test:
	$(PY) -I -m pytest -q
