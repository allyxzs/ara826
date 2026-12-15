#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) do ARA 826.

Cena: o palco italiano visto da plateia — arco do proscênio dourado,
cortina vermelha com pregas (abre ao longo do GIF), bandô, feixes de
refletor, os três atores da peça demo em cena e a ribalta acesa.
Dados reais da demo: A Última Sessão, 4 cenas, 13 falas, 2min44s.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
ATORES = [("Marina", (164, 19, 60)), ("Lia", (39, 65, 86)), ("Teo", (46, 94, 78))]


def fonte(tamanho, negrito=False):
    nomes = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for nome in nomes:
        if os.path.exists(nome):
            return ImageFont.truetype(nome, tamanho)
    return ImageFont.load_default()


def cortina(d, x0, x1, y0, y1):
    largura = max(4, x1 - x0)
    for x in range(x0, x1, 7):
        fase = ((x - x0) % 42) / 42
        brilho = int(70 + 90 * abs(math.sin(fase * math.pi)))
        d.rectangle([x, y0, min(x + 7, x1), y1], fill=(brilho + 40, 12, 32))
    d.rectangle([x0, y1 - 8, x0 + largura, y1], fill=(217, 164, 65))


def cena(quadro=0, total=12):
    img = Image.new("RGB", (W, H), (18, 6, 11))
    d = ImageDraw.Draw(img, "RGBA")
    abertura = quadro / max(1, total - 1)  # 0 fechada -> 1 aberta

    # fundo do palco e tábuas
    d.rectangle([70, 60, 750, 400], fill=(43, 24, 48))
    for r in range(240, 40, -24):
        d.ellipse([410 - r, 150 - r // 2, 410 + r, 150 + r // 2], fill=(255, 209, 102, 8))
    for i in range(9):
        y = 318 + i * 10
        d.line([70, y, 750, y], fill=(74, 47, 27), width=5)
    for x in range(110, 750, 80):
        d.line([x, 318, x - 26, 400], fill=(58, 37, 20), width=3)

    # feixes dos refletores
    for cx, alvo in ((180, 300), (640, 520)):
        d.polygon([(cx - 12, 66), (cx + 12, 66), (alvo + 90, 356), (alvo - 90, 356)],
                  fill=(255, 230, 160, 42))

    # cenário: título da cena
    d.text((410, 126), "ATO II · CENA 2", font=fonte(16, True), fill=(255, 209, 102), anchor="mm")
    d.text((410, 158), "A partida encenada", font=fonte(34, True), fill=(255, 243, 214), anchor="mm")
    d.text((410, 188), "LX4 — amanhecer dourado tomando o palco",
           font=fonte(15), fill=(232, 207, 154), anchor="mm")

    # atores entrando conforme a cortina abre
    for i, (nome, cor) in enumerate(ATORES):
        cx = 280 + i * 130
        desloc = int((1 - abertura) * (120 if i == 0 else -120 if i == 2 else 0))
        cx += desloc
        d.ellipse([cx - 52, 352, cx + 52, 368], fill=(0, 0, 0, 110))
        d.rounded_rectangle([cx - 37, 262, cx + 37, 360], radius=30, fill=cor)
        d.ellipse([cx - 23, 216, cx + 23, 262], fill=(247, 227, 176))
        d.text((cx, 382), nome, font=fonte(17, True), fill=(255, 243, 214), anchor="mm")

    # cortinas laterais (coxias) que se recolhem
    largura_cortina = int(250 - abertura * 150)
    cortina(d, 58, 58 + largura_cortina, 54, 404)
    cortina(d, 762 - largura_cortina, 762, 54, 404)
    # bandô no topo
    for x in range(58, 762, 7):
        fase = ((x - 58) % 42) / 42
        brilho = int(70 + 90 * abs(math.sin(fase * math.pi)))
        fundo = 92 + int(14 * math.sin((x - 58) / 704 * math.pi * 5))
        d.rectangle([x, 40, x + 7, fundo], fill=(brilho + 40, 12, 32))
    d.arc([58, 62, 762, 118], 0, 180, fill=(217, 164, 65), width=5)

    # arco do proscênio dourado
    for desloc, cor in ((0, (138, 90, 23)), (7, (217, 164, 65)), (14, (184, 134, 11))):
        d.rounded_rectangle([34 + desloc, 22 + desloc, 786 - desloc, 418 - desloc],
                            radius=120, outline=cor, width=7)

    # ribalta
    d.rectangle([70, 404, 750, 440], fill=(24, 10, 16))
    for i in range(11):
        cx = 112 + i * 60
        acesa = (i + quadro) % 2 == 0
        cor = (255, 209, 102) if acesa else (184, 134, 11)
        d.ellipse([cx - 16, 410, cx + 16, 436], fill=(255, 209, 102, 60 if acesa else 20))
        d.ellipse([cx - 8, 414, cx + 8, 430], fill=cor)
    d.text((410, 450), "ARA 826 · Teatro — A Última Sessão · 4 cenas · 13 falas · 2min44s",
           font=fonte(15, True), fill=(243, 217, 164), anchor="mm")
    return img


def main():
    assets = os.path.join(RAIZ, "assets")
    os.makedirs(assets, exist_ok=True)
    cena(quadro=11).save(os.path.join(assets, "print.png"))
    quadros = [cena(quadro=i) for i in range(12)]
    quadros[0].save(
        os.path.join(assets, "demo.gif"),
        save_all=True, append_images=quadros[1:], duration=220, loop=0,
    )
    print("assets/print.png e assets/demo.gif gerados (820x460)")


if __name__ == "__main__":
    main()
