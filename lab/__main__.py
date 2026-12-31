"""Linha de comando: `python -m lab base` refaz a base a partir dos arquivos públicos."""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import date, datetime
from pathlib import Path
from typing import NoReturn

import pandas as pd

from . import canonico, coleta, contratos, fontes, graficos, incremental, lacre, legislativo, objetos, qualidade, registro, relatorio, segunda_fonte

DADOS = Path("dados")
MANIFESTOS = Path("manifestos")
DOCS = Path("docs")
RELATORIOS = Path("relatorios")
REGISTRO = Path("registro")


# Captura a que se referem os números publicados. Capturas diárias posteriores alimentam
# o registro (modo estrito), mas não mudam a base de referência sem decisão registrada.
CAPTURA_DE_REFERENCIA = "2026-12-28"


def captura_padrao() -> str:
    return CAPTURA_DE_REFERENCIA


def hoje_em_brasilia() -> str:
    return datetime.now(registro.FUSO).date().isoformat()


def capturar(captura: str) -> dict:
    """Captura do dia: coleta (incremental quando dá), manifesto e registro de quando cada dado foi visto."""
    fontes.definir_captura(captura)
    try:
        resumo = incremental.capturar(captura, ids_de_deputados, pasta_bruta=DADOS / "bruto", pasta_manifestos=MANIFESTOS, pasta_registro=REGISTRO, catalogo=todos_os_arquivos())
    except segunda_fonte.ColetaInstavel as erro:
        coleta_instavel(erro)
    mostrar_segunda_fonte(resumo["segunda_fonte"])
    situacao = "já estava registrada" if resumo["ja_registrada"] else "registrada"
    print(f"captura {captura} {situacao}: {resumo['unidades']} unidades; mudanças: {resumo['mudancas']}")
    if resumo["ja_registrada"]:
        print(f"unidades que diferem do livro: {resumo['unidades_que_diferem_do_livro']}")
    if resumo.get("codigo_mudou"):
        print("aviso: o código da base mudou desde a captura anterior; parte das alterações pode ser nossa, e não da fonte")
    return resumo


def todos_os_arquivos() -> list[tuple[str, str]]:
    """Catálogo completo: os arquivos do núcleo e os das tabelas legislativas, sem repetição."""
    vistos, itens = set(), []
    for nome, url in [*fontes.lista_de_arquivos(), *legislativo.arquivos()]:
        if nome not in vistos:
            vistos.add(nome)
            itens.append((nome, url))
    return itens


def ids_de_deputados(pasta: Path) -> list[int]:
    """Deputados das legislaturas da base, mais qualquer um que apareça em voto."""
    cadastro = canonico.ler_csv(pasta / "deputados.csv", ["uri", "idLegislaturaInicial", "idLegislaturaFinal"])
    dentro = (cadastro["idLegislaturaInicial"].astype(int) <= max(fontes.LEGISLATURAS)) & (cadastro["idLegislaturaFinal"].astype(int) >= min(fontes.LEGISLATURAS))
    ids = set(cadastro.loc[dentro, "uri"].str.rsplit("/", n=1).str[-1].astype(int))
    ids |= set(canonico.ler_anual(pasta, "votacoesVotos", ["deputado_id"])["deputado_id"].dropna().astype(int))
    return sorted(ids)


def mostrar_segunda_fonte(meta: dict) -> None:
    """O que a coleta das páginas do portal teve de anormal. Só contagens, datas e ids de sessão."""
    contas = {"página(s) pedidas de novo": "paginas_refeitas", "resposta(s) instável(is)": "respostas_instaveis", "sessão(ões) sem a votação esperada": "sessoes_sem_a_votacao_esperada"}
    print("      segunda fonte: " + ", ".join(f"{'sem conta de' if meta.get(campo) is None else meta[campo]} {nome}" for nome, campo in contas.items()))
    for aviso in meta.get("avisos") or []:
        print(f"      aviso: {aviso}")


def coleta_instavel(erro: segunda_fonte.ColetaInstavel) -> NoReturn:
    """Sai com código próprio (4): os arquivos não mudaram, o portal é que não respondeu direito."""
    print(f"ERRO DE COLETA, e não mudança nos arquivos: {erro}")
    print("Nada foi publicado. O que já foi baixado e conferido fica em cache.")
    if isinstance(erro, segunda_fonte.PortalMudou):
        print("Abra no navegador a página de uma das sessões. Se ela mostra as votações, o layout mudou e o interpretador")
        print("(`lab/segunda_fonte.py`) precisa de ajuste. Repetir o comando só resolve se o portal estava fora do ar.")
    else:
        print("Se foi falha passageira, repetir o comando resolve. Se a mesma sessão falhar outra vez, o caso é")
        print("permanente: é preciso ver a página dela, e repetir não adianta.")
    raise SystemExit(4)


def base(captura: str) -> dict:
    """Coleta, monta e mede a base de uma captura.

    A função aceita captura de 2027 em diante, em que mede também a estrutura do lado da prova. Quem
    recusa é o comando (`main`): a base é de uso de laboratório (protocolo 2.0, seção 7).
    """
    fontes.definir_captura(captura)
    bruto = DADOS / "bruto" / captura
    canonica = DADOS / "canonico" / captura
    manifesto = MANIFESTOS / f"captura-{captura}.json"

    print(f"[1/5] coleta da captura {captura}")
    # O que o manifesto diz que não existia naquele dia não é buscado hoje: não é daquela captura.
    faltavam = json.loads(manifesto.read_text(encoding="utf-8")).get("ausentes_na_fonte", {}) if manifesto.exists() else {}
    catalogo = [item for item in todos_os_arquivos() if item[0] not in faltavam]
    arquivos = coleta.coletar_arquivos(bruto, itens=catalogo)
    ausentes = coleta.ausentes(catalogo, arquivos)
    arquivos["deputados-historico.jsonl"] = coleta.coletar_historicos(ids_de_deputados(bruto), bruto / "deputados-historico.jsonl")
    # Segunda fonte de votos: páginas do site da Câmara, reduzidas a um arquivo normalizado.
    try:
        meta = segunda_fonte.coletar(bruto, segunda_fonte.eventos_a_coletar(bruto, incluir_prova=True, incluir_posterior=True))
    except segunda_fonte.ColetaInstavel as erro:
        coleta_instavel(erro)
    mostrar_segunda_fonte(meta)
    arquivos[segunda_fonte.ARQUIVO] = meta
    if manifesto.exists():
        mudaram = coleta.comparar_com_manifesto(manifesto, bruto)
        if segunda_fonte.ARQUIVO in mudaram and (meta["respostas_instaveis"] or meta.get("avisos")):
            (bruto / segunda_fonte.ARQUIVO).unlink()  # difere por falha do portal: a próxima execução refaz do cache
            coleta_instavel(segunda_fonte.ColetaInstavel(f"{meta['respostas_instaveis']} página(s) da segunda fonte não se firmaram e {len(meta.get('avisos') or [])} aviso(s)"))
        if mudaram:
            # A Câmara regenera os arquivos todo dia. Se algum mudou, esta captura não pode
            # mais ser refeita a partir da fonte: parar aqui, sem regravar documento nenhum.
            print(f"ERRO: {len(mudaram)} arquivo(s) baixados agora diferem do manifesto da captura {captura}:")
            for nome in mudaram:
                print(f"  - {nome}")
            print("Os números publicados valem para os arquivos daquela captura, que só podem ser refeitos a partir")
            print("de uma cópia guardada dela. Para registrar o estado de hoje no livro de capturas: make capturar")
            raise SystemExit(2)
        print("      todos os arquivos conferem com o manifesto")
    else:
        coleta.gravar_manifesto(manifesto, captura, arquivos, ausentes)
        print(f"      manifesto novo: {manifesto}")

    print("[2/5] tabelas canônicas")
    desenvolvimento, prova, posterior = lacre.tabelas_para_auditoria_estrutural(bruto)
    canonico.gravar(desenvolvimento, canonica / "desenvolvimento")
    shutil.rmtree(canonica / "prova", ignore_errors=True)  # a prova não fica em disco

    print("[3/5] medidas de qualidade")
    todos_os_eventos = pd.concat([desenvolvimento["eventos_de_mandato"], prova["eventos_de_mandato"]], ignore_index=True)
    sem_voto = canonico.sem_voto_individual(bruto, incluir_prova=True)
    da_prova = pd.to_datetime(sem_voto["data"]) >= pd.Timestamp(contratos.LACRE_INICIO)
    sobras = segunda_fonte.sobras(bruto, incluir_prova=True)
    sobra_da_prova = sobras["data"] >= contratos.LACRE_INICIO
    medidas = {
        "captura": captura,
        "arquivos": {nome: {"bytes": meta["bytes"], "sha256": meta["sha256"]} for nome, meta in sorted(arquivos.items())},
        "desenvolvimento": qualidade.estrutural(desenvolvimento, desenvolvimento["eventos_de_mandato"], sem_voto[~da_prova], sobras[~sobra_da_prova]),
        "prova": qualidade.estrutural(prova, todos_os_eventos, sem_voto[da_prova], sobras[sobra_da_prova]),
        "comportamento": qualidade.comportamento(desenvolvimento),
    }
    # Objeto da votação: estrutura nos dois lados; acerto contra o auditado só no desenvolvimento.
    medidas["desenvolvimento"]["objeto"] = objetos.estrutura(desenvolvimento["objeto_previo"], desenvolvimento["votacoes"])
    medidas["prova"]["objeto"] = objetos.estrutura(prova["objeto_previo"], prova["votacoes"])
    do_objeto = objetos.medidas(desenvolvimento, desenvolvimento)
    medidas["comportamento"]["objeto"] = {"geral": do_objeto["geral"], "por_confianca": do_objeto["por_confianca"]}
    # O relatório é o do protocolo: desenvolvimento e prova. Do posterior sai só a contagem.
    if len(posterior["votacoes"]):
        print(f"      {len(posterior['votacoes'])} votações posteriores à prova ({contratos.LACRE_FIM} em diante) ficam fora do relatório")
    del prova, posterior
    medidas = json.loads(json.dumps(medidas, ensure_ascii=False))  # chaves viram texto: o que se grava é o que se usa
    RELATORIOS.mkdir(exist_ok=True)
    (RELATORIOS / "base.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print("[4/5] gráficos")
    via = {int(a): v for lado in ("desenvolvimento", "prova") for a, v in medidas[lado]["via_da_orientacao_por_ano_pct"].items()}
    graficos.cobertura_da_orientacao(via, int(contratos.LACRE_INICIO[:4]), DOCS / "base-cobertura-da-orientacao.png")
    graficos.composicao_dos_votos(medidas["comportamento"]["composicao_sobre_o_universo_pct"], DOCS / "base-composicao-dos-votos.png")
    graficos.concordancia_com_orientacao({int(a): v for a, v in medidas["comportamento"]["concordancia_com_orientacao_pct"]["por_ano_e_via"].items()}, DOCS / "base-concordancia-com-orientacao.png")

    print("[5/5] documentos")
    (DOCS / "base.md").write_text(relatorio.relatorio_da_base(medidas), encoding="utf-8")
    (DOCS / "dicionario-de-dados.md").write_text(relatorio.dicionario(medidas), encoding="utf-8")

    rec = medidas["desenvolvimento"]["reconciliacao"], medidas["prova"]["reconciliacao"]
    print(f"pronto: {medidas['desenvolvimento']['votacoes']} votações no desenvolvimento, {medidas['prova']['votacoes']} na prova")
    na_prova = f" e {rec[1]['pct_que_diverge_contando_perdidas']}% na prova" if medidas["prova"]["votacoes"] else ""
    print(f"diferem do placar oficial: {rec[0]['pct_que_diverge_contando_perdidas']}% no desenvolvimento{na_prova} (limite: {100 * qualidade.MAXIMO_DE_VOTACOES_SEM_RECONCILIAR:g}%)")
    if rec[0]["parada"] or rec[1]["parada"]:
        print("PARADA 1 do protocolo: a base não reconcilia com a fonte dentro do limite. Ver docs/base.md.")
        raise SystemExit(3)
    return medidas


def laboratorio(numero: int | None, conferir_campeao: bool, horizontes: list[str] | None, com_variaveis: bool = False, a_fechar: int | None = None) -> None:
    """Roda um ciclo registrado; com `--campeao`, só refaz o campeão; com `--fechar`, só escreve a linha do fim que faltou."""
    from . import ciclo, laboratorio as programa, tempo

    if [numero is not None, conferir_campeao, a_fechar is not None].count(True) != 1 or ((horizontes or com_variaveis) and not conferir_campeao):
        raise SystemExit("uso: `laboratorio <n>`, `laboratorio --campeao [--variaveis] [--horizonte H3]` ou `laboratorio --fechar <n>`")
    try:
        if conferir_campeao:
            seis = lambda valor: "-" if valor is None else f"{valor:.6f}"
            print(f"{'rodada':<8}{'horizonte':<11}{'método':<16}{'obtido':<10}{'publicado':<11}{'igual':<7}{'melhor regra':<22}segundos", flush=True)
            iguais = True
            for x in programa.conferir_campeoes(captura_padrao(), list(dict.fromkeys(horizontes or tempo.HORIZONTES)), com_variaveis=com_variaveis):
                iguais &= x["igual"] is not False
                igual = {True: "sim", False: "NÃO", None: "-"}[x["igual"]]
                regra = f"{x['melhor_regra']['metodo']} {seis(x['melhor_regra']['log_loss'])}"
                print(f"{x['rodada']:<8}{x['horizonte']:<11}{x['metodo']:<16}{seis(x['obtido']):<10}{seis(x['publicado']):<11}{igual:<7}{regra:<22}{x['segundos']}", flush=True)
            raise SystemExit(0 if iguais else 1)
        if a_fechar is not None:
            fim = programa.fechar(a_fechar)
            print(f"ciclo {a_fechar}: a execução {fim['execucao']} foi fechada no livro como {fim['situacao']}; nada foi medido")
            return
        saida = programa.executar(numero, captura_padrao())
    except (ciclo.CicloRecusado, programa.CampeaoNaoReproduzido) as erro:
        raise SystemExit(f"laboratório recusado: {erro}")
    for horizonte, quadro in saida["ganho_do_ciclo"]["por_horizonte"].items():
        print(f"{horizonte}: {'com' if quadro['ganho'] else 'sem'} ganho")
        for candidato, vereditos in quadro["vereditos"].items():
            print(f"  {candidato}: " + "; ".join(f"{nome} {veredito}" for nome, veredito in vereditos.items()))
    print(f"ciclo {numero}: medidas em {programa.RESULTADO_DO_CICLO.format(numero=numero)}")


def participacao(captura: str) -> None:
    """Mede as regras P e mostra o log loss de cada uma, por rodada e horizonte."""
    from . import participacao as programa, placar_das_regras
    from .contrato_do_laboratorio import MEDIDAS_DA_PARTICIPACAO

    saida = programa.medir(captura)
    destino = placar_das_regras.gravar(saida, MEDIDAS_DA_PARTICIPACAO)
    nomes = sorted({nome for hs in saida["rodadas"].values() for h in hs.values() for nome in h["regras"]})
    print(f"{'rodada':<10}{'horizonte':<11}{''.join(f'{nome:<11}' for nome in nomes)}{'melhor':<11}{'registro':<10}linhas")
    for rodada, horizontes in saida["rodadas"].items():
        for horizonte, h in horizontes.items():
            perdas = "".join(f"{h['regras'][nome]['geral']['log_loss']['valor']:<11.6f}" if nome in h["regras"] else f"{'-':<11}" for nome in nomes)
            print(f"{rodada:<10}{horizonte:<11}{perdas}{h['melhor_regra']:<11}{h['taxa_de_registro']:<10.4f}{h['linhas_de_teste']}")
    print(f"medidas das regras de participação em {destino}")


def main() -> None:
    analisador = argparse.ArgumentParser(prog="python -m lab", description="Laboratório de votações da Câmara")
    comandos = analisador.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("base", help="coleta, tabelas canônicas, qualidade, dicionário e gráficos")
    c.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD), anterior a 2027. Padrão: a de referência")
    k = comandos.add_parser("capturar", help="captura do dia: coleta, manifesto e registro de quando cada dado foi visto")
    k.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD). Padrão: hoje, em Brasília")
    r = comandos.add_parser("regras", help="mede as regras simples no desenvolvimento e grava relatorios/regras.json")
    r.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD), anterior a 2027. Padrão: a de referência")
    a = comandos.add_parser("participacao", help="mede as regras de participação, P1 a P5, no desenvolvimento e grava relatorios/regras-de-participacao.json")
    a.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD), anterior a 2027. Padrão: a de referência")
    m = comandos.add_parser("ciclo", help="roda um ciclo de modelagem no desenvolvimento e grava relatorios/ciclo-<n>.json")
    m.add_argument("numero", type=int, help="número do ciclo; o registro docs/ciclos/ciclo-<n>.md tem de estar versionado")
    m.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD), anterior a 2027. Padrão: a de referência")
    p = comandos.add_parser("prova", help="programa da primeira prova, já aberta: sem opção, recusa")
    modo = p.add_mutually_exclusive_group()
    modo.add_argument("--ensaio", action="store_true", help="o mesmo percurso sobre o desenvolvimento, sem abrir nada; grava relatorios/prova-ensaio.json")
    modo.add_argument("--conferir", action="store_true", help="refaz a primeira prova sobre o desenvolvimento e a compara com relatorios/prova.json; grava relatorios/prova-conferencia.json")
    comandos.add_parser("relatorio", help="escreve docs/relatorio.md e os gráficos dele, só a partir dos JSON de relatorios/")
    n = comandos.add_parser("laboratorio", help="roda o ciclo registrado em ciclos/ciclo-<n>.toml e grava relatorios/ciclo-<n>.json")
    n.add_argument("numero", type=int, nargs="?", help="número do ciclo, a partir do 2")
    n.add_argument("--campeao", action="store_true", help="só refaz o campeão nas três rodadas e o compara com o publicado; não grava nada")
    n.add_argument("--horizonte", action="append", choices=("H1", "H2", "H3"), help="com --campeao, só este horizonte; pode repetir")
    n.add_argument("--variaveis", action="store_true", help="com --campeao, refaz também as árvores do ciclo 1 em H1 e H2, que conferem as variáveis")
    n.add_argument("--fechar", type=int, metavar="N", help="escreve no livro a linha do fim de um ciclo que gravou o resultado e morreu antes de anotá-lo; não mede nada")
    comandos.add_parser("painel", help="escreve relatorios/painel.html, só a partir dos JSON de relatorios/")
    args = analisador.parse_args()
    if args.comando in ("base", "regras", "participacao", "ciclo", "laboratorio", "prova"):
        # Uso de laboratório: só captura anterior ao lacre. `capturar` fica de fora, porque continua em 2027.
        captura = getattr(args, "captura", None) or captura_padrao()
        try:
            lacre.exigir_captura_de_desenvolvimento(captura)
        except lacre.ProvaLacrada as erro:
            raise SystemExit(f"{args.comando} recusado: {erro}")
    if args.comando == "regras":
        from . import placar_das_regras, tempo

        tabelas = placar_das_regras.tabelas_de_desenvolvimento(captura)
        destino = placar_das_regras.gravar(placar_das_regras.medir(tempo.Base(tabelas), captura))
        print(f"medidas das regras simples em {destino}")
    elif args.comando == "participacao":
        participacao(captura)
    elif args.comando == "ciclo":
        from . import ciclo, placar_das_regras, tempo

        try:
            ciclo.conferir_registro(args.numero)  # antes de carregar as tabelas
            saida = ciclo.rodar(tempo.Base(placar_das_regras.tabelas_de_desenvolvimento(captura)), captura, args.numero)
        except ciclo.CicloRecusado as erro:
            raise SystemExit(f"ciclo {args.numero} recusado: {erro}")
        destino = ciclo.gravar(saida)
        print(f"ciclo {args.numero}: {'com' if saida['ganho_do_ciclo']['ganho'] else 'sem'} ganho; medidas em {destino}")
    elif args.comando == "laboratorio":
        laboratorio(args.numero, args.campeao, args.horizonte, args.variaveis, args.fechar)
    elif args.comando == "painel":
        from . import painel

        print(f"painel em {painel.gravar()}")
    elif args.comando == "prova":
        from . import prova

        # Sem opção de captura: a prova é a da captura de referência.
        try:
            destino = (prova.ensaiar if args.ensaio else prova.conferir if args.conferir else prova.abrir)(captura_padrao())
        except lacre.ProvaLacrada as erro:
            raise SystemExit(f"prova recusada: {erro}")
        except prova.ResultadoForaDoGit as erro:
            raise SystemExit(f"atenção: {erro}")
        saida = json.loads(destino.read_text(encoding="utf-8"))
        if args.conferir:
            for horizonte, dele in saida["por_horizonte"].items():
                print(f"{horizonte}: {dele['valores_que_diferem']} de {dele['valores_comparados']} valores diferem de {prova.RESULTADO}")
            print(f"conferência: {'igual à prova publicada' if saida['iguais'] else 'DIFERENTE da prova publicada'}; detalhe em {destino}")
            raise SystemExit(0 if saida["iguais"] else 1)
        for horizonte, veredito in saida["vereditos"].items():
            print(f"{horizonte}: {prova.MODELO_POR_HORIZONTE[horizonte]} {veredito}")
        conferencia = saida.get("conferencia_do_desenvolvimento", {})
        if conferencia.get("erro"):
            print(f"aviso: a conferência com o desenvolvimento falhou e não foi feita: {conferencia['erro']}")
        elif conferencia.get("atinge_o_que_o_metodo_le"):
            print("aviso: há diferença para o desenvolvimento gravado em algo que o método lê; ver conferencia_do_desenvolvimento")
        print(f"{'ensaio' if args.ensaio else 'prova'}: medidas em {destino}")
        if not args.ensaio:
            print("faça `git push`: o resultado e a marca de abertura já estão em commit, mas só nesta máquina")
    elif args.comando == "relatorio":
        from . import relatorio_da_prova

        try:
            print(f"relatório do experimento em {relatorio_da_prova.gravar(RELATORIOS, DOCS)}")
        except relatorio_da_prova.RelatorioRecusado as erro:
            raise SystemExit(f"relatório não gerado: {erro}")
    elif args.comando == "base":
        base(captura)
    elif args.comando == "capturar":
        capturar(args.captura or hoje_em_brasilia())


if __name__ == "__main__":
    main()
