"""O painel dos ciclos, sobre resultados sintéticos na forma de `lab/laboratorio.py`."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from lab import medidas, painel

COM, SEM, NAO = medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA, medidas.NAO_VENCE
MALDOSO = "<script>alert('oi')</script> & \"aspas\""


def bloco(candidatos: dict[str, tuple[float, str]]) -> dict:
    comparacao = lambda d, v: {
        "log_loss": {"metodo": round(0.3 + d, 6), "referencia": 0.3}, "diferenca_de_log_loss": {"valor": d, "intervalo": [d - 0.01, d + 0.012]},
        "reducao_percentual": round(-100 * d / 0.3, 6), "veredito": v,
    }  # fmt: skip
    valor = {"votos": 1234, "parcela_dos_votos": 0.25, "log_loss_da_melhor_regra": 0.41, "log_loss_do_campeao": 0.39, "log_loss_dos_candidatos": {n: 0.38 for n in candidatos}, "contribuicao_para_a_diferenca": 0.625}
    return {
        "referencia": {"metodo": "regra-8", "log_loss": 0.3},
        "candidatos": {n: {"comparacao": comparacao(d, v), "veredito": v} for n, (d, v) in candidatos.items()},
        "descricoes": {"origem_da_orientacao": {"melhor_regra": "regra-8", "campeao": "modelo-arvores", "diferenca_total_de_log_loss": -0.0486, "agrupados_em_outros": ["bloco"], "valores": {"nenhuma": valor, "(outros)": valor}}},
    }


def ciclo_sintetico(numero: int = 2, pergunta: str = "Uma pergunta?", ganho: bool = True, horizontes=("H1", "H3")) -> dict:
    rodadas = {f"rodada-{r}": {h: bloco({"arvores-novas": (-0.02 * r, COM if ganho else NAO), "regras-novas": (0.015, NAO)}) for h in horizontes} for r in (1, 2, 3)}
    return {
        "ciclo": numero,
        "usos_anteriores_da_rodada_3": numero - 1,
        "registro": {"conteudo": {"pergunta": pergunta, "o_que_se_espera": "Que vença.", "horizontes": list(horizontes), "candidatos": [{"nome": "arvores-novas"}, {"nome": "regras-novas"}], "recorte": {"variavel": "origem_da_orientacao", "valores": ["nenhuma"]}}},
        "rodadas": rodadas,
        "ganho_do_ciclo": {"ganho": ganho, "por_horizonte": {h: {"ganho": ganho, "vencem_em_todas_as_rodadas": ["arvores-novas"] if ganho else []} for h in horizontes}},
    }


def linhas(numero: int, situacao: str | None, erro: dict | None = None) -> list[dict]:
    inicio = {"execucao": f"ciclo-{numero}-{situacao}", "evento": "inicio", "ciclo": numero, "quando": "2027-01-05T10:00:00+00:00"}
    fim = {**inicio, "evento": "fim", "quando": "2027-01-05T11:00:00+00:00", "situacao": situacao, "duracao_em_segundos": 3600.4, "erro": erro}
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
    assert contas(pagina) == ["0", "0", "0", "1"]
    assert "modelo-arvores" in pagina and "0,2967" in pagina and COM in leitor.texto and "<figure" not in pagina


def test_com_ciclos(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    escrever(raiz, "ciclo-3.json", ciclo_sintetico(3, ganho=False, horizontes=("H3",)))
    escrever(raiz, "execucoes.jsonl", [*linhas(2, "falhou", {"tipo": "ValueError", "mensagem": MALDOSO}), *linhas(2, "concluída"), *linhas(3, "concluída"), *linhas(4, None)])
    pagina, leitor = ler(raiz)
    assert contas(pagina) == ["2", "1", "6", "3"]
    assert "não batem" not in pagina and "Nenhum ciclo" not in pagina
    assert leitor.contagem["figure"] == 3  # um gráfico por horizonte de cada ciclo
    texto = leitor.texto
    for esperado in ("Sim, em H1 (arvores-novas); H3 (arvores-novas)", "origem_da_orientacao: nenhuma", "regra-8 (0,3000)", "0,2400", "20,0%", "−0,0700 a −0,0480", "62,5%", "25,0%", "1.234", "Em (outros): bloco", "← candidato melhor", "3.600 s", "sem linha do fim"):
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


def test_livro_e_resultados_que_nao_batem_sao_apontados(raiz):
    escrever(raiz, "ciclo-2.json", ciclo_sintetico())
    assert "não batem nos ciclos 2" in ler(raiz)[0]


@pytest.mark.parametrize("valor, casas, sinal, texto", [(1234.5, 1, False, "1.234,5"), (-0.0486, 4, True, "−0,0486"), (0.02, 2, True, "+0,02"), (None, 4, False, "–")])
def test_numeros_em_portugues(valor, casas, sinal, texto):
    assert painel._n(valor, casas, sinal) == texto


def test_veredito_sempre_em_texto():
    for veredito in (COM, SEM, NAO):
        assert veredito in Leitor(painel._veredito(veredito)).texto


def test_diferencas_todas_iguais_a_zero_nao_quebram_o_grafico(raiz):
    dado = ciclo_sintetico()
    for hs in dado["rodadas"].values():
        for b in hs.values():
            for c in b["candidatos"].values():
                c["comparacao"]["diferenca_de_log_loss"] = {"valor": 0.0, "intervalo": [0.0, 0.0]}
    escrever(raiz, "ciclo-2.json", dado)
    ler(raiz)
