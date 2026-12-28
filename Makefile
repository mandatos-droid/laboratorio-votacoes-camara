# Um comando reproduz a base a partir dos arquivos públicos, em máquina limpa.
PY := .venv/bin/python

.PHONY: base testes ambiente

ambiente: .venv/pronto

.venv/pronto: requirements.txt
	python3 -m venv .venv
	$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install --quiet -r requirements.txt
	touch .venv/pronto

base: ambiente
	$(PY) -m lab base
	$(PY) -m pytest -q

testes: ambiente
	$(PY) -m pytest -q
