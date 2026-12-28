#!/usr/bin/env bash
# Baixa os arquivos anuais de votações da Câmara para ./dados
set -euo pipefail
mkdir -p dados
for ano in $(seq 2019 2026); do
  for conjunto in votacoes votacoesVotos votacoesOrientacoes; do
    curl -sS --fail --retry 4 --retry-all-errors -o "dados/$conjunto-$ano.csv" \
      "https://dadosabertos.camara.leg.br/arquivos/$conjunto/csv/$conjunto-$ano.csv"
  done
done
sha256sum dados/*.csv > dados/SHA256SUMS
