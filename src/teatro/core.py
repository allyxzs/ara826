"""core.py — núcleo do ARA 826 Teatro.

Parser de texto teatral, mapa de entradas/saídas por personagem e
cena, tempo estimado de cena, cronograma de ensaios a partir da
estreia, lista de cues de luz/som e ficha de produção exportável.
Só stdlib, tudo local e determinístico.

Formato do texto teatral (simples, de propósito):

    TITULO: A Última Sessão        (opcional, primeira linha)
    ATO I
    CENA 1 - A bilheteria
    [LUZ: meia-luz âmbar sobre a bilheteria]
    [SOM: sino da estação, ao longe]
    MARINA: O trem das seis já passou?
    TEO: Passou. E levou a minha carta.
    [Marina fecha a janela.]
    TEO: (baixo) Então ficamos.

Regras:
- ``ATO <n>`` e ``CENA <n> [- título]`` abrem ato/cena.
- Linha entre colchetes é rubrica; ``[LUZ: ...]`` e ``[SOM: ...]``
  viram cues numeradas (LX1, SQ1...).
- ``NOME: fala`` (nome em maiúsculas) é fala; linhas seguintes sem
  marcação continuam a fala anterior.
- Tempo estimado: falas a 130 palavras/minuto + 4 s por rubrica
  (pausa de ação) + 20 s de transição por cena.
"""

import re
from datetime import date, timedelta

PALAVRAS_POR_MINUTO = 130
SEGUNDOS_POR_RUBRICA = 4
SEGUNDOS_TRANSICAO_CENA = 20


class ErroTeatro(Exception):
    pass


_RE_ATO = re.compile(r"^ATO\s+(\S+)\s*(?:[-–—:]\s*(.*))?$", re.IGNORECASE)
_RE_CENA = re.compile(r"^CENA\s+(\S+)\s*(?:[-–—:]\s*(.*))?$", re.IGNORECASE)
_RE_FALA = re.compile(r"^([A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9 .'-]{0,40}):\s*(.*)$")
_RE_TITULO = re.compile(r"^T[IÍ]TULO:\s*(.*)$", re.IGNORECASE)


def analisar_texto(texto):
    """Analisa o texto teatral e devolve a estrutura completa."""
    if not texto or not texto.strip():
        raise ErroTeatro("texto teatral vazio")
    titulo = "Peça sem título"
    atos = []
    ato = None
    cena = None
    fala_aberta = None
    cues = []

    def garantir_cena():
        nonlocal ato, cena
        if ato is None:
            ato = {"numero": "I", "titulo": "", "cenas": []}
            atos.append(ato)
        if cena is None:
            cena = _nova_cena(str(len(ato["cenas"]) + 1), "")
            ato["cenas"].append(cena)
        return cena

    for linha_bruta in texto.splitlines():
        linha = linha_bruta.strip()
        if not linha:
            continue
        m = _RE_TITULO.match(linha)
        if m and not atos:
            titulo = m.group(1).strip() or titulo
            continue
        m = _RE_ATO.match(linha)
        if m:
            ato = {"numero": m.group(1), "titulo": (m.group(2) or "").strip(), "cenas": []}
            atos.append(ato)
            cena = None
            fala_aberta = None
            continue
        m = _RE_CENA.match(linha)
        if m:
            if ato is None:
                ato = {"numero": "I", "titulo": "", "cenas": []}
                atos.append(ato)
            cena = _nova_cena(m.group(1), (m.group(2) or "").strip())
            ato["cenas"].append(cena)
            fala_aberta = None
            continue
        if linha.startswith("[") and linha.endswith("]"):
            c = garantir_cena()
            conteudo = linha[1:-1].strip()
            c["rubricas"].append(conteudo)
            tipo = None
            if conteudo.upper().startswith("LUZ:"):
                tipo = "luz"
            elif conteudo.upper().startswith("SOM:"):
                tipo = "som"
            if tipo:
                prefixo = "LX" if tipo == "luz" else "SQ"
                numero = sum(1 for q in cues if q["tipo"] == tipo) + 1
                cue = {
                    "id": f"{prefixo}{numero}",
                    "tipo": tipo,
                    "descricao": conteudo.split(":", 1)[1].strip(),
                    "ato": ato["numero"],
                    "cena": c["numero"],
                }
                cues.append(cue)
                c["cues"].append(cue["id"])
            fala_aberta = None
            continue
        m = _RE_FALA.match(linha)
        if m and m.group(1).strip() == m.group(1).strip().upper():
            c = garantir_cena()
            nome = " ".join(m.group(1).split()).title()
            fala = {"personagem": nome, "texto": m.group(2).strip()}
            c["falas"].append(fala)
            fala_aberta = fala
            continue
        if fala_aberta is not None:
            fala_aberta["texto"] = (fala_aberta["texto"] + " " + linha).strip()
        else:
            c = garantir_cena()
            c["rubricas"].append(linha)

    cenas = [c for a in atos for c in a["cenas"]]
    if not cenas or all(not c["falas"] for c in cenas):
        raise ErroTeatro("nenhuma fala encontrada — use o formato NOME: fala")

    personagens = {}
    for indice, c in enumerate(cenas):
        palavras_cena = 0
        for fala in c["falas"]:
            palavras = len(fala["texto"].split())
            palavras_cena += palavras
            p = personagens.setdefault(fala["personagem"], {
                "nome": fala["personagem"], "falas": 0, "palavras": 0,
                "cenas": [], "primeira_cena": None, "ultima_cena": None,
            })
            p["falas"] += 1
            p["palavras"] += palavras
            if indice not in p["cenas"]:
                p["cenas"].append(indice)
        c["palavras"] = palavras_cena
        c["personagens"] = sorted({f["personagem"] for f in c["falas"]})
        c["segundos"] = round(
            palavras_cena / PALAVRAS_POR_MINUTO * 60
            + len(c["rubricas"]) * SEGUNDOS_POR_RUBRICA
            + SEGUNDOS_TRANSICAO_CENA
        )
        c["minutos"] = round(c["segundos"] / 60, 1)

    for p in personagens.values():
        p["primeira_cena"] = p["cenas"][0]
        p["ultima_cena"] = p["cenas"][-1]
        # entradas/saídas: transições de presença entre cenas vizinhas
        eventos = []
        presente = False
        for indice in range(len(cenas)):
            esta = indice in p["cenas"]
            if esta and not presente:
                eventos.append({"tipo": "entra", "cena": indice})
            elif presente and not esta:
                eventos.append({"tipo": "sai", "cena": indice})
            presente = esta
        p["eventos"] = eventos

    total_segundos = sum(c["segundos"] for c in cenas)
    return {
        "titulo": titulo,
        "atos": atos,
        "total_cenas": len(cenas),
        "total_falas": sum(len(c["falas"]) for c in cenas),
        "total_palavras": sum(c["palavras"] for c in cenas),
        "total_rubricas": sum(len(c["rubricas"]) for c in cenas),
        "segundos_estimados": total_segundos,
        "minutos_estimados": round(total_segundos / 60, 1),
        "personagens": sorted(personagens.values(), key=lambda p: -p["palavras"]),
        "cues": cues,
        "presenca": [
            {"cena": i, "rotulo": _rotulo_cena(atos, i),
             "personagens": c["personagens"]}
            for i, c in enumerate(cenas)
        ],
    }


def _nova_cena(numero, titulo):
    return {"numero": numero, "titulo": titulo, "falas": [],
            "rubricas": [], "cues": [], "palavras": 0,
            "personagens": [], "segundos": 0, "minutos": 0.0}


def _rotulo_cena(atos, indice):
    contador = 0
    for ato in atos:
        for cena in ato["cenas"]:
            if contador == indice:
                base = f"Ato {ato['numero']} · Cena {cena['numero']}"
                return base + (f" — {cena['titulo']}" if cena["titulo"] else "")
            contador += 1
    return f"Cena {indice + 1}"


def formatar_duracao(segundos):
    minutos, resto = divmod(int(segundos), 60)
    if minutos == 0:
        return f"{resto}s"
    return f"{minutos}min{resto:02d}s" if resto else f"{minutos}min"


# ------------------------------------------------------- cronograma

# (dias antes da estreia, tipo, foco) — montagem regressiva clássica.
_PLANO_ENSAIOS = [
    (35, "leitura de mesa", "leitura completa e conversa sobre o texto"),
    (28, "leitura de mesa", "personagens, subtexto e primeiras marcações"),
    (24, "marcação", "ato I: entradas, saídas e bloqueios"),
    (21, "marcação", "ato II: entradas, saídas e bloqueios"),
    (17, "ensaio de cenas", "cenas com mais personagens e transições"),
    (14, "ensaio corrido", "peça inteira sem parar; anotar tempos"),
    (10, "ensaio técnico", "cues de luz e som com a equipe técnica"),
    (7, "ensaio corrido", "ritmo, pausas e rubricas cronometradas"),
    (3, "ensaio geral", "figurino, maquiagem e plateia convidada"),
    (1, "ensaio geral", "últimos ajustes; nada de cena nova"),
    (0, "estreia", "abrir a cortina"),
]


def cronograma_ensaios(estreia):
    """Cronograma regressivo a partir da data de estreia (date ou ISO)."""
    if isinstance(estreia, str):
        try:
            estreia = date.fromisoformat(estreia)
        except ValueError:
            raise ErroTeatro(f"data de estreia inválida: {estreia!r} (use AAAA-MM-DD)")
    dias_semana = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
    sessoes = []
    for antes, tipo, foco in _PLANO_ENSAIOS:
        dia = estreia - timedelta(days=antes)
        sessoes.append({
            "data": dia.isoformat(),
            "dia_semana": dias_semana[dia.weekday()],
            "dias_antes": antes,
            "tipo": tipo,
            "foco": foco,
        })
    return {"estreia": estreia.isoformat(), "sessoes": sessoes}


def ficha_producao(analise, estreia=None):
    """Ficha de produção exportável (dict pronto para JSON/texto)."""
    ficha = {
        "titulo": analise["titulo"],
        "atos": len(analise["atos"]),
        "cenas": analise["total_cenas"],
        "falas": analise["total_falas"],
        "palavras": analise["total_palavras"],
        "duracao_estimada": formatar_duracao(analise["segundos_estimados"]),
        "elenco": [
            {"personagem": p["nome"], "falas": p["falas"],
             "palavras": p["palavras"], "cenas": len(p["cenas"])}
            for p in analise["personagens"]
        ],
        "cues_luz": [c for c in analise["cues"] if c["tipo"] == "luz"],
        "cues_som": [c for c in analise["cues"] if c["tipo"] == "som"],
        "cenas_detalhe": [
            {"rotulo": item["rotulo"], "personagens": item["personagens"]}
            for item in analise["presenca"]
        ],
    }
    if estreia:
        ficha["cronograma"] = cronograma_ensaios(estreia)
    return ficha


def ficha_texto(ficha):
    linhas = [
        f"FICHA DE PRODUÇÃO — {ficha['titulo']}",
        f"Atos: {ficha['atos']} · Cenas: {ficha['cenas']} · Falas: {ficha['falas']} · "
        f"Palavras: {ficha['palavras']} · Duração estimada: {ficha['duracao_estimada']}",
        "",
        "ELENCO (por volume de texto)",
    ]
    for e in ficha["elenco"]:
        linhas.append(f"  {e['personagem']}: {e['falas']} falas, {e['palavras']} palavras, "
                      f"{e['cenas']} cena(s)")
    linhas.append("")
    linhas.append("CUES DE LUZ")
    linhas += [f"  {c['id']} (ato {c['ato']}, cena {c['cena']}): {c['descricao']}"
               for c in ficha["cues_luz"]] or ["  (nenhuma)"]
    linhas.append("CUES DE SOM")
    linhas += [f"  {c['id']} (ato {c['ato']}, cena {c['cena']}): {c['descricao']}"
               for c in ficha["cues_som"]] or ["  (nenhuma)"]
    if "cronograma" in ficha:
        linhas.append("")
        linhas.append(f"CRONOGRAMA (estreia {ficha['cronograma']['estreia']})")
        for s in ficha["cronograma"]["sessoes"]:
            linhas.append(f"  {s['data']} ({s['dia_semana']}) — {s['tipo']}: {s['foco']}")
    return "\n".join(linhas) + "\n"


# ------------------------------------------------------------------ demo

TEXTO_DEMO = """TITULO: A Última Sessão
ATO I
CENA 1 - A bilheteria
[LUZ: meia-luz âmbar sobre a bilheteria]
[SOM: sino da estação, ao longe]
MARINA: O trem das seis já passou, Teo?
TEO: Passou. E levou a minha carta junto.
MARINA: Então a gente vende o último ingresso e fecha a porta.
[Marina gira a placa para FECHADO.]
CENA 2 - A sala de espera
[LUZ: luz fria de janela, fim de tarde]
LIA: Vocês viram um envelope azul por aqui?
MARINA: Envelope azul? Só se for o do cartaz antigo.
TEO: Eu vi. Estava debaixo do banco, perto da janela.
LIA: Era a minha passagem. Sem ela, eu fico.
ATO II
CENA 1 - O palco vazio
[LUZ: um único foco central, poeira no feixe]
[SOM: piano desafinado, três notas]
TEO: Se o trem não volta, a gente encena a partida.
MARINA: Com que plateia, Teo? A sala está vazia.
LIA: Comigo. Eu assisto. E depois eu conto lá fora.
[Os três olham para a plateia.]
CENA 2 - A partida encenada
[LUZ: amanhecer dourado tomando o palco]
[SOM: apito de trem, agora perto]
MARINA: Senhores passageiros, última chamada!
TEO: Bilhetes na mão, coração na janela.
LIA: Eu vou. Nem que seja só até a próxima estação.
"""

ESTREIA_DEMO = "2026-12-20"


def demo():
    analise = analisar_texto(TEXTO_DEMO)
    ficha = ficha_producao(analise, ESTREIA_DEMO)
    return {
        "agente": "ARA 826 Teatro",
        "titulo": analise["titulo"],
        "atos": len(analise["atos"]),
        "cenas": analise["total_cenas"],
        "falas": analise["total_falas"],
        "palavras": analise["total_palavras"],
        "rubricas": analise["total_rubricas"],
        "duracao_estimada": formatar_duracao(analise["segundos_estimados"]),
        "minutos_estimados": analise["minutos_estimados"],
        "elenco": ficha["elenco"],
        "cues": analise["cues"],
        "presenca": analise["presenca"],
        "cronograma": ficha["cronograma"],
        "analise": analise,
    }


def relatorio_demo():
    d = demo()
    linhas = [
        "ARA 826 · Teatro — demonstração determinística (offline)",
        "",
        f"Peça demo: {d['titulo']} · {d['atos']} atos · {d['cenas']} cenas · "
        f"{d['falas']} falas · {d['palavras']} palavras · {d['rubricas']} rubricas",
        f"Duração estimada: {d['duracao_estimada']} "
        f"(falas a {PALAVRAS_POR_MINUTO} palavras/min + pausas de rubrica + transições)",
        "",
        "Elenco (por volume de texto):",
    ]
    for e in d["elenco"]:
        linhas.append(f"  {e['personagem']}: {e['falas']} falas, {e['palavras']} palavras, "
                      f"{e['cenas']} cena(s)")
    linhas.append("")
    linhas.append("Presença por cena:")
    for item in d["presenca"]:
        linhas.append(f"  {item['rotulo']}: {', '.join(item['personagens'])}")
    linhas.append("")
    linhas.append("Cues:")
    for c in d["cues"]:
        linhas.append(f"  {c['id']} (ato {c['ato']}, cena {c['cena']}): {c['descricao']}")
    linhas.append("")
    linhas.append(f"Cronograma para a estreia de {ESTREIA_DEMO}:")
    for s in d["cronograma"]["sessoes"]:
        linhas.append(f"  {s['data']} ({s['dia_semana']}) — {s['tipo']}")
    return "\n".join(linhas) + "\n"


# --------------------------------------------------------------- gráfico

def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def grafico_svg(analise=None):
    """Presença de personagens por cena, gerada pelo próprio código."""
    if analise is None:
        analise = analisar_texto(TEXTO_DEMO)
    personagens = [p["nome"] for p in analise["personagens"]]
    cenas = analise["presenca"]
    celula_w, celula_h = 118, 44
    margem_x, topo = 150, 96
    largura = margem_x + len(cenas) * celula_w + 30
    altura = topo + len(personagens) * celula_h + 64
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#1d0f14"/>',
        f'<text x="{margem_x}" y="40" font-family="Georgia, serif" font-size="24" '
        f'fill="#f3d9a4">ARA 826 · Teatro — presença por cena</text>',
        f'<text x="{margem_x}" y="66" font-family="Georgia, serif" font-size="14" '
        f'fill="#c9a86a">{_esc(analise["titulo"])} · {analise["total_cenas"]} cenas · '
        f'duração estimada {formatar_duracao(analise["segundos_estimados"])}</text>',
    ]
    for j, item in enumerate(cenas):
        x = margem_x + j * celula_w
        rotulo = item["rotulo"].split(" — ")[0]
        partes.append(
            f'<text x="{x + celula_w // 2}" y="{topo - 12}" text-anchor="middle" '
            f'font-family="Georgia, serif" font-size="13" fill="#f3d9a4">{_esc(rotulo)}</text>')
    for i, nome in enumerate(personagens):
        y = topo + i * celula_h
        partes.append(
            f'<text x="{margem_x - 14}" y="{y + celula_h // 2 + 5}" text-anchor="end" '
            f'font-family="Georgia, serif" font-size="16" fill="#f3d9a4">{_esc(nome)}</text>')
        for j, item in enumerate(cenas):
            x = margem_x + j * celula_w
            presente = nome in item["personagens"]
            cor = "#a4133c" if presente else "#33202a"
            partes.append(
                f'<rect x="{x + 3}" y="{y + 3}" width="{celula_w - 6}" height="{celula_h - 6}" '
                f'rx="6" fill="{cor}"/>')
            if presente:
                partes.append(
                    f'<circle cx="{x + celula_w // 2}" cy="{y + celula_h // 2}" r="9" '
                    f'fill="#ffd166"/>')
    partes.append(
        f'<text x="{margem_x}" y="{altura - 22}" font-family="Georgia, serif" font-size="13" '
        f'fill="#c9a86a">Gerado por ./bin/ara826 grafico — ponto dourado = personagem em cena. 100% local.</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
