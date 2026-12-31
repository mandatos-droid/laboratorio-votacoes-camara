# Um comando reproduz a base a partir dos arquivos públicos, em máquina limpa.
PY := .venv/bin/python

.PHONY: base testes ambiente capturar regras participacao ciclo prova relatorio laboratorio painel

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

# Regras de referência do alvo de participação (docs/protocolo-2.md, seção 4.1). Lê as variáveis e as
# previsões das regras do voto, já gravadas, e vem antes de qualquer ciclo com esse alvo.
participacao: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab participacao

# Ciclo 1 de modelagem (docs/ciclos/ciclo-1.md), do primeiro experimento. Já foi medido: o programa
# recusa, porque relatorios/ciclo-1.json existe e não se refaz. Ciclo novo é `make laboratorio`.
# A espera passiva, aqui e nos alvos abaixo, não muda resultado: só evita que o ajuste das árvores
# fique dezenas de vezes mais lento se outro programa ocupar um núcleo.
ciclo: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab ciclo 1

# Um ciclo do laboratório, registrado em ciclos/ciclo-<n>.toml (ciclos/LEIAME.md): make laboratorio CICLO=2
laboratorio: ambiente
	$(if $(CICLO),,$(error diga o ciclo: make laboratorio CICLO=<n>))
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab laboratorio $(CICLO)

# Página com os ciclos, só a partir dos JSON em relatorios/. Não é versionada.
painel: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab painel

# A primeira prova já foi aberta (30/12/2026): o programa recusa, e a segunda ainda não tem o seu
# (docs/protocolo-2.md, seção 6). Sem abrir nada: .venv/bin/python -m lab prova --ensaio, o percurso na
# rodada 2; ou --conferir, que refaz a primeira prova como rodada 3 e a compara com relatorios/prova.json.
prova: ambiente
	OMP_WAIT_POLICY=PASSIVE $(PY) -W ignore -m lab prova

# Relatório do experimento e seus gráficos, só a partir dos JSON versionados em relatorios/.
relatorio: ambiente
	$(PY) -m lab relatorio
