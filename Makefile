PY ?= python
CLI = $(PY) -m cdi_dashboard.cli

install:
	$(PY) -m pip install -e ".[dev]"
download:
	$(CLI) download
all:
	$(CLI) all
claims:
	$(PY) scripts/check_paper_claims.py
test:
	$(PY) -m compileall -q src app.py
	$(PY) -m pytest -q
	$(CLI) validate --fixture
dashboard:
	streamlit run app.py
