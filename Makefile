# Um comando reproduz a base a partir dos arquivos públicos, em máquina limpa.
PY := .venv/bin/python

.PHONY: base testes ambiente

ambiente: .venv/pronto

.venv/pronto: requirements.txt
	@python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else "Este projeto exige Python 3.12 ou mais novo.")'
	python3 -m venv .venv
	$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install --quiet -r requirements.txt
	touch .venv/pronto

# Os testes rodam mesmo quando a base acusa uma parada do protocolo; o comando
# termina com o código de saída da base.
base: ambiente
	$(PY) -m lab base; saida=$$?; $(PY) -m pytest -q && exit $$saida

testes: ambiente
	$(PY) -m pytest -q
