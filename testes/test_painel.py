"""O painel dos ciclos, sobre resultados sintéticos na forma de `lab/laboratorio.py`."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from lab import medidas, painel
from lab.contrato_do_laboratorio import CAMPOS_DO_FIM, CAMPOS_DO_INICIO, SEM_VEREDITO

COM, SEM, NAO = medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA, medidas.NAO_VENCE
MALDOSO = "<script>alert('oi')</script> & \"aspas\""


def bloco(candidatos: dict[str, tuple[float, str]]) -> dict:
    comparacao = lambda d, v: {
        "log_loss": {"metodo": round(0.3 + d, 6), "referencia": 0.3}, "diferenca_de_log_loss": {"valor": d, "intervalo": [d - 0.01, d + 0.012]},
        "reducao_percentual": round(-100 * d / 0.3, 6), "veredito": v,
    }  # fmt: skip
    valor = {"votos": 1234, "parcela_dos_votos": 0.25, "log_loss_da_melhor_regra": 0.41, "log_loss_do_campeao": 0.39, "log_loss_dos_candidatos": {n: 0.38 for n in candidatos}, "contribuicao_para_a_diferenca": 0.625, "contribuicao_em_log_loss": -0.0304}
    return {
        "onde_e_medido": {"dias": 124},
        "referencia": {"metodo": "regra-8", "log_loss": 0.3},
        "candidatos": {n: {"comparacao": comparacao(d, v), "veredito": v} for n, (d, v) in candidatos.items()},
        "descricoes": {"origem_da_orientacao": {"onde": "teste inteiro", "vale_para_o_ganho": False, "melhor_regra": "regra-8", "campeao": "modelo-arvores", "diferenca_total_de_log_loss": -0.0486, "agrupados_em_outros": ["bloco"], "valores": {"nenhuma": valor, "(outros)": valor}}},
    }


def ciclo_sintetico(numero: int = 2, pergunta: str = "Uma pergunta?", ganho: bool = True, horizontes=("H1", "H3")) -> dict:
    rodadas = {f"rodada-{r}": {h: bloco({"arvores-novas": (-0.02 * r, COM if ganho else NAO), "regras-novas": (0.015, NAO)}) for h in horizontes} for r in (1, 2, 3)}
    return {
        "ciclo": numero,
        "usos_anteriores_da_rodada_3": numero - 1,
        "registro": {"conteudo": {"pergunta": pergunta, "o_que_se_espera": "Que vença.", "ressalvas": "Já se sabia algo.", "horizontes": list(horizontes), "candidatos": [{"nome": "arvores-novas"}, {"nome": "regras-novas"}], "recorte": {"variavel": "origem_da_orientacao", "valores": ["nenhuma"]}}},
        "conferencia_das_variaveis": {h: {"pelo_campeao": h == "H3", "limite": None if h == "H3" else "a rodada 3 fica sem conferência", "rodadas": {"rodada-1": {"igual": True, "obtido": 0.773369}}} for h in horizontes},
        "rodadas": rodadas,
        "ganho_do_ciclo": {"ganho": ganho, "por_horizonte": {h: {"ganho": ganho, "vencem_em_todas_as_rodadas": ["arvores-novas"] if ganho else [], "vereditos": {n: {r: rodadas[r][h]["candidatos"][n]["veredito"] for r in rodadas} for n in ("arvores-novas", "regras-novas")}} for h in horizontes}},
    }


def linhas(numero: int, situacao: str | None, erro: dict | None = None) -> list[dict]:
    comum = {**dict.fromkeys(CAMPOS_DO_INICIO), "execucao": f"ciclo-{numero}-{situacao}", "ciclo": numero, "quando": "2027-01-05T10:00:00+00:00"}
    inicio = {**comum, "evento": "inicio"}
    fim = {**dict.fromkeys(CAMPOS_DO_FIM), **comum, "evento": "fim", "quando": "2027-01-05T11:00:00+00:00", "situacao": situacao, "duracao_em_segundos": 3600.4, "erro": erro}
    return [inicio, fim] if situacao else [inicio]


@pytest.fixture()
def raiz(tmp_path) -> Path:
    (tmp_path / "relatorios").mkdir()
    horizonte = lambda metodo, v: {"modelo": {"metodo": metodo, "log_loss": 0.296724}, "referencia": {"metodo": "regra-8", "log_loss": 0.345317}, "veredito": v}
    escrever(tmp_path, "prova.json", {"horizontes": {"H1": horizonte("modelo-regras", NAO), "H3": horizonte("modelo-arvores", COM)}})
    escrever(tmp_path, "ciclo-1.json", {"isto": "é de antes do laboratório e não entra"})
    return tmp_path


def escrever(raiz: Path, nome: str, dado) -> None:
    texto = "".join(json.dumps(linha, ensure_ascii=False) + "\n" for linha in dado) if isinstance(dado, list) else json.dumps(dado, ensure_ascii=False)
    (raiz / "relatorios" / nome).write_text(texto, encoding="utf-8")


class Leitor(HTMLParser):
    """Confere que as etiquetas fecham na ordem e guarda atributos e texto."""

    SOLTAS = {"meta", "line", "rect", "circle", "path"}

    def __init__(self, pagina: str):
        super().__init__()
        self.abertas, self.atributos, self.textos, self.contagem = [], [], [], {}
        self.feed(pagina)
        self.close()
        assert self.abertas == []

    def handle_starttag(self, nome, atributos):
        self.contagem[nome] = self.contagem.get(nome, 0) + 1
        self.atributos += atributos
        if nome not in self.SOLTAS:
            self.abertas.append(nome)

    def handle_startendtag(self, nome, atributos):
        self.contagem[nome] = self.contagem.get(nome, 0) + 1
        self.atributos += atributos

    def handle_endtag(self, nome):
        assert self.abertas.pop() == nome

    def handle_data(self, dado):
        self.textos.append(dado)

    @property
    def texto(self) -> str:
        return " ".join(self.textos)


def ler(raiz: Path) -> tuple[str, Leitor]:
    destino = painel.gravar(raiz)
    assert destino == raiz / "relatorios/painel.html"
    pagina = destino.read_text(encoding="utf-8")
    leitor = Leitor(pagina)
    for proibido in ("http://", "https://", "fetch(", "@import", "url(", "<link", "XMLHttpRequest"):
        assert proibido not in pagina
    assert not {nome for nome, _ in leitor.atributos} & {"src", "href"}
    assert painel.AVISO in leitor.texto
    return pagina, leitor


def contas(pagina: str) -> list[str]:
    return re.findall(r"<li><strong>(.*?)</strong>", pagina)


def test_sem_ciclo_mostra_so_o_campeao_e_a_primeira_prova(raiz):
    pagina, leitor = ler(raiz)
    assert "Nenhum ciclo concluído ainda" in pagina and "O livro de execuções está vazio" in pagina
    assert contas(pagina) == ["0", "0", "6", "1"]
    assert "modelo-arvores" in pagina and "0,2967" in pagina and COM in leitor.texto and "<figure" not in pagina


def test_com_ciclos(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    escrever(raiz, "ciclo-3.json", ciclo_sintetico(3, ganho=False, horizontes=("H3",)))
    escrever(raiz, "execucoes.jsonl", [*linhas(2, "falhou", {"tipo": "ValueError", "mensagem": MALDOSO}), *linhas(2, "concluída"), *linhas(3, "concluída"), *linhas(4, None)])
    pagina, leitor = ler(raiz)
    assert contas(pagina) == ["2", "1", "12", "3"]
    assert "não batem" not in pagina and "Nenhum ciclo" not in pagina
    assert leitor.contagem["figure"] == 3  # um gráfico por horizonte de cada ciclo
    texto = leitor.texto
    for esperado in ("Sim, só no recorte, a confirmar por revisão independente.", "H1: arvores-novas, com relevância nas três rodadas; H3: arvores-novas, com relevância", "Já se sabia algo.", "H1: iguais ao publicado em Rodada\u00a01 0,773369; a rodada 3 fica sem conferência", "não vale para o ganho", "−0,0304", "origem_da_orientacao: nenhuma", "regra-8 (0,3000)", "0,2400", "20,0%", "−0,0700 a −0,0480", "62,5%", "25,0%", "1.234", "Em (outros): bloco", "← candidato melhor", "3.600 s", "sem linha do fim"):
        assert esperado in texto, esperado
    assert texto.index("Ciclo 3") < texto.index("Ciclo 2")
    # cada ponto do gráfico diz em texto o que mostra, com o veredito
    pontos = [v for n, v in leitor.atributos if n == "data-dica"]
    assert len(pontos) == 3 * 2 * 3 and all(p.endswith((COM, NAO)) for p in pontos)


def test_todo_texto_dos_arquivos_sai_escapado(raiz):
    dado = ciclo_sintetico(pergunta=MALDOSO)
    texto = json.dumps(dado, ensure_ascii=False)
    for alvo in ("Que vença.", "arvores-novas", "origem_da_orientacao", "nenhuma", "regra-8", "modelo-arvores", "bloco"):
        texto = texto.replace(json.dumps(alvo, ensure_ascii=False), json.dumps(alvo + MALDOSO, ensure_ascii=False))
    escrever(raiz, "ciclo-2.json", json.loads(texto))
    escrever(raiz, "execucoes.jsonl", linhas(2, "falhou", {"tipo": MALDOSO, "mensagem": MALDOSO}))
    pagina, leitor = ler(raiz)
    assert "<script>alert" not in pagina and leitor.contagem["script"] == 1 and "&lt;script&gt;alert" in pagina
    assert "<script>alert('oi')</script>" in leitor.texto  # quem lê vê o texto como está no arquivo


def test_ganho_diz_onde_faltou_relevancia_e_se_ha_recorte(raiz):
    dado = ciclo_sintetico(horizontes=("H3",))
    dado["ganho_do_ciclo"]["por_horizonte"]["H3"]["vereditos"]["arvores-novas"]["rodada-2"] = SEM
    del dado["registro"]["conteudo"]["recorte"]
    escrever(raiz, "ciclo-2.json", dado)
    texto = ler(raiz)[1].texto
    assert "sem relevância em Rodada\u00a02" in texto and "Sim, a confirmar" in texto and "só no recorte" not in texto


def test_descricao_sai_das_tres_rodadas(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico(horizontes=("H3",)))
    texto = ler(raiz)[1].texto
    assert all(f"H3, Rodada\u00a0{r}: log loss por origem_da_orientacao" in texto for r in (1, 2, 3))


def test_rodada_sem_veredito_aparece_com_ou_sem_medida(raiz):
    dado = ciclo_sintetico(ganho=False, horizontes=("H3",))
    for r, sem_medida in (("rodada-1", True), ("rodada-2", False)):
        b = dado["rodadas"][r]["H3"]
        b["onde_e_medido"]["dias"] = 1
        if sem_medida:
            b["referencia"] = None
        for c in b["candidatos"].values():
            c["veredito"] = SEM_VEREDITO
            c["comparacao"] = None if sem_medida else {**c["comparacao"], "veredito": SEM_VEREDITO}
    escrever(raiz, "ciclo-2.json", dado)
    pagina, leitor = ler(raiz)
    assert pagina.count(f"</i>{SEM_VEREDITO}</span>") == 4 and f"Rodada\u00a01: {SEM_VEREDITO}" in leitor.texto
    assert len([1 for n, _ in leitor.atributos if n == "data-dica"]) == 2 * 2


def test_livro_com_separador_na_mensagem_e_execucao_fechada_depois(raiz):
    inicio, fim = linhas(2, "concluída")
    escrever(raiz, "execucoes.jsonl", [*linhas(3, "falhou", {"tipo": "E", "mensagem": "a\u2028b"}), inicio, {**fim, "duracao_em_segundos": None, "fechada_depois": True}])
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    texto = ler(raiz)[1].texto
    assert "E: a\u2028b" in texto and "concluída (fechada depois)" in texto


def test_livro_e_resultados_que_nao_batem_sao_apontados(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    assert "não batem nos ciclos 2" in ler(raiz)[0]


@pytest.mark.parametrize("valor, casas, sinal, texto", [(1234.5, 1, False, "1.234,5"), (-0.0486, 4, True, "−0,0486"), (0.02, 2, True, "+0,02"), (None, 4, False, "–")])
def test_numeros_em_portugues(valor, casas, sinal, texto):
    assert painel._n(valor, casas, sinal) == texto


def test_veredito_sempre_em_texto():
    for veredito in (COM, SEM, NAO, SEM_VEREDITO):
        assert veredito in Leitor(painel._veredito(veredito)).texto


def test_diferencas_todas_iguais_a_zero_nao_quebram_o_grafico(raiz):
    dado = ciclo_sintetico()
    for hs in dado["rodadas"].values():
        for b in hs.values():
            for c in b["candidatos"].values():
                c["comparacao"]["diferenca_de_log_loss"] = {"valor": 0.0, "intervalo": [0.0, 0.0]}
    escrever(raiz, "ciclo-2.json", dado)
    ler(raiz)


def de_participacao(numero: int = 2) -> dict:
    """O mesmo ciclo no alvo de participação: sem campeão, com o que fala dele nulo."""
    dado = ciclo_sintetico(numero, horizontes=("H3",))
    dado["registro"]["conteudo"]["alvo"] = "participacao"
    for hs in dado["rodadas"].values():
        hs["H3"]["referencia"] = {"metodo": "regra-p4", "log_loss": 0.3}
        for d in hs["H3"]["descricoes"].values():
            d |= {"melhor_regra": "regra-p4", "campeao": None, "diferenca_total_de_log_loss": None, "agrupados_em_outros": []}
            for v in d["valores"].values():
                v |= dict.fromkeys(("log_loss_do_campeao", "contribuicao_para_a_diferenca", "contribuicao_em_log_loss"))
    return dado


def test_ciclo_de_participacao_aparece_sem_campeao(raiz):
    escrever(raiz, "ciclo-2.json", de_participacao())
    pagina, leitor = ler(raiz)
    texto = leitor.texto
    assert painel.ALVO["participacao"] in texto and painel.SEM_CAMPEAO in texto and "regra-p4 (0,3000)" in texto
    assert "(campeão)" not in texto and "campeão menos" not in texto and "None" not in pagina and "Parcela das linhas" in texto
    # cada linha da descrição tem tantas células quantas colunas há no cabeçalho
    descricao = pagina[pagina.index("log loss por origem_da_orientacao"):].split("</table>")[0]
    assert descricao.count("<th ") == 6 and descricao.count("<td") == 2 * 6


def test_o_painel_diz_o_alvo_de_cada_ciclo(raiz):
    voto = ciclo_sintetico(3)
    voto["registro"]["conteudo"]["alvo"] = "voto"
    escrever(raiz, "ciclo-2.json", de_participacao())
    escrever(raiz, "ciclo-3.json", voto)
    do_voto, do_outro = ler(raiz)[1].texto.split("Ciclo 2", 1)
    assert painel.ALVO["voto"] in do_voto and painel.SEM_CAMPEAO not in do_voto and "modelo-arvores (campeão)" in do_voto
    assert painel.ALVO["participacao"] in do_outro


def test_toda_tabela_rola_em_caixa_propria_com_a_barra_a_vista(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    escrever(raiz, "execucoes.jsonl", linhas(2, "concluída"))
    pagina = ler(raiz)[0]
    assert pagina.count("<table>") == pagina.count('<div class="rola"><table>') > 0
    assert ".rola{overflow-x:auto;" in pagina and ".rola::-webkit-scrollbar{height:10px}" in pagina
