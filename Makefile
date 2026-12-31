# Um comando reproduz a base a partir dos arquivos públicos, em máquina limpa.
PY := .venv/bin/python

.PHONY: base testes ambiente capturar regras ciclo prova relatorio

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

# Captura do dia: baixa o que mudou, grava o manifesto e acrescenta ao registro
# quando cada dado foi visto. Manifesto e registro/ vão no mesmo commit.
capturar: ambiente
	$(PY) -m lab capturar

testes: ambiente
	$(PY) -m pytest -q

regras: ambiente
	$(PY) -W ignore -m lab regras

# Ciclo 1 de modelagem (docs/ciclos/ciclo-1.md). Usa as previsões gravadas por `make regras`
# e as variáveis em dados/variaveis/. A espera passiva não muda resultado: só evita que o
# ajuste das árvores fique dezenas de vezes mais lento se outro programa ocupar um núcleo.
ciclo: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab ciclo 1

# ABRE A PROVA LACRADA, uma única vez (protocolo, seções 5 e 8). Recusa sem
# docs/abertura-da-prova.md, e também se os arquivos brutos diferirem do manifesto ou as bibliotecas,
# de requirements.txt. Antes de ler o período lacrado, faz um commit com relatorios/prova-aberta.json:
# é preciso poder fazer commit. Para ensaiar sem abrir nada: .venv/bin/python -m lab prova --ensaio
prova: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab prova

# Relatório do experimento e seus gráficos, só a partir dos JSON versionados em relatorios/.
relatorio: ambiente
	$(PY) -m lab relatorio
