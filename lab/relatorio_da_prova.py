"""Escreve o relatório do experimento (`docs/relatorio.md`) a partir dos JSON de `relatorios/`.

Só lê esses JSON: nem tabelas, nem previsões, nem arquivos brutos. Todo número do texto sai
deles, menos as constantes do protocolo, copiadas abaixo e conferidas por teste. Campo que
falta interrompe a geração; frase que afirma um resultado muda com o resultado.

`prova.json` e a marca de abertura são conferidos entre si e com o registro e o manifesto
versionados. Os outros JSON não têm selo próprio: valem pelo histórico do Git.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import graficos

AVISO = "<!-- Gerado por `python -m lab relatorio`. Não edite à mão: mude o código e rode de novo. -->"
DOCUMENTO = "relatorio.md"
REGISTRO = "docs/abertura-da-prova.md"
ARQUIVOS = {"prova": "prova.json", "aberta": "prova-aberta.json", "ensaio": "experimento-1/prova-ensaio.json", "ciclo": "ciclo-1.json", "regras": "experimento-1/regras.json", "base": "experimento-1/base.json"}

# Constantes do protocolo (seções 7 e 8 e decisão D-027). O teste as compara com `medidas` e `qualidade`.
REDUCAO_MINIMA = 5  # %
TOLERANCIA_DE_CALIBRACAO = 0.01
CONFIANCA = 95  # %
FAIXAS_DE_CALIBRACAO = 10
LN2 = math.log(2)
FOLGA = 2e-6  # os JSON têm seis casas
LIMITE_DA_PARADA, LIMITE_ORIGINAL, MEDIDA_DA_PARADA = 3, 1, 1.52  # %
VOTACOES_DA_CURADORIA = 150
PRATICAMENTE_IGUAL = 0.005  # meio ponto percentual de acerto: escolha de redação, não do protocolo
COM, SEM, NAO = "vence com relevância", "vence sem relevância", "não vence"

HORIZONTES = ("H1", "H2", "H3")
QUANDO = {"H1": "na véspera", "H2": "na abertura da votação", "H3": "depois das orientações das bancadas"}
MODELOS = {"modelo-regras": "modelo de regras", "modelo-arvores": "modelo de árvores"}
ORIGENS = {"partido": "Partido", "federação": "Federação", "bloco": "Bloco", "nenhuma": "Nenhuma"}
BIBLIOTECAS = ("numpy", "pandas", "pyarrow", "scikit-learn", "scipy")
ARVORES, R6, R8 = "modelo-arvores", "regra-6", "regra-8"
H3 = "prova/horizontes/H3"


class RelatorioRecusado(Exception):
    """Falta um campo nos JSON, ou eles se contradizem."""


class Dados:
    """Os JSON de `relatorios/`, lidos por caminho: `d("prova/horizontes/H3/veredito")`.

    Campo ausente, nulo ou não finito é erro com o caminho completo. `lidos` guarda o que foi usado.
    """

    def __init__(self, arquivos: dict[str, dict]):
        self._arquivos, self.lidos = arquivos, set()

    def __call__(self, caminho: str) -> Any:
        valor: Any = self._arquivos
        for parte in caminho.split("/"):
            try:
                valor = valor[int(parte)] if isinstance(valor, list) else valor[parte]
            except (KeyError, IndexError, ValueError, TypeError):
                raise RelatorioRecusado(self._onde(caminho, "falta o campo")) from None
        if valor is None or (isinstance(valor, float) and not math.isfinite(valor)):
            raise RelatorioRecusado(self._onde(caminho, "campo sem valor"))
        self.lidos.add(caminho)
        return valor

    @staticmethod
    def _onde(caminho: str, problema: str) -> str:
        arquivo, _, resto = caminho.partition("/")
        return f"{problema} `{resto.replace('/', '.')}` em relatorios/{ARQUIVOS.get(arquivo, arquivo)}"


def carregar(pasta: Path, raiz: Path = Path(".")) -> Dados:
    arquivos = {}
    for nome, arquivo in ARQUIVOS.items():
        try:
            arquivos[nome] = json.loads(_ler(pasta / arquivo))
        except json.JSONDecodeError as erro:
            raise RelatorioRecusado(f"{pasta / arquivo} não é um JSON válido: {erro}") from None
    dados = Dados(arquivos)
    _conferir_marca(dados, arquivos, pasta, raiz)
    return dados


def _ler(caminho: Path) -> bytes:
    try:
        return caminho.read_bytes()
    except FileNotFoundError:
        raise RelatorioRecusado(f"falta o arquivo {caminho}") from None


def _conferir_marca(d: Dados, arquivos: dict[str, dict], pasta: Path, raiz: Path) -> None:
    """A marca de abertura contra `prova.json` e contra os arquivos que ela cita."""
    marca, na_prova = arquivos["aberta"], d("prova/abertura")
    if d("aberta/registro") != REGISTRO:
        raise RelatorioRecusado(f"a marca de abertura cita {d('aberta/registro')}, e o registro é {REGISTRO}")
    for campo in ("captura", "commit_congelado", "registro", "sha256_do_manifesto", "sha256_do_registro", "versoes"):
        if d(f"prova/abertura/{campo}") != d(f"aberta/{campo}"):
            raise RelatorioRecusado(f"relatorios/prova.json e a marca de abertura discordam em `abertura.{campo}`")
    if na_prova.get("correcao") != marca.get("correcao"):
        raise RelatorioRecusado("relatorios/prova.json e a marca de abertura discordam em `abertura.correcao`")
    # a marca ganha o `fim` depois de o resultado ser gravado; o resto da tentativa é igual
    sem_fim = [[{k: v for k, v in tentativa.items() if k != "fim"} for tentativa in d(f"{lado}/tentativas")] for lado in ("prova/abertura", "aberta")]
    if sem_fim[0] != sem_fim[1]:
        raise RelatorioRecusado("relatorios/prova.json e a marca de abertura discordam em `abertura.tentativas`")
    if d("prova/captura") != d("aberta/captura") or d("prova/versoes") != d("aberta/versoes"):
        raise RelatorioRecusado("a captura ou as versões de relatorios/prova.json não são as da marca de abertura")

    manifesto = f"manifestos/captura-{d('aberta/captura')}.json"
    for nome, caminho, registrado in (
        ("relatorios/prova.json", pasta / ARQUIVOS["prova"], _sha_do_resultado(d)),
        (REGISTRO, raiz / REGISTRO, d("aberta/sha256_do_registro")),
        (manifesto, raiz / manifesto, d("aberta/sha256_do_manifesto")),
    ):
        if hashlib.sha256(_ler(caminho)).hexdigest() != registrado:
            raise RelatorioRecusado(f"{nome} não é o que a marca de abertura registra (SHA-256 diferente)")
    citados = set(re.findall(r"\b[0-9a-f]{40}\b", _ler(raiz / REGISTRO).decode("utf-8")))
    if citados != {d("aberta/commit_congelado")}:
        raise RelatorioRecusado(f"o commit congelado da marca de abertura não é o que {REGISTRO} cita")


# --- formato -----------------------------------------------------------------------------


def _n(valor: float, casas: int = 0) -> str:
    """Número no formato brasileiro, com sinal de menos tipográfico."""
    texto = f"{abs(valor):,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"−{texto}" if valor < 0 and texto.strip("0,.") else texto


def _pct(fracao: float, casas: int = 1) -> str:
    return f"{_n(100 * fracao, casas)}%"


def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(linha) + " |" for linha in [cabecalho, ["---"] * len(cabecalho), *linhas])


def _lista(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else f"{', '.join(itens[:-1])} e {itens[-1]}"


def _maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def _metodo(chave: str) -> str:
    return MODELOS.get(chave) or chave.replace("regra-", "regra ")


def _anos(periodo: list[str]) -> str:
    inicio, fim = (data[:4] for data in periodo)
    return inicio if inicio == fim else f"{inicio}–{fim}"


def _faixa(limites: list[float], casas: int = 3) -> str:
    return f"{_n(limites[0], casas)} a {_n(limites[1], casas)}"


# --- leitura dos resultados ---------------------------------------------------------------


def _sha_do_resultado(d: Dados) -> str:
    return d(f"aberta/tentativas/{len(d('aberta/tentativas')) - 1}/fim/sha256_do_resultado")


def _medidas(d: Dados, horizonte: str, metodo: str, arquivo: str = "prova") -> str:
    """Caminho das medidas de um método na prova ou no ensaio."""
    bloco = f"{arquivo}/horizontes/{horizonte}"
    return f"{bloco}/regras/{metodo}" if metodo.startswith("regra-") else f"{bloco}/modelo/medidas"


def _conferir_horizonte(d: Dados, h: str) -> None:
    """O mesmo número aparece em mais de um lugar de `prova.json`: os lugares têm de concordar."""
    bloco = f"prova/horizontes/{h}"
    modelo, referencia = d(f"{bloco}/comparacao/metodo"), d(f"{bloco}/comparacao/referencia")
    if d(f"{bloco}/modelo/metodo") != modelo or d(f"{bloco}/referencia/metodo") != referencia:
        raise RelatorioRecusado(f"em relatorios/prova.json, a comparação de {h} não é entre o modelo e a referência do horizonte")
    regras = sorted(d(f"{bloco}/regras"))
    perdas = {m: d(f"{_medidas(d, h, m)}/geral/log_loss/valor") for m in (modelo, *regras)}
    outros = [(m, d(f"{bloco}/log_loss_absoluto/{m}/log_loss"), "log_loss_absoluto") for m in perdas]
    outros += [(modelo, d(f"{bloco}/comparacao/log_loss/metodo"), "comparacao"), (referencia, d(f"{bloco}/comparacao/log_loss/referencia"), "comparacao")]
    outros += [(r, d(f"{bloco}/contra_cada_regra/{r}/log_loss/referencia"), "contra_cada_regra") for r in regras]
    for metodo, valor, lugar in outros:
        if abs(valor - perdas[metodo]) > FOLGA:
            raise RelatorioRecusado(f"o log loss de {metodo} em {h} não é o mesmo em `geral` e em `{lugar}`, em relatorios/prova.json")
    menor = min(regras, key=perdas.get)
    if perdas[referencia] > perdas[menor] + FOLGA:
        raise RelatorioRecusado(f"a referência de {h} em relatorios/prova.json é a {referencia}, e a regra de menor log loss é a {menor}")
    for metodo, lado in ((modelo, "metodo"), (referencia, "referencia")):
        if abs(d(f"{_medidas(d, h, metodo)}/geral/erro_de_calibracao/valor") - d(f"{bloco}/comparacao/erro_de_calibracao/{lado}")) > FOLGA:
            raise RelatorioRecusado(f"o erro de calibração de {metodo} em {h} não é o mesmo em `geral` e em `comparacao`, em relatorios/prova.json")
    if len({d(f"prova/vereditos/{h}"), d(f"{bloco}/veredito"), d(f"{bloco}/comparacao/veredito")}) != 1:
        raise RelatorioRecusado(f"o veredito de {h} em relatorios/prova.json não é o mesmo em `vereditos`, no horizonte e em `comparacao`")
    for recorte in ("ano", "origem_da_orientacao") if h == "H3" else ("ano",):
        grupos = f"{_medidas(d, h, modelo)}/recortes/{recorte}"
        if sum(d(f"{grupos}/{g}/votos") for g in d(grupos)) != d(f"{_medidas(d, h, modelo)}/geral/votos"):
            raise RelatorioRecusado(f"os votos por `{recorte}` em {h} não somam o total, em relatorios/prova.json")


def _comparacao(d: Dados, h: str) -> dict:
    """A comparação do veredito, conferida com o critério do protocolo."""
    _conferir_horizonte(d, h)
    base = f"prova/horizontes/{h}/comparacao"
    c = {
        "modelo": d(f"{base}/metodo"), "regra": d(f"{base}/referencia"), "veredito": d(f"{base}/veredito"),
        "ll": d(f"{base}/log_loss/metodo"), "ll_regra": d(f"{base}/log_loss/referencia"), "reducao": d(f"{base}/reducao_percentual"),
        "intervalo": [d(f"{base}/diferenca_de_log_loss/intervalo/{i}") for i in (0, 1)],
        "erro": d(f"{base}/erro_de_calibracao/metodo"), "erro_regra": d(f"{base}/erro_de_calibracao/referencia"),
    }  # fmt: skip
    c["calibrado"] = c["erro"] - c["erro_regra"] <= TOLERANCIA_DE_CALIBRACAO + FOLGA
    c["reduz"] = c["reducao"] >= REDUCAO_MINIMA - FOLGA
    esperado = NAO if c["intervalo"][1] >= 0 else COM if c["reduz"] and c["calibrado"] else SEM
    if c["veredito"] != esperado:
        raise RelatorioRecusado(f"o veredito de {h} em relatorios/prova.json ({c['veredito']}) não é o que os números dão pelo critério do protocolo ({esperado})")
    return c


def _explicacao(c: dict) -> str:
    """Por que o veredito é este."""
    if c["veredito"] == NAO:
        if c["intervalo"][0] > 0:
            return f"o intervalo da diferença exclui zero a favor da {_metodo(c['regra'])}: a regra é melhor que o modelo"
        return "o intervalo da diferença inclui zero: não dá para dizer que o modelo é melhor"
    if c["veredito"] == COM:
        return f"o intervalo da diferença exclui zero, a redução é de pelo menos {REDUCAO_MINIMA}% e a calibração não piora"
    faltas = []
    if not c["reduz"]:
        faltas.append(f"a redução fica abaixo dos {REDUCAO_MINIMA}% exigidos")
    if not c["calibrado"]:
        faltas.append(f"a calibração piora mais que a tolerância de {_n(TOLERANCIA_DE_CALIBRACAO, 2)}")
    return f"o intervalo da diferença exclui zero, mas {_lista(faltas)}"


def _calibracao(c: dict) -> str:
    numeros = f"erro de {_n(c['erro'], 3)} contra {_n(c['erro_regra'], 3)}"
    if not c["calibrado"]:
        return f"A calibração do modelo é pior que a da {_metodo(c['regra'])}: {numeros}."
    if c["erro"] > c["erro_regra"]:
        return f"O erro de calibração do modelo é maior que o da {_metodo(c['regra'])}, dentro da tolerância de {_n(TOLERANCIA_DE_CALIBRACAO, 2)}: {numeros}."
    return f"A calibração do modelo não é pior que a da {_metodo(c['regra'])}: {numeros}."


def _batidas(d: Dados, h: str, c: dict) -> list[str]:
    """Regras, fora a melhor, que o modelo supera com intervalo que exclui zero."""
    contra = f"prova/horizontes/{h}/contra_cada_regra"
    return [r for r in sorted(d(contra)) if r != c["regra"] and d(f"{contra}/{r}/diferenca_de_log_loss/intervalo/1") < 0]


def _resposta(d: Dados, comparacoes: dict[str, dict]) -> str:
    vencem = [h for h in HORIZONTES if comparacoes[h]["veredito"] != NAO]
    perdem = [h for h in HORIZONTES if h not in vencem]
    if not perdem:
        return "Nos três momentos o modelo venceu a melhor regra simples."
    frase = f"O modelo só venceu a melhor regra simples {_lista([QUANDO[h] for h in vencem])}." if vencem else "Em nenhum dos três momentos o modelo venceu a melhor regra simples."
    onde = _maiuscula(_lista([QUANDO[h] for h in perdem]))
    if all(_batidas(d, h, comparacoes[h]) for h in perdem):
        return f"{frase} {onde}, ele tem log loss menor que o de regras mais fracas, mas não vence a melhor."
    return f"{frase} {onde}, não." if vencem else frase


def _tres_periodos(d: Dados) -> list[dict]:
    """Log loss em H3 nos três períodos de teste. As regras do desenvolvimento vêm de `regras.json`."""
    linhas = []
    for nome, rotulo in (("rodada-1", "Desenvolvimento, rodada 1"), ("rodada-2", "Desenvolvimento, rodada 2")):
        regras = f"regras/rodadas/{nome}/H3"
        linhas.append({
            "rotulo": rotulo, "teste": _anos(d(f"{regras}/teste")), ARVORES: d(f"ciclo/rodadas/{nome}/H3/candidatos/{ARVORES}/log_loss"),
            **{r: d(f"{regras}/regras/{r}/geral/log_loss/valor") for r in (R8, R6)},
        })  # fmt: skip
    linhas.append({"rotulo": "**Prova**", "teste": _anos(d(f"{H3}/teste")), **{m: d(f"{_medidas(d, 'H3', m)}/geral/log_loss/valor") for m in (ARVORES, R8, R6)}})
    for linha in linhas:
        linha["reducao"] = 100 * (1 - linha[ARVORES] / linha[R8])
    return linhas


def _por_origem(d: Dados) -> list[dict]:
    total, saida = d(f"{_medidas(d, 'H3', ARVORES)}/geral/votos"), []
    for chave, rotulo in ORIGENS.items():
        modelo, regra = (f"{_medidas(d, 'H3', m)}/recortes/origem_da_orientacao/{chave}" for m in (ARVORES, R8))
        votos = d(f"{modelo}/votos")
        saida.append({"chave": chave, "rotulo": rotulo, "votos": votos, "parcela": votos / total, "modelo": _com_intervalo(d, modelo), "regra": _com_intervalo(d, regra)})
    return saida


def _com_intervalo(d: Dados, caminho: str, medida: str = "log_loss") -> tuple[float, list[float]]:
    return d(f"{caminho}/{medida}/valor"), [d(f"{caminho}/{medida}/intervalo/{i}") for i in (0, 1)]


# --- texto -------------------------------------------------------------------------------


def _secao_resposta(d: Dados, comparacoes: dict) -> list[str]:
    linhas = [
        [f"**{h}**, {QUANDO[h]}", _maiuscula(_metodo(c["modelo"])), _maiuscula(_metodo(c["regra"])), _n(c["ll"], 3), _n(c["ll_regra"], 3), f"{_n(c['reducao'], 1)}%", _faixa(c["intervalo"]), f"**{_maiuscula(c['veredito'])}**"]
        for h, c in comparacoes.items()
    ]
    tentativas = len(d("aberta/tentativas"))
    abertura = "A prova foi aberta uma única vez, com o método congelado antes"
    abertura += "." if tentativas == 1 else f", e o programa precisou de {tentativas} tentativas para terminar."
    if d("prova/abertura_em_duas_etapas"):
        abertura += " O resultado saiu depois de uma correção do programa, isto é, de uma abertura em duas etapas."
    return [
        "## Resposta em uma tela", "",
        "**Pergunta.** Usando só o que era público antes de cada votação nominal do Plenário da Câmara, dá para prever o voto de cada deputado melhor do que regras simples?", "",
        f"**Resposta.** {_resposta(d, comparacoes)}", "",
        f"**Como ler.** O log loss mede o erro de uma probabilidade: quanto menor, melhor. Quem diz 50% para todo voto tira {_n(LN2, 3)}. A diferença é o log loss do modelo menos o da regra: negativa favorece o modelo. As contas são feitas antes do arredondamento.", "",
        _tabela(["Momento da previsão", "Modelo", "Melhor regra na prova", "Log loss do modelo", "Log loss da regra", "Redução", f"Diferença, intervalo de {CONFIANCA}%", "Veredito"], linhas), "",
        *[f"- **{h}:** {_explicacao(c)}." for h, c in comparacoes.items()],
        "- **H3 depende de uma suposição:** a de que as orientações das bancadas eram públicas antes do primeiro voto. A fonte não informa a hora de cada orientação. É o [limite 1](#o-que-o-resultado-não-sustenta).",
        f"- {abertura}",
    ]  # fmt: skip


def _secao_comparado(d: Dados) -> list[str]:
    periodos = []
    for nome, rotulo in (("rodada-1", "Desenvolvimento, rodada 1"), ("rodada-2", "Desenvolvimento, rodada 2")):
        base = f"ciclo/rodadas/{nome}/H3"
        periodos.append([rotulo, _anos(d(f"{base}/treino")), _anos(d(f"{base}/teste")), _n(d(f"{base}/votacoes_de_teste"))])
    periodos.append(["**Prova**", _anos(d(f"{H3}/treino")), f"**{_anos(d(f'{H3}/teste'))}**", _n(d(f"{H3}/votacoes_de_teste"))])
    return [
        "## O que foi comparado", "",
        "A previsão é condicional: supõe que a votação acontece e que se sabe qual proposição está em jogo. O alvo é o voto Sim ou Não de quem votou Sim ou Não. As definições completas estão no [protocolo](protocolo.md).", "",
        "**Três momentos de previsão**, chamados de horizontes:", "",
        _tabela(["Horizonte", "Quando", "O que se pode usar"], [
            ["H1", "0h do dia da sessão", "O que ficou público antes do dia"],
            ["H2", "Primeiro voto da votação", "H1 mais o que ficou público no dia, antes do primeiro voto"],
            ["H3", "O mesmo de H2", "H2 mais a orientação das bancadas para a própria votação"],
        ]), "",
        "**Oito regras simples.** Cada uma separa os votos em grupos e prevê, para cada grupo, a frequência de Sim que ele teve no treino:", "",
        _tabela(["Nº", "Regra", "O que usa", "Horizontes"], [
            ["1", "Taxa de Sim", "Frequência geral de Sim", "H1, H2, H3"],
            ["2", "Histórico do deputado", "Taxa de Sim do deputado em votações passadas", "H1, H2, H3"],
            ["3", "Histórico do partido", "Taxa de Sim do partido no mesmo tipo de proposição", "H1, H2, H3"],
            ["4", "Continuidade no dia", "O que o deputado fez na votação anterior do mesmo dia", "H2, H3"],
            ["5", "Orientação do Governo", "Sim ou Não do Governo para a votação", "H3"],
            ["6", "Orientação do partido", "Sim ou Não do partido, da federação ou do bloco", "H3"],
            ["7", "Lado do Governo", "Alinhamento do partido ao Governo, origem da proposição e, a partir de H2, o objeto votado", "H1, H2, H3"],
            ["8", "Orientação e afinidade", "Orientação do partido e afinidade do deputado com as bancadas que orientaram", "H3"],
        ]), "",
        "**Dois modelos.** O modelo de regras, uma regressão logística, combina as probabilidades das regras; vai à prova em H1 e H2. O modelo de árvores, um conjunto de árvores de decisão ajustadas em sequência, usa todas as variáveis do projeto; vai à prova em H3. A descrição de cada um está no [registro do ciclo 1](ciclos/ciclo-1.md).", "",
        "**Períodos.** O método foi desenvolvido em duas rodadas e só depois medido na prova:", "",
        _tabela(["Uso", "Treino", "Teste", "Votações no teste"], periodos), "",
        f"**Critério de veredito**, por horizonte, contra a regra de menor log loss na própria prova. O intervalo de {CONFIANCA}% vem de reamostrar dias de votação:", "",
        _tabela(["Veredito", "Condição"], [
            ["Vence com relevância", f"O intervalo da diferença exclui zero, o log loss cai pelo menos {REDUCAO_MINIMA}% e o erro de calibração não sobe mais que {_n(TOLERANCIA_DE_CALIBRACAO, 2)}"],
            ["Vence sem relevância", "O intervalo exclui zero, mas falta uma das outras duas condições"],
            ["Não vence", "O intervalo inclui zero ou favorece a regra"],
        ]),
    ]  # fmt: skip


def _sempre_o_mesmo(d: Dados, h: str, c: dict) -> tuple[str, float]:
    """O lado majoritário dos votos do horizonte e o acerto de quem o diz sempre."""
    taxa = d(f"{_medidas(d, h, c['modelo'])}/geral/taxa_de_sim")
    return ("Sim", taxa) if taxa >= 0.5 else ("Não", 1 - taxa)


def _fora_da_medida(d: Dados) -> str:
    """Por que a base tem mais votações no período do que a medida usa."""
    na_base, fora = d("base/prova/votacoes"), d("base/prova/reconciliacao/nao_elegiveis")
    na_medida = d(f"{_medidas(d, 'H3', ARVORES)}/geral/votacoes")
    if na_base - fora != na_medida:
        raise RelatorioRecusado(f"relatorios/base.json tem {na_base} votações no período da prova, {fora} não elegíveis, e relatorios/prova.json mede {na_medida}: a conta não fecha")
    return f"A base tem {_n(na_base)} votações no período, em {_n(d('base/prova/dias'))} dias. Ficam fora {_n(fora)} não elegíveis: para entrar, a votação precisa ter voto aberto, que confira com o placar oficial e não repita o de outra votação ([seção 2 do protocolo](protocolo.md#2-o-que-é-previsto)). A medida usa as outras {_n(na_medida)}, em {_n(d(f'{_medidas(d, "H3", ARVORES)}/geral/dias'))} dias."


def _secao_resultado(d: Dados, comparacoes: dict) -> list[str]:
    tamanho = [[h, *(_n(d(f"{_medidas(d, h, c['modelo'])}/geral/{campo}")) for campo in ("votacoes", "votos", "dias"))] for h, c in comparacoes.items()]
    todos = [["Modelo", *(_n(d(f"prova/horizontes/{h}/log_loss_absoluto/{c['modelo']}/log_loss"), 3) for h, c in comparacoes.items())]]
    for numero in range(1, 9):
        linha = [f"Regra {numero}"]
        for h, c in comparacoes.items():
            regra = f"regra-{numero}"
            existe = regra in d(f"prova/horizontes/{h}/regras")
            valor = _n(d(f"prova/horizontes/{h}/log_loss_absoluto/{regra}/log_loss"), 3) if existe else "–"
            linha.append(f"**{valor}**" if regra == c["regra"] else valor)
        todos.append(linha)
    apoio = []
    for h, c in comparacoes.items():
        for metodo in (c["modelo"], c["regra"]):
            geral = f"{_medidas(d, h, metodo)}/geral"
            apoio.append([h, _maiuscula(_metodo(metodo)), _pct(d(f"{geral}/acuracia/valor")), _n(d(f"{geral}/brier/valor"), 3), _n(d(f"{geral}/erro_de_calibracao/valor"), 3)])
        sempre, acerto = _sempre_o_mesmo(d, h, c)
        apoio.append([h, f"Dizer sempre {sempre}", _pct(acerto), "–", "–"])
    votos = {h: d(f"{_medidas(d, h, c['modelo'])}/geral/votos") for h, c in comparacoes.items()}
    texto = ["## Resultado na prova", "", _tabela(["Horizonte", "Votações", "Votos Sim ou Não", "Dias"], tamanho), "", _fora_da_medida(d), ""]
    if votos["H1"] != votos["H2"]:
        texto += ["O número de votos muda um pouco entre H1 e H2 porque só contam os deputados que estavam em exercício no instante da previsão.", ""]
    return [
        *texto,
        "![Log loss de cada método na prova, por horizonte](relatorio-prova-por-horizonte.png)", "",
        f"Log loss de todos os métodos. Em negrito, a melhor regra de cada horizonte; o traço indica regra que não existe naquele horizonte. Dizer sempre 50% dá {_n(LN2, 3)}.", "",
        _tabela(["Método", *HORIZONTES], todos), "",
        "Outras medidas, do modelo e da melhor regra. A linha \"Dizer sempre\" é o ponto de comparação do acerto: o de quem dá a todos os votos a resposta mais comum.", "",
        _tabela(["Horizonte", "Método", "Acerto", "Brier", "Erro de calibração"], apoio), "",
        "- **Acerto** (acurácia): parcela dos votos em que o lado mais provável foi o que ocorreu.",
        "- **Brier:** média do quadrado da distância entre a probabilidade e o que ocorreu. Quanto menor, melhor.",
        f"- **Erro de calibração:** distância média entre a probabilidade prevista e a frequência observada, em {FAIXAS_DE_CALIBRACAO} faixas com o mesmo número de votos. Quanto menor, melhor.",
    ]  # fmt: skip


def _h3_periodos(d: Dados) -> list[str]:
    periodos = _tres_periodos(d)
    r1, r2, prova = periodos
    texto = [
        "### Desenvolvimento e prova", "", "![Log loss em H3 nos três períodos de teste](relatorio-h3-por-periodo.png)", "",
        _tabela(["Período", "Teste", "Modelo de árvores", "Regra 8", "Regra 6", "Redução contra a regra 8"], [[p["rotulo"], p["teste"], *(_n(p[m], 3) for m in (ARVORES, R8, R6)), f"{_n(p['reducao'], 1)}%"] for p in periodos]), "",
    ]  # fmt: skip
    if all(prova[m] > max(r1[m], r2[m]) for m in (ARVORES, R8, R6)):
        texto.append("- Os três métodos tiveram log loss maior na prova que no desenvolvimento.")
    if prova["reducao"] < min(r1["reducao"], r2["reducao"]):
        texto.append("- A redução contra a regra 8 foi menor na prova que nas duas rodadas do desenvolvimento.")
    texto.append("- **De onde vêm os números do desenvolvimento:** os do modelo, de `relatorios/ciclo-1.json`; os das regras 6 e 8, de `relatorios/regras.json`. O arquivo do ciclo é anterior à regra 8 e compara o modelo com a regra 6. A redução contra a regra 8 é calculada aqui, a partir dos dois arquivos.")
    return texto


def _h3_recortes(d: Dados) -> list[str]:
    def linha(rotulo: list[str], modelo: tuple, regra: tuple) -> list[str]:
        return [*rotulo, _n(modelo[0], 3), _faixa(modelo[1]), _n(regra[0], 3), _faixa(regra[1])]

    anos, por_ano = f"{_medidas(d, 'H3', ARVORES)}/recortes/ano", []
    for ano in sorted(d(anos)):
        modelo, regra = (f"{_medidas(d, 'H3', m)}/recortes/ano/{ano}" for m in (ARVORES, R8))
        por_ano.append(linha([ano, _n(d(f"{modelo}/votos"))], _com_intervalo(d, modelo), _com_intervalo(d, regra)))
    origens = _por_origem(d)
    menores = [o["rotulo"].lower() for o in origens if o["modelo"][0] < o["regra"][0]]
    nenhuma = next(o for o in origens if o["chave"] == "nenhuma")
    if len(menores) == len(origens):
        leitura = "O log loss do modelo é menor que o da regra 8 nas quatro origens."
    elif menores:
        leitura = f"O log loss do modelo é menor que o da regra 8 só nestas origens: {_lista(menores)}."
    else:
        leitura = "O log loss do modelo não é menor que o da regra 8 em nenhuma origem."
    colunas = ["Modelo", f"Intervalo de {CONFIANCA}%", "Regra 8", f"Intervalo de {CONFIANCA}%"]
    return [
        "### Por ano e por origem da orientação", "",
        "Estas leituras foram declaradas antes de abrir a prova. **Elas não mudam o veredito, que é o geral.**", "",
        _tabela(["Ano", "Votos", *colunas], por_ano), "",
        "A origem diz de onde vem a orientação que vale para o partido do deputado: do próprio partido, da federação, do bloco ou de nenhum deles.", "",
        "![Log loss em H3 por origem da orientação](relatorio-h3-por-origem.png)", "",
        _tabela(["Origem", "Votos", "Parcela", *colunas], [linha([o["rotulo"], _n(o["votos"]), _pct(o["parcela"])], o["modelo"], o["regra"]) for o in origens]), "",
        f"- **{_pct(nenhuma['parcela'])} dos votos da prova estão em \"nenhuma\"**: o partido do deputado não tinha orientação própria, de federação nem de bloco.",
        f"- {leitura}",
        "- O intervalo é o de cada método, e não o da diferença entre os dois. Os arquivos do resultado não trazem o intervalo da diferença por ano nem por origem.",
    ]  # fmt: skip


def _h3_grupos(d: Dados) -> list[str]:
    """Todos os partidos e todos os tipos de proposição, inclusive onde o modelo fica atrás."""
    contagens, tabelas = [], []
    for recorte, nome, plural in (("partido", "Partido", "partidos"), ("tipo_proposicao", "Tipo", "tipos de proposição")):
        do_modelo, da_regra = (f"{_medidas(d, 'H3', m)}/recortes/{recorte}" for m in (ARVORES, R8))
        grupos = sorted(d(do_modelo), key=lambda g: (-d(f"{do_modelo}/{g}/votos"), g))
        if set(grupos) != set(d(da_regra)):
            raise RelatorioRecusado(f"o modelo e a regra 8 não têm os mesmos grupos em `recortes.{recorte}`, em relatorios/prova.json")
        linhas, atras = [], []
        for grupo in grupos:
            votos, dias = d(f"{do_modelo}/{grupo}/votos"), d(f"{do_modelo}/{grupo}/dias")
            valores, celulas = [], []
            for lado in (do_modelo, da_regra):
                valores.append(d(f"{lado}/{grupo}/log_loss/valor"))
                # com um dia só não há o que reamostrar, e o arquivo não traz intervalo
                celulas += [_n(valores[-1], 3), _faixa(_com_intervalo(d, f"{lado}/{grupo}")[1]) if dias > 1 else "–"]
            maior = valores[0] > valores[1]
            if maior:
                atras.append((grupo, votos))
            linhas.append([grupo, _n(votos), _n(dias), *celulas, "**Sim**" if maior else ""])
        quais = f" ({_lista([g for g, _ in atras])}; {_n(sum(v for _, v in atras))} votos)" if atras else ""
        contagens.append(f"em {_n(len(atras))} de {_n(len(grupos))} {plural}{quais}")
        tabelas += ["", _tabela([nome, "Votos", "Dias", "Modelo", f"Intervalo de {CONFIANCA}%", "Regra 8", f"Intervalo de {CONFIANCA}%", "Modelo maior?"], linhas)]
    return [
        "### Por partido e por tipo de proposição", "",
        f"**O log loss do modelo é maior que o da regra 8** {_lista(contagens)}. As tabelas trazem todos os grupos, do maior para o menor, e a última coluna marca esses casos.", "",
        "Os intervalos são de cada método, e não da diferença entre os dois: não dizem se a vantagem de um lado ou do outro, em cada grupo, está estabelecida. Grupos com poucos votos ou poucos dias dizem pouco. O traço indica grupo de um dia só, sem intervalo. Estas leituras também não mudam o veredito.",
        *tabelas, "",
        "O partido é o último do deputado que era público no instante da previsão, e as siglas dos tipos são as da Câmara.",
    ]  # fmt: skip


def _h3_calibracao(comparacoes: dict) -> list[str]:
    return [
        "### Calibração", "", "![Probabilidade prevista e frequência observada em H3](relatorio-h3-calibracao.png)", "",
        "Um método calibrado acerta o tamanho da própria dúvida: entre os votos a que ele dá a mesma chance de Sim, a parcela que de fato foi Sim é igual a essa chance. No gráfico, isso é estar sobre a diagonal.", "",
        _calibracao(comparacoes["H3"]),
    ]  # fmt: skip


def _h3_divergencia(d: Dados) -> list[str]:
    linhas, empatada = [], False
    for arquivo, rotulo in (("prova", f"Prova, {_anos(d(f'{H3}/teste'))}"), ("ensaio", f"Desenvolvimento, {_anos(d('ensaio/horizontes/H3/teste'))}")):
        for metodo in (ARVORES, R8, R6):
            base = f"{_medidas(d, 'H3', metodo, arquivo)}/divergencia"
            valores = [d(f"{base}/ordenacao/proporcao_{corte}") for corte in ("no_topo_de_1_pct", "nos_n_primeiros", "no_topo_de_10_pct")]
            empatada |= metodo == R6 and len(set(valores)) == 1
            linhas.append([rotulo, _maiuscula(_metodo(metodo)), _pct(d(f"{base}/taxa_de_divergencia")), *map(_pct, valores)])
    prova, ensaio = (f"{_medidas(d, 'H3', ARVORES, a)}/divergencia" for a in ("prova", "ensaio"))
    probabilidades = []
    for metodo in (ARVORES, R8):
        base = f"{_medidas(d, 'H3', metodo)}/divergencia"
        medidas = [_com_intervalo(d, base, medida) for medida in ("log_loss", "brier")]
        probabilidades.append([_maiuscula(_metodo(metodo)), *(parte for valor, limites in medidas for parte in (_n(valor, 3), _faixa(limites))), _pct(d(f"{base}/probabilidade_media_de_divergir")), _pct(d(f"{base}/taxa_de_divergencia"))])
    no_topo = [[d(f"{lado}/votos") * parte / 100 for lado in (prova, ensaio)] for parte in (1, 10)]
    votos, total = d(f"{prova}/votos"), d(f"{_medidas(d, 'H3', ARVORES)}/geral/votos")
    texto = [
        "### Quem diverge da orientação", "",
        "O evento aqui é votar diferente da orientação do partido, medido em todos os votos com orientação Sim ou Não. Nada nesta parte entra no veredito.", "",
        "**A probabilidade de divergir**, na prova:", "",
        _tabela(["Método", "Log loss", f"Intervalo de {CONFIANCA}%", "Brier", f"Intervalo de {CONFIANCA}%", "Taxa de divergência prevista", "Taxa observada"], probabilidades), "",
        "**A ordem dos votos.** Medida descritiva e sem intervalo. Os votos são postos em ordem, do mais ao menos provável de contrariar a orientação do partido, e se conta quantos do topo de fato a contrariaram. A comparação é com a taxa geral de divergência.", "",
        _tabela(["Período", "Método", "Taxa geral", "No 1% do topo", "Nos N primeiros", "Nos 10% do topo"], linhas), "",
        f"- **Só cobre votos com orientação Sim ou Não:** {_n(votos)} dos {_n(total)} votos da prova ({_pct(votos / total)}). No desenvolvimento são {_n(d(f'{ensaio}/votos'))}. Ficam fora os votos sem orientação e aqueles em que a orientação não era Sim nem Não.",
        f"- O 1% do topo são cerca de {_n(no_topo[0][0])} votos na prova e {_n(no_topo[0][1])} no desenvolvimento; os 10%, cerca de {_n(no_topo[1][0])} e {_n(no_topo[1][1])}.",
        f"- N é o número de divergências que ocorreram: {_n(d(f'{prova}/ordenacao/divergencias'))} na prova e {_n(d(f'{ensaio}/ordenacao/divergencias'))} no desenvolvimento.",
        "- Os números do desenvolvimento são do ensaio do programa da prova (`relatorios/prova-ensaio.json`).",
    ]  # fmt: skip
    if empatada:
        texto.append("- A regra 6 dá a mesma probabilidade a um grupo grande de votos. Empates contam em proporção, e por isso os três cortes dela saem iguais.")
    return texto


def _h3_disputadas(d: Dados) -> list[str]:
    linhas, faixas = [], []
    for metodo in (ARVORES, R8):
        base = f"{_medidas(d, 'H3', metodo)}/votacoes_disputadas/medidas"
        valor, limites = _com_intervalo(d, base)
        faixas.append(limites)
        linhas.append([_maiuscula(_metodo(metodo)), _n(valor, 3), _faixa(limites), _pct(d(f"{base}/acuracia/valor"))])
    base = f"{_medidas(d, 'H3', ARVORES)}/votacoes_disputadas/medidas"
    sobrepoem = faixas[0][0] <= faixas[1][1] and faixas[1][0] <= faixas[0][1]
    leitura = "Os intervalos dos dois métodos se sobrepõem, e os arquivos não trazem o intervalo da diferença. **Nas votações disputadas, a vantagem de um método sobre o outro não fica estabelecida.**"
    if not sobrepoem:
        leitura = "Os intervalos dos dois métodos não se sobrepõem. Os arquivos não trazem o intervalo da diferença."
    return [
        "### Votações disputadas", "",
        f"São as que terminaram com 40% a 60% de Sim: {_n(d(f'{base}/votacoes'))} votações, em {_n(d(f'{base}/dias'))} dias, com {_n(d(f'{base}/votos'))} votos. Também é leitura descritiva: o grupo é definido pelo resultado, que ninguém conhece antes, e não entra no veredito.", "",
        _tabela(["Método", "Log loss", f"Intervalo de {CONFIANCA}%", "Acerto"], linhas), "",
        leitura,
    ]  # fmt: skip


def _acerto_de_h1(d: Dados, c: dict) -> str:
    acerto, (sempre, comum) = d(f"{_medidas(d, 'H1', c['modelo'])}/geral/acuracia/valor"), _sempre_o_mesmo(d, "H1", c)
    if abs(acerto - comum) < PRATICAMENTE_IGUAL:
        return f"O acerto do modelo, {_pct(acerto)}, é praticamente o de dizer sempre {sempre}, {_pct(comum)}."
    return f"O modelo acerta {_pct(acerto)} dos votos; dizer sempre {sempre} acerta {_pct(comum)}."


def _secao_h1_h2(d: Dados, comparacoes: dict) -> list[str]:
    texto = ["## H1 e H2 em detalhe", ""]
    for h in ("H1", "H2"):
        c, regra = comparacoes[h], _metodo(comparacoes[h]["regra"])
        linhas, batidas = [], [r.removeprefix("regra-") for r in _batidas(d, h, c)]
        for chave in sorted(d(f"prova/horizontes/{h}/contra_cada_regra")):
            base = f"prova/horizontes/{h}/contra_cada_regra/{chave}"
            valor, limites = _com_intervalo(d, base, "diferenca_de_log_loss")
            linhas.append([_maiuscula(_metodo(chave)) + (" (a melhor)" if chave == c["regra"] else ""), _n(d(f"{base}/log_loss/referencia"), 3), _n(valor, 3), _faixa(limites), f"{_n(d(f'{base}/reducao_percentual'), 1)}%"])
        anos = []
        for ano in sorted(d(f"{_medidas(d, h, c['modelo'])}/recortes/ano")):
            medidos = [_com_intervalo(d, f"{_medidas(d, h, m)}/recortes/ano/{ano}") for m in (c["modelo"], c["regra"])]
            anos.append([ano, _n(d(f"{_medidas(d, h, c['modelo'])}/recortes/ano/{ano}/votos")), *(parte for valor, limites in medidos for parte in (_n(valor, 3), _faixa(limites)))])
        texto += [f"### {h}, {QUANDO[h]}", "", f"**{_maiuscula(c['veredito'])}.** O modelo tem log loss de {_n(c['ll'], 3)} e a {regra}, de {_n(c['ll_regra'], 3)}; {_explicacao(c)}. {_calibracao(c)}", ""]
        if h == "H1":
            texto += [_acerto_de_h1(d, c), ""]
        texto += [_tabela(["Contra", "Log loss da regra", "Diferença", f"Intervalo de {CONFIANCA}%", "Redução"], linhas), ""]
        if batidas and c["veredito"] == NAO:
            nomes = f"da regra {batidas[0]}" if len(batidas) == 1 else f"das regras {_lista(batidas)}"
            texto += [f"O log loss do modelo é menor que o {nomes}, com intervalo que exclui zero, mas o critério é vencer a melhor.", ""]
        texto += [_tabela(["Ano", "Votos", "Modelo", f"Intervalo de {CONFIANCA}%", _maiuscula(regra), f"Intervalo de {CONFIANCA}%"], anos), ""]
    return texto[:-1]


def _secao_placar(d: Dados, comparacoes: dict) -> list[str]:
    c, linhas = comparacoes["H3"], []
    for arquivo, rotulo in (("prova", "Prova"), ("ensaio", "Desenvolvimento, rodada 2")):
        for metodo in (c["modelo"], c["regra"]):
            base = f"{_medidas(d, 'H3', metodo, arquivo)}/placar"
            erro, limites = _com_intervalo(d, base, "erro_absoluto_medio")
            linhas.append([rotulo, _maiuscula(_metodo(metodo)), _n(erro, 1), _faixa(limites, 1), _pct(d(f"{base}/cobertura_do_intervalo_de_95/valor")), _n(d(f"{base}/largura_media_do_intervalo"), 1)])
    base = f"{_medidas(d, 'H3', c['modelo'])}/placar"
    cobertura = d(f"{base}/cobertura_do_intervalo_de_95/valor")
    leitura = f"O intervalo previsto deveria conter o placar real em {CONFIANCA}% das votações. O do modelo o contém em {_pct(cobertura)}."
    if 100 * cobertura < CONFIANCA:
        leitura += " Os votos de uma mesma votação erram juntos, e o intervalo não conta com isso; uma probabilidade errada para a votação inteira tem o mesmo efeito. **O placar previsto não é utilizável como está.**"
    folga = "O intervalo é calculado como se os votos fossem independentes, com meio voto de folga de cada lado, porque o placar é um número inteiro (correção de continuidade)."
    return [
        "## Placar", "",
        f"Somando as probabilidades de uma votação, sai uma previsão do número de votos Sim. Em H3, com média de {_n(d(f'{base}/votos_por_votacao'))} votos Sim ou Não por votação:", "",
        _tabela(["Período", "Método", "Erro médio, em votos", f"Intervalo de {CONFIANCA}% do erro", "Placar real dentro do intervalo previsto", "Largura média do intervalo previsto, em votos"], linhas), "",
        leitura, "",
        folga,
    ]  # fmt: skip


def _secao_limites(d: Dados, comparacoes: dict) -> list[str]:
    c = comparacoes["H3"]
    vias = {ano: d(f"base/{lado}/via_da_orientacao_por_ano_pct/{ano}/nenhuma") for lado in ("desenvolvimento", "prova") for ano in sorted(d(f"base/{lado}/via_da_orientacao_por_ano_pct"))}
    antes = [vias[a] for a in d("base/desenvolvimento/via_da_orientacao_por_ano_pct")]
    da_prova = [f"em {a}, {_n(vias[a], 1)}%" for a in sorted(d("base/prova/via_da_orientacao_por_ano_pct"))]
    parada = [d(f"base/{lado}/reconciliacao/pct_que_diverge_contando_perdidas") for lado in ("desenvolvimento", "prova")]
    ampla = [d(f"base/{lado}/reconciliacao/pct_que_diverge_contando_todas") for lado in ("desenvolvimento", "prova")]
    situacao = "abaixo dos dois limites" if max(parada) < LIMITE_ORIGINAL else f"abaixo de {LIMITE_DA_PARADA}%, mas não de {LIMITE_ORIGINAL}%" if max(parada) <= LIMITE_DA_PARADA else f"acima de {LIMITE_DA_PARADA}%"
    acertos = [d(f"{_medidas(d, 'H3', m)}/geral/acuracia/valor") for m in (c["modelo"], c["regra"])]
    acerto = f"**O acerto simples muda pouco em H3.** O modelo acerta {_pct(acertos[0])} dos votos e a {_metodo(c['regra'])}, {_pct(acertos[1])}."
    if c["veredito"] != NAO:
        acerto += " O ganho medido é de qualidade da probabilidade, e não de muitos votos a mais acertados."
    itens = [
        "**A hora da orientação não é medida.** H3 supõe que as orientações de todas as bancadas eram públicas antes do primeiro voto. A fonte não informa a que hora cada uma foi dada, e o resultado de H3 depende dessa suposição.",
        f"**A falta de orientação na prova quase não existia no desenvolvimento.** Parcela dos votos sem orientação de partido, federação ou bloco: {_lista(da_prova)}. No desenvolvimento foi de {_n(min(antes), 1)}% a {_n(max(antes), 1)}% por ano. O vazio vem da fonte (decisão D-075), e o resultado geral mistura situações diferentes.",
        "**As regras 7 e 8 entraram depois de vistos resultados do desenvolvimento** (decisões D-065 e D-072). Elas só podem dificultar a vitória do modelo, mas não foram escolhidas às cegas.",
        "**Uma variável mudou depois do registro do ciclo 1.** É a afinidade do deputado com as bancadas; a mudança veio antes de qualquer modelo ser medido, e fica declarada como desvio (decisão D-071).",
        f"**Um limite de qualidade da base foi afrouxado depois de visto o número.** A divergência aceita entre os votos e o placar oficial subiu de {LIMITE_ORIGINAL}% para {LIMITE_DA_PARADA}% das votações quando a medida deu {_n(MEDIDA_DA_PARADA, 2)}% (decisão D-027). A medida final, {_n(parada[0], 2)}% no desenvolvimento e {_n(parada[1], 2)}% na prova, ficou {situacao}. Contando também votações sem quórum, que não produziram resultado, ela é de {_n(ampla[0], 2)}% e {_n(ampla[1], 2)}%.",
        "**São três comparações, sem correção para comparações múltiplas.** Quanto mais comparações, maior a chance de uma dar certo por acaso; por isso as três são mostradas.",
        acerto,
        "**Não há modelo de participação.** Prever quem vota, obstrui ou falta era um alvo secundário aprovado e não foi construído. Tudo aqui vale para quem votou Sim ou Não.",
        "**A execução da prova não foi repetida por terceiros.** O programa recusa rodar de novo. Uma conferência independente depende de uma decisão sobre o uso de 2025–2026 daqui em diante.",
        f"**Falta conferência humana.** Uma amostra de {VOTACOES_DA_CURADORIA} votações, para verificar se a base identifica certo o que estava sendo votado, ainda não foi conferida por pessoas.",
    ]  # fmt: skip
    return ["## O que o resultado não sustenta", "", *[f"{i}. {item}" for i, item in enumerate(itens, 1)]]


def _secao_abertura(d: Dados) -> list[str]:
    inicio = datetime.fromisoformat(d("prova/execucao/inicio"))
    if inicio.utcoffset() != timedelta(hours=-3):
        raise RelatorioRecusado("`execucao.inicio` em relatorios/prova.json não está em hora de Brasília")
    conferencia = "prova/conferencia_do_desenvolvimento"
    tabelas = {t: d(f"{conferencia}/por_tabela/{t}/diferem") for t in sorted(d(f"{conferencia}/por_tabela"))}
    diferentes = [f"`{t}` ({_n(n)})" for t, n in tabelas.items() if n]
    texto_conferencia = f"Antes de usar os dados, o programa montou de novo as tabelas do desenvolvimento e as comparou com as gravadas. Unidades que diferem: {_n(d(f'{conferencia}/unidades_que_diferem'))}"
    texto_conferencia += f", em {_lista(diferentes)}. " if diferentes else ". "
    texto_conferencia += "**A diferença atinge o que o método lê**, e o resultado precisa ser lido com essa ressalva." if d(f"{conferencia}/atinge_o_que_o_metodo_le") else "Nenhuma está no que o método lê."
    versoes = ", ".join([f"Python {d('prova/versoes/python')}", *(f"{b} {d(f'prova/versoes/dependencias/{b}')}" for b in BIBLIOTECAS)])
    return [
        "## Como a prova foi aberta", "",
        _tabela(["Item", "Valor"], [
            ["Registro de abertura", f"[`{d('aberta/registro')}`]({Path(d('aberta/registro')).name})"],
            ["SHA-256 do registro", f"`{d('aberta/sha256_do_registro')}`"],
            ["Commit do método congelado", f"`{d('aberta/commit_congelado')}`"],
            ["Commit da marca de abertura", f"`{d('prova/commit')}`"],
            ["Captura dos dados", d("prova/captura")],
            ["SHA-256 do manifesto dos dados", f"`{d('aberta/sha256_do_manifesto')}`"],
            ["Versões", versoes],
            ["Início", inicio.strftime("%d/%m/%Y, %Hh%M (Brasília)")],
            ["Duração", f"{_n(d('prova/execucao/segundos') / 60)} minutos"],
            ["Tentativas", _n(len(d("aberta/tentativas")))],
            ["Correção depois de aberta", "Sim: abertura em duas etapas" if d("prova/abertura_em_duas_etapas") else "Não"],
            ["SHA-256 do resultado (`relatorios/prova.json`)", f"`{_sha_do_resultado(d)}`"],
        ]), "",
        "O commit da marca foi feito pelo programa antes de ler o período da prova.", "",
        texto_conferencia, "",
        "O que já tinha sido visto de 2025–2026 antes da abertura está listado na [seção 5 do protocolo](protocolo.md#5-períodos).",
    ]  # fmt: skip


def _secao_reproduzir(d: Dados) -> list[str]:
    captura = d("prova/captura")
    return [
        "## Como reproduzir", "",
        f"Os dados brutos estão na release `captura-{captura}` do repositório. A Câmara regenera os arquivos todos os dias; para chegar aos mesmos números é preciso usar essa cópia. A [reprodução da base em máquina limpa](revisoes/base-reproducao.md) conta como isso foi feito.", "",
        _tabela(["O que", "Comando", "Reproduz?"], [
            ["Base", "`make base`", "Sim, com os dados da release"],
            ["Regras no desenvolvimento", "`make regras`", "Sim"],
            ["Ciclo 1", "`make ciclo`", f"Só no código da época, commit `{d('ciclo/commit')[:7]}`. As regras mudaram depois, e o comando não deve ser rodado na versão atual"],
            ["Ensaio do programa da prova, em 2023–2024", "`python -m lab prova --ensaio`", f"Sim. O arquivo versionado é do commit `{d('ensaio/commit')[:7]}`"],
            ["Este relatório e os gráficos", "`make relatorio`", "Sim, só com os arquivos de `relatorios/`. O texto sai igual em qualquer máquina; os gráficos saem iguais byte a byte só com a fonte Inter instalada, e os números desenhados não dependem dela"],
            ["**A prova**", "`make prova`", "**Não.** O programa recusa rodar de novo"],
        ]),
    ]  # fmt: skip


def _secao_arquivos() -> list[str]:
    return [
        "## Onde está cada coisa", "",
        "- [Protocolo](protocolo.md): pergunta, horizontes, regras, medidas e critério.",
        "- [Registro de abertura](abertura-da-prova.md): o que foi declarado antes de abrir.",
        "- [Decisões](decisoes.md): registro numerado, com data e motivo.",
        "- [Ciclo 1](ciclos/ciclo-1.md): os dois modelos.",
        "- [Relatório da base](base.md) e [dicionário de dados](dicionario-de-dados.md).",
        "- [Revisões](revisoes/): o que os revisores independentes acharam.",
        "- `relatorios/prova.json`: o resultado da prova. `relatorios/prova-aberta.json`: a marca de abertura.",
        "- `relatorios/prova-ensaio.json`, `relatorios/ciclo-1.json` e `relatorios/regras.json`: medidas do desenvolvimento.",
        "- `lab/relatorio_da_prova.py`: o programa que escreve este documento.", "",
        "**O que o programa confere.** `relatorios/prova.json`, o registro de abertura e o manifesto dos dados têm de ter o SHA-256 anotado na marca de abertura. Os outros arquivos de medidas (`ciclo-1.json`, `regras.json`, `prova-ensaio.json` e `base.json`) não têm selo próprio: valem pelo histórico do Git.",
    ]  # fmt: skip


def texto(d: Dados) -> str:
    comparacoes = {h: _comparacao(d, h) for h in HORIZONTES}
    if comparacoes["H3"]["modelo"] != ARVORES:
        raise RelatorioRecusado(f"o relatório descreve o {MODELOS[ARVORES]} em H3, e relatorios/prova.json traz {comparacoes['H3']['modelo']}")
    detalhe = [_h3_periodos(d), _h3_recortes(d), _h3_grupos(d), _h3_calibracao(comparacoes), _h3_divergencia(d), _h3_disputadas(d)]
    secoes = [
        [AVISO, "", "# Relatório do experimento"],
        _secao_resposta(d, comparacoes),
        _secao_comparado(d),
        _secao_resultado(d, comparacoes),
        ["## H3 em detalhe"],
        *detalhe,
        _secao_h1_h2(d, comparacoes),
        _secao_placar(d, comparacoes),
        _secao_limites(d, comparacoes),
        _secao_abertura(d),
        _secao_reproduzir(d),
        _secao_arquivos(),
    ]
    return "\n\n".join("\n".join(s) for s in secoes) + "\n"


# --- gráficos ----------------------------------------------------------------------------


def desenhar(d: Dados, docs: Path) -> None:
    comparacoes = {h: _comparacao(d, h) for h in HORIZONTES}
    prova = _anos(d(f"{H3}/teste"))

    paineis = []
    for h, c in comparacoes.items():
        metodos = [c["modelo"], *sorted(d(f"prova/horizontes/{h}/regras"))]
        paineis.append({"titulo": f"{h}, {QUANDO[h].removesuffix(' das bancadas')}", "modelo": c["modelo"], "melhor": c["regra"], "pontos": {m: _com_intervalo(d, f"{_medidas(d, h, m)}/geral") for m in metodos}})
    vencem = [h for h in HORIZONTES if comparacoes[h]["veredito"] != NAO]
    titulo = "O modelo não vence a melhor regra em nenhum horizonte" if not vencem else "O modelo vence a melhor regra nos três horizontes" if len(vencem) == 3 else f"O modelo só vence a melhor regra em {_lista(vencem)}"
    graficos.prova_por_horizonte(titulo, f"Log loss de cada método na prova, {prova}, com intervalo de {CONFIANCA}%. Quanto menor, melhor. Sem barra visível, o intervalo é menor que o ponto.", paineis, LN2, docs / "relatorio-prova-por-horizonte.png")

    periodos = _tres_periodos(d)
    ganha = all(p[ARVORES] < p[R8] for p in periodos)
    series = [(_maiuscula(_metodo(m)), m, [p[m] for p in periodos]) for m in (ARVORES, R8, R6)]
    graficos.h3_por_periodo("Em H3, o modelo tem log loss menor que o da regra 8 nos três períodos" if ganha else "Em H3, o modelo não tem log loss menor que o da regra 8 em todos os períodos", "Log loss depois das orientações, por período de teste. Quanto menor, melhor.", [p["teste"] for p in periodos], series, docs / "relatorio-h3-por-periodo.png")

    origens = _por_origem(d)
    ganha = all(o["modelo"][0] < o["regra"][0] for o in origens)
    graficos.h3_por_origem("O modelo tem log loss menor que o da regra 8 nas quatro origens" if ganha else "O modelo não tem log loss menor que o da regra 8 nas quatro origens", f"Log loss em H3 na prova, {prova}, com intervalo de {CONFIANCA}%, conforme a origem da orientação. Quanto menor, melhor.", [(f"{o['rotulo']}\n{_pct(o['parcela'], 0)} dos votos", o["modelo"], o["regra"]) for o in origens], docs / "relatorio-h3-por-origem.png")

    curvas = {}
    for metodo in (ARVORES, R8):
        base = f"{_medidas(d, 'H3', metodo)}/curva_de_calibracao"
        curvas[metodo] = [(d(f"{base}/{i}/p_media"), d(f"{base}/{i}/frequencia")) for i in range(FAIXAS_DE_CALIBRACAO)]
    melhor = d(f"{_medidas(d, 'H3', ARVORES)}/geral/erro_de_calibracao/valor") < d(f"{_medidas(d, 'H3', R8)}/geral/erro_de_calibracao/valor")
    graficos.h3_calibracao("O modelo é mais bem calibrado que a regra 8" if melhor else "O modelo não é mais bem calibrado que a regra 8", f"Votos em H3 na prova, {prova}, em {FAIXAS_DE_CALIBRACAO} faixas com o mesmo número de votos.", curvas, docs / "relatorio-h3-calibracao.png")


def gravar(relatorios: Path, docs: Path, raiz: Path = Path(".")) -> Path:
    """O texto é montado inteiro antes de qualquer gravação: se faltar campo, nada muda no disco."""
    dados = carregar(relatorios, raiz)
    conteudo = texto(dados)
    desenhar(dados, docs)
    destino = docs / DOCUMENTO
    destino.write_text(conteudo, encoding="utf-8")
    return destino
