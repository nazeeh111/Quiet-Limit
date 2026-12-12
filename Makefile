PYTHON ?= python3

.PHONY: check verify cad paper predictions lot-check
check:
	$(PYTHON) -B -m scripts.verify

verify:
	$(PYTHON) -B -m scripts.verify --extended

cad:
	$(PYTHON) -B -m scripts.package_cad

paper:
	sh scripts/build-paper.sh

predictions:
	$(PYTHON) -B -m src.predict
	$(PYTHON) -B -m src.stress

lot-check:
	$(PYTHON) -B -m lab.freeze
