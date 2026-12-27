#!/usr/bin/env python3
"""Cartaz só com letras, sobre a foto oficial da arena escurecida: para quando o material do Magic não tem foto do jogador.

Uso (da raiz do clone do ronamagic-midia):
  python3 -B ferramentas/campanha/cartaz.py nome GUI SANTOS 15 saida.jpg --formato video
  python3 -B ferramentas/campanha/cartaz.py nome GUI SANTOS 15 saida.jpg --formato story --etiqueta "BRASILEIRO, ALA DO WARRIORS"
  python3 -B ferramentas/campanha/cartaz.py numero 17 PONTOS "NO JOGO DE NATAL" saida.jpg

Formatos do "nome": video (cena do gerar_guia.py), story e feed (campo "foto" das peças do gerar_cards.py, com "recorte"
[0, 0, 1300]). O "numero" é sempre cena de vídeo. Exemplos prontos: gui-santos*.jpg e dezessete-pontos.jpg em 2027-01/warriors/.
Nome comprido: a letra diminui sozinha até caber na largura.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "guia")); sys.dont_write_bytecode = True
import gerar_guia as g

AMARELO, VERDE, AZUL = (255, 210, 0), "#009739", (11, 31, 75)
FORMATOS = {"video": (1296, 2304, 930, 262, True), "story": (1300, 2311, 752, 244, False), "feed": (1300, 1625, 452, 212, False)}


def fundo(w, h):
    f = Image.open(g.achar("arena-tourism-partner.jpeg", "fotos")).convert("RGB"); lw = int(f.height * w / h); x0 = int((f.width - lw) * .5)
    a = np.asarray(f.crop((x0, 0, x0 + lw, f.height)).resize((w, h), Image.LANCZOS)).astype(np.float32) * .34 + np.array(AZUL) * .62
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); return im, ImageDraw.Draw(im)


def nome(primeiro, sobrenome, num, formato, etiqueta):
    w, h, cy, tam, riscos = FORMATOS[formato]; im, d = fundo(w, h)
    while max(d.textlength(s, font=ImageFont.truetype(g.SORA, tam)) for s in (sobrenome, primeiro + "  " + num)) > w * .89:
        tam -= 4
    if riscos:
        g.pincel(im, (w * .04, cy + tam * 1.62), (w * .80, cy + tam * 1.50), int(tam * .20), "#FFD200", 5)
        g.pincel(im, (w * .04, cy + tam * 1.86), (w * .58, cy + tam * 1.77), int(tam * .13), VERDE, 9)
    d = ImageDraw.Draw(im); ft = ImageFont.truetype(g.SORA, tam); op = dict(font=ft, stroke_width=max(4, tam // 34), stroke_fill=AZUL); x = w * .065
    d.text((x, cy - tam * .53), primeiro, fill="white", anchor="lm", **op)
    d.text((w * .945 if riscos else x + max(d.textlength(sobrenome, font=ft), w * .5), cy - tam * .53), num, fill=AMARELO, anchor="rm", **op)
    d.text((x, cy + tam * .53), sobrenome, fill="white", anchor="lm", **op)
    if etiqueta:
        fe = ImageFont.truetype(g.inter("Bold"), int(tam * .215)); lw = d.textlength(etiqueta, font=fe); y = cy - tam * (1.42 if riscos else 1.56)
        d.rounded_rectangle([x, y, x + lw + tam * .34, y + tam * .40], int(tam * .2), fill=AMARELO); d.text((x + tam * .17, y + tam * .20), etiqueta, font=fe, fill=AZUL, anchor="lm")
    return im


def numero(num, palavra, etiqueta):
    w, h = 1296, 2304; im, d = fundo(w, h)

    def linha(s, y, tam, cor):
        while d.textlength(s, font=ImageFont.truetype(g.SORA, tam)) > w * .89:
            tam -= 4
        ft = ImageFont.truetype(g.SORA, tam); b = d.textbbox((0, 0), s, font=ft)
        d.text((w / 2 - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2), s, font=ft, fill=cor, stroke_width=max(5, tam // 40), stroke_fill=AZUL)
    linha(num, 800, 760, AMARELO); linha(palavra, 1215, 212, "white")
    g.pincel(im, (w * .12, 1400), (w * .88, 1376), 50, "#FFD200", 5); g.pincel(im, (w * .12, 1458), (w * .66, 1438), 32, VERDE, 9)
    d = ImageDraw.Draw(im); fe = ImageFont.truetype(g.inter("Bold"), 62); lw = d.textlength(etiqueta, font=fe) + 92
    d.rounded_rectangle([w / 2 - lw / 2, 1510, w / 2 + lw / 2, 1622], 56, fill="white"); d.text((w / 2, 1566), etiqueta, font=fe, fill=AZUL, anchor="mm")
    return im


if __name__ == "__main__":
    a = argparse.ArgumentParser(); s = a.add_subparsers(dest="tipo", required=True)
    n = s.add_parser("nome"); n.add_argument("primeiro"); n.add_argument("sobrenome"); n.add_argument("num"); n.add_argument("saida"); n.add_argument("--formato", choices=FORMATOS, default="video"); n.add_argument("--etiqueta", default="")
    m = s.add_parser("numero"); m.add_argument("num"); m.add_argument("palavra"); m.add_argument("etiqueta"); m.add_argument("saida")
    a = a.parse_args(); im = nome(a.primeiro, a.sobrenome, a.num, a.formato, a.etiqueta) if a.tipo == "nome" else numero(a.num, a.palavra, a.etiqueta)
    im.convert("RGB").save(a.saida, quality=93, subsampling=0); print("ok", a.saida, im.size)
