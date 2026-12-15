"""cli.py — CLI do ARA 826 Teatro.

  bin/ara826 demo [--json]              demonstração determinística
  bin/ara826 analisar [arquivo|-]       atos/cenas/elenco/cues/tempos
  bin/ara826 ensaios --estreia DATA     cronograma regressivo de ensaios
  bin/ara826 ficha [arquivo] [--estreia DATA]   ficha de produção
  bin/ara826 grafico [arquivo]          presença por cena em SVG
  bin/ara826 serve [--porta 8260]       palco italiano web local
"""

import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import PORTA_PADRAO, servir

VERSAO = "1.0.0"

AJUDA = f"""ARA 826 · Teatro {VERSAO}
Dramaturgia, direção e produção de peças.

Parser de texto teatral (atos/cenas/rubricas/falas), mapa de
entradas e saídas, tempo estimado de cena, cronograma de ensaios
a partir da estreia, cues de luz/som e ficha de produção.
Python só com stdlib, tudo local.

Uso:
  ./bin/ara826 demo                     demonstração com a peça embutida
  ./bin/ara826 demo --json              a mesma demo em JSON
  ./bin/ara826 analisar peca.txt        analisa o texto teatral do arquivo
  ./bin/ara826 analisar -               lê o texto da entrada padrão
  ./bin/ara826 analisar                 analisa a peça demo
  ./bin/ara826 ensaios --estreia 2026-12-20
  ./bin/ara826 ficha peca.txt --estreia 2026-12-20
  ./bin/ara826 grafico                  imprime assets/grafico.svg
  ./bin/ara826 grafico arq.svg          grava o gráfico em arq.svg
  ./bin/ara826 serve                    palco em http://127.0.0.1:{PORTA_PADRAO}/
  ./bin/ara826 help                     esta ajuda

Formato do texto: ATO I / CENA 1 - título / [rubrica] /
[LUZ: ...] / [SOM: ...] / NOME: fala. Veja exemplo/peca.txt.
Nada sai desta máquina: sem nuvem, sem CDN, sem telemetria.
"""


def _ler_texto(caminho):
    if not caminho:
        return core.TEXTO_DEMO
    if caminho == "-":
        return sys.stdin.read()
    return Path(caminho).read_text(encoding="utf-8")


def _resumo_analise(a):
    linhas = [
        f"{a['titulo']} · {len(a['atos'])} ato(s) · {a['total_cenas']} cena(s) · "
        f"{a['total_falas']} falas · {a['total_palavras']} palavras · "
        f"{a['total_rubricas']} rubricas",
        f"Duração estimada: {core.formatar_duracao(a['segundos_estimados'])}",
        "",
        "Cenas:",
    ]
    for ato in a["atos"]:
        for cena in ato["cenas"]:
            titulo = f" — {cena['titulo']}" if cena["titulo"] else ""
            linhas.append(
                f"  Ato {ato['numero']} · Cena {cena['numero']}{titulo}: "
                f"{len(cena['falas'])} falas, {cena['palavras']} palavras, "
                f"~{core.formatar_duracao(cena['segundos'])} · "
                f"{', '.join(cena['personagens'])}")
    linhas.append("")
    linhas.append("Elenco e entradas/saídas:")
    for p in a["personagens"]:
        eventos = "; ".join(
            f"{e['tipo']} na cena {e['cena'] + 1}" for e in p["eventos"])
        linhas.append(
            f"  {p['nome']}: {p['falas']} falas, {p['palavras']} palavras, "
            f"{len(p['cenas'])} cena(s) · {eventos}")
    linhas.append("")
    linhas.append("Cues:")
    if a["cues"]:
        for c in a["cues"]:
            linhas.append(f"  {c['id']} (ato {c['ato']}, cena {c['cena']}): {c['descricao']}")
    else:
        linhas.append("  (nenhuma — marque [LUZ: ...] e [SOM: ...] nas rubricas)")
    return "\n".join(linhas) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "-V"):
        print(f"ara826 {VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    try:
        if comando == "demo":
            if "--json" in resto:
                print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
            else:
                sys.stdout.write(core.relatorio_demo())
        elif comando == "analisar":
            p = argparse.ArgumentParser(prog="ara826 analisar")
            p.add_argument("arquivo", nargs="?")
            p.add_argument("--json", action="store_true")
            a = p.parse_args(resto)
            analise = core.analisar_texto(_ler_texto(a.arquivo))
            if a.json:
                print(json.dumps(analise, ensure_ascii=False, indent=2))
            else:
                sys.stdout.write(_resumo_analise(analise))
        elif comando == "ensaios":
            p = argparse.ArgumentParser(prog="ara826 ensaios")
            p.add_argument("--estreia", required=True)
            p.add_argument("--json", action="store_true")
            a = p.parse_args(resto)
            cronograma = core.cronograma_ensaios(a.estreia)
            if a.json:
                print(json.dumps(cronograma, ensure_ascii=False, indent=2))
            else:
                print(f"Cronograma de ensaios — estreia {cronograma['estreia']}:")
                for s in cronograma["sessoes"]:
                    print(f"  {s['data']} ({s['dia_semana']}) — {s['tipo']}: {s['foco']}")
        elif comando == "ficha":
            p = argparse.ArgumentParser(prog="ara826 ficha")
            p.add_argument("arquivo", nargs="?")
            p.add_argument("--estreia")
            p.add_argument("--json", action="store_true")
            a = p.parse_args(resto)
            analise = core.analisar_texto(_ler_texto(a.arquivo))
            ficha = core.ficha_producao(analise, a.estreia)
            if a.json:
                print(json.dumps(ficha, ensure_ascii=False, indent=2))
            else:
                sys.stdout.write(core.ficha_texto(ficha))
        elif comando == "grafico":
            svg = core.grafico_svg()
            if resto and not resto[0].startswith("-"):
                Path(resto[0]).write_text(svg, encoding="utf-8")
            else:
                sys.stdout.write(svg)
        elif comando == "serve":
            p = argparse.ArgumentParser(prog="ara826 serve")
            p.add_argument("--porta", type=int, default=PORTA_PADRAO)
            a = p.parse_args(resto)
            if not 1 <= a.porta <= 65535:
                raise core.ErroTeatro(f"porta inválida: {a.porta}")
            return servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n", file=sys.stderr)
            print(AJUDA)
            return 2
    except core.ErroTeatro as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    except OSError as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    return 0
