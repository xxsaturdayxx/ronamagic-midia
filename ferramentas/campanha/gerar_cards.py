#!/usr/bin/env python3
"""Card de feed (1080x1350) e Stories (1080x1920) de um jogo com noite temática, com as cores da noite.

Uso (da raiz do clone do ronamagic-midia):
  python3 -B ferramentas/campanha/gerar_cards.py 2027-01/brazil-night/dados.json saida/ [--preco 31] [--so feed] [--titulo "linha 1|linha 2"]

Lê a parte "cards" do dados.json da campanha (modelo: 2027-01/brazil-night/dados.json). O vídeo da mesma campanha sai
do mesmo arquivo com ferramentas/guia/gerar_guia.py. "--preco" troca o preço sem mexer no arquivo: use o "a partir de"
lido no site no dia. "--titulo" troca o título do mesmo jeito (ex.: o astro que está na foto foi vetado). Sai uma imagem por peça (feed.jpg, story-amanha.jpg, ...) e folha.jpg, para conferir.

"cards": {
  "preco": "31",
  "titulo": ["Noite do Brasil", "na NBA"],
  "jogo": "Magic × Bulls · 19h (horário de Orlando)",
  "local": "Kia Center · música ao vivo, show e comida brasileira",
  "pecas": {"feed": {"tamanho": [1080, 1350], "etiqueta": "...", "foto": "arquivo", "recorte": [x0, y0, largura], "texto": 676}}
}
"recorte" é na foto original, em pixels: canto de cima à esquerda e a largura que ocupa os 1080 do card.
Uma peça pode ter o seu próprio "titulo": ["linha 1", "linha 2"], quando a foto já diz o título geral.
"texto" é a altura em que a etiqueta começa. Só foto de material-oficial/ ou material-proprio/, com o crédito que o script põe.
Nos Stories, nada de texto antes de 250 nem depois de 1660: é onde ficam os botões do aplicativo.
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "guia")); sys.dont_write_bytecode = True
import gerar_guia as g
from gerar_guia import AZUL, AMBAR, BRANCO, PRATA, SORA, inter, fonte, caber

Image.MAX_IMAGE_PIXELS = None
W = 1080


def escurecer(im, y0, y1, a0, a1):
    c = np.zeros((im.height, W, 4), np.uint8); c[..., :3] = AZUL
    c[..., 3] = np.interp(np.arange(im.height), [y0, y1], [a0, a1]).astype(np.uint8)[:, None]
    im.alpha_composite(Image.fromarray(c))


def card(cfg, p, tema, preco):
    alt, y = p["tamanho"][1], p["texto"]; story = alt > 1500
    f = ImageOps.exif_transpose(Image.open(g.achar(p["foto"], "fotos"))).convert("RGB")
    x0, y0, larg = p["recorte"]; e = W / larg; h = min(int((f.height - y0) * e), alt)
    im = Image.new("RGBA", (W, alt), AZUL + (255,))
    im.paste(f.crop((x0, y0, x0 + larg, y0 + int(h / e))).resize((W, h), Image.LANCZOS), (0, 0))
    escurecer(im, 0, 330 if story else 170, 150, 0); escurecer(im, y - 215, y + 30, 0, 255)
    fe = fonte(inter("Bold"), 36); d = ImageDraw.Draw(im); lw = d.textlength(p["etiqueta"], font=fe) + 60
    c1, c2 = tema.get("riscos", ["#F5A623", "#C4CED4"]); x = max(815, int(64 + lw + 62))   # não encosta na etiqueta
    g.pincel(im, (x, y + 60), (x + 350, y - 290), 78, c1, 31); g.pincel(im, (x + 115, y + 70), (x + 385, y - 200), 46, c2, 32)
    d = ImageDraw.Draw(im)
    d.text((W - 64, 292 if story else 84), "Foto: Orlando Magic", font=fonte(inter("Medium"), 24), fill=BRANCO, anchor="rs", stroke_width=2, stroke_fill=AZUL)
    d.rounded_rectangle([64, y, 64 + lw, y + 66], 33, fill=tema.get("etiqueta", AMBAR)); d.text((94, y + 33), p["etiqueta"], font=fe, fill=tema.get("etiqueta_texto", AZUL), anchor="lm")
    y += 94; t1, t2 = p.get("titulo") or cfg["titulo"]
    d.text((64, y), t1, font=caber(d, t1, SORA, 96, W - 128), fill=BRANCO, anchor="lt"); y += 108
    d.text((64, y), t2, font=caber(d, t2, SORA, 96, 560), fill=AMBAR, anchor="lt")
    d.text((W - 64, y + 2), "a partir de", font=fonte(inter("Medium"), 30), fill=PRATA, anchor="rt")
    d.text((W - 64, y + 100), "US$ " + preco, font=fonte(SORA, 72), fill=BRANCO, anchor="rs"); y += 130
    d.text((64, y), cfg["jogo"], font=caber(d, cfg["jogo"], inter("SemiBold"), 40, W - 128), fill=BRANCO, anchor="lt"); y += 56
    d.text((64, y), cfg["local"], font=caber(d, cfg["local"], inter("Regular"), 34, W - 128), fill=PRATA, anchor="lt"); y += 74
    d.rounded_rectangle([64, y, W - 64, y + 100], 28, fill=AMBAR)
    d.text((104, y + 50), "Peça pelo WhatsApp", font=fonte(SORA, 42), fill=AZUL, anchor="lm")
    d.text((W - 104, y + 50), "+1 (407) 409-6253", font=fonte(inter("Bold"), 36), fill=AZUL, anchor="rm"); y += 124
    s = Image.open(os.path.join(g.ARTE, "selo-authorized.png")).convert("RGBA"); im.alpha_composite(s, (W - 64 - s.width, y))
    g.logo(d, 64, y + s.height // 2 + 16, .62); d.text((388, y + s.height // 2 + 2), "ronamagic.com", font=fonte(inter("SemiBold"), 30), fill=PRATA, anchor="lm")
    y += s.height
    if y > alt - (250 if story else 30):
        g.pare("o texto passou do limite de baixo (%d de %d): diminua \"texto\"" % (y, alt))
    return im.convert("RGB")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("dados"); a.add_argument("saida"); a.add_argument("--preco"); a.add_argument("--so"); a.add_argument("--titulo")
    a = a.parse_args(); d = json.load(open(a.dados, encoding="utf-8")); cfg = d["cards"]; os.makedirs(a.saida, exist_ok=True)
    preco = a.preco or cfg["preco"]; feitas = []
    for nome, p in cfg["pecas"].items():
        if a.so and nome != a.so:
            continue
        if a.titulo:
            p["titulo"] = [s.strip() for s in a.titulo.split("|")]
        im = card(cfg, p, d.get("tema") or {}, preco); im.save(os.path.join(a.saida, nome + ".jpg"), quality=93, subsampling=0); feitas.append(im)
        print("ok", nome, im.size, "US$", preco)
    minis = [i.resize((int(i.width * 900 / i.height), 900), Image.LANCZOS) for i in feitas]
    f = Image.new("RGB", (sum(m.width for m in minis) + 20 * (len(minis) - 1), 900), "white"); x = 0
    for m in minis:
        f.paste(m, (x, 0)); x += m.width + 20
    f.save(os.path.join(a.saida, "folha.jpg"), quality=90)
