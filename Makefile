# Raw data and the environment live outside the repo. Override with UPLIFT_LOCAL_DIR.
UPLIFT_LOCAL_DIR ?= $(HOME)/data_projects/campaign-uplift-local
export UPLIFT_LOCAL_DIR
PY := $(UPLIFT_LOCAL_DIR)/venv/bin/python

.PHONY: setup data phase1 test

setup:
	/opt/homebrew/bin/python3.13 -m venv $(UPLIFT_LOCAL_DIR)/venv
	$(PY) -m pip install -r requirements-lock.txt
	$(PY) -m pip install -e .

data:
	$(PY) -I -m uplift.data

phase1: data
	$(PY) -I -m uplift.phase1

test:
	$(PY) -I -m pytest -q
