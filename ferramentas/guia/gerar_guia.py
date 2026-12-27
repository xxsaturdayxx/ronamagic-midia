#!/usr/bin/env python3
"""Reel 9:16 com imagem em movimento, narração e legenda sincronizada (RonaMagic).

Usado no "Guia do turista" semanal. Criado em 26/12/2026 a partir do Reel do Kids Night.

Uso (da raiz do clone do ronamagic-midia):
  python3 ferramentas/guia/gerar_guia.py dados.json saida/            gera saida/guia.mp4 e saida/quadros.jpg
  python3 ferramentas/guia/gerar_guia.py dados.json saida/ --quadros  só os quadros de conferência (rápido)

dados.json (ver exemplo.json):
  "titulo": ["Que horas chegar", "no jogo da NBA?"]   2 linhas curtas, no alto durante o 1º bloco
  "narracao": "tomada.mp3"
  "palavras": "palavras.json"    a lista "words" que o ElevenLabs devolve com a geração (texto, início, fim)
  "blocos": uma entrada por frase da narração, na ordem:
      "legendas": [["texto na tela", "texto enviado à voz"], ["texto igual nos dois"]]
                  Juntas, na ordem, as formas enviadas à voz têm de repetir a narração inteira
                  (sem as marcas [pause] e [warmly]). É daí que sai o tempo de cada legenda.
      "cenas":   ["mascote-bateria", ["loja-foto", 2]]   nomes do catalogo.json (ou o objeto completo).
                  ["nome", 2] faz a cena entrar junto com a legenda 2 do bloco (a primeira é a 0);
                  sem números, o bloco é dividido em partes iguais. Conte ~1 cena a cada 2 segundos.
                  Com casa decimal, ["nome", 0.9], a cena entra tantos segundos depois do começo do bloco.
                  A primeira cena do vídeo tem de ser um VÍDEO, nunca foto parada.
      "final": true   no último bloco: mostra o cartão final em vez de cenas.
  "final": {"etiqueta": "...", "titulo": "...", "linhas": ["...", "..."], "botao": "..."}   sem preço
  "voz_ia": true                 false quando a voz for gravada pelo Rod (tira o selo de IA)
  Opcionais, criados para as noites temáticas (ver 2027-01/brazil-night/dados.json):
  "faixa": "texto"               etiqueta que fica no lugar do título depois que ele sai
  "tema": {"etiqueta": "#009739", "etiqueta_texto": "#FFFFFF", "riscos": ["#009739", "#FFDF00"]}
                                 cor das etiquetas e pinceladas no título e no cartão final
  "titulo_faixa": {"y": 1120, "altura": 330, "cor": "#FFD200", "texto": "#0B1F4B", "fio": "#009739"}
                                 título numa faixa de lado a lado, com o centro na altura "y": para quando
                                 há um rosto no alto do quadro (ver 2027-01/warriors/dados.json)
  legenda com o texto da tela vazio, ["", "texto enviado à voz"]: não aparece (o título já diz a frase)
  "legenda_y": 1230 num bloco    altura da legenda nesse bloco (padrão 872)
                                 As cenas do Tourism-Family-Fun (mascote-salto, mascote-bateria, bateria-show,
                                 crianca-ombros) têm um letreiro em inglês que só a legenda na altura padrão cobre.
  "estalo": true numa cena       o movimento começa rápido e termina devagar
  "credito": "Imagens: Orlando Magic"

As pausas longas da narração são encurtadas sozinhas. Só material de material-oficial/ (parceiro) ou
de material-proprio/ (filmado pelo Rod). Nunca trecho de transmissão nem foto de outra origem.
"""
import json, os, re, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
ARTE = os.path.join(RAIZ, "ferramentas", "chamada", "assets")
W, H, FPS = 1080, 1920, 30
AZUL, AMBAR, BRANCO, PRATA = (11, 31, 75), (245, 166, 35), (255, 255, 255), (196, 206, 212)
SORA, CAVEAT = os.path.join(ARTE, "Sora-ExtraBold.ttf"), os.path.join(ARTE, "CaveatBrush.ttf")
PAUSA_MAX, PAUSA_NOVA = 0.42, 0.28      # pausa maior que a primeira vira a segunda
CAUDA = 1.4                             # tempo do cartão final depois da última palavra


def fonte(p, s):
    return ImageFont.truetype(p, s)


def inter(peso):
    return "/usr/share/fonts/opentype/inter/Inter-%s.otf" % peso


def pare(msg):
    sys.exit("ERRO: " + msg)


# ---------------------------------------------------------------- tempo das palavras
def limpar(t):
    return re.sub(r"\[[^\]]*\]", " ", t).split()


def ler_palavras(caminho):
    d = json.load(open(caminho, encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("words") or pare("palavras.json sem a lista 'words'")
    saida = []
    for w in d:
        t = (w.get("text") or w.get("word") or "").strip()
        if not t or re.fullmatch(r"\[[^\]]*\]", t):
            continue
        ini = w.get("start", w.get("start_time", w.get("start_s")))
        fim = w.get("end", w.get("end_time", w.get("end_s")))
        for i, parte in enumerate(limpar(t) or []):
            n = len(limpar(t)); passo = (fim - ini) / n
            saida.append((parte, ini + i * passo, ini + (i + 1) * passo))
    return saida


def alinhar(blocos, palavras):
    k, linhas = 0, []
    for b, bloco in enumerate(blocos):
        for leg in bloco["legendas"]:
            tela, voz = leg[0], leg[-1]
            toks = limpar(voz)
            trecho = palavras[k:k + len(toks)]
            norma = lambda x: re.sub(r"[^\wˈˌəɛɪæʒʃɔːɑɾʌʊ]", "", x.lower())
            if len(trecho) < len(toks) or any(norma(a) != norma(c[0]) for a, c in zip(toks, trecho)):
                pare("a legenda %r não bate com a narração a partir da palavra %d: %s"
                     % (voz, k, " ".join(p[0] for p in palavras[k:k + len(toks) + 2])))
            linhas.append([b, tela, trecho[0][1], trecho[-1][2]])
            k += len(toks)
    if k != len(palavras):
        pare("sobraram palavras sem legenda: " + " ".join(p[0] for p in palavras[k:]))
    return linhas


def encurtar(palavras):
    """Devolve os cortes de silêncio (na fonte) e a função fonte -> linha do tempo."""
    cortes = [(0.0, max(0.0, palavras[0][1] - 0.06))]
    for a, c in zip(palavras, palavras[1:]):
        vazio = c[1] - a[2]
        if vazio > PAUSA_MAX:
            meio = (a[2] + c[1]) / 2; tira = (vazio - PAUSA_NOVA) / 2
            cortes.append((meio - tira, meio + tira))

    def mapa(t):
        return t - sum(min(max(t - a, 0), b - a) for a, b in cortes)
    return cortes, mapa


# ---------------------------------------------------------------- imagem
_vid, _img = {}, {}


def achar(nome, pasta):
    for base in ("material-proprio", "material-oficial/" + pasta):
        p = os.path.join(RAIZ, base, nome)
        if os.path.exists(p):
            return p
    return nome if os.path.exists(nome) else pare("não achei " + nome)


def quadro_video(caminho, t):
    v = _vid.get(caminho)
    if v is None:
        c = cv2.VideoCapture(caminho); v = _vid[caminho] = {"c": c, "fps": c.get(cv2.CAP_PROP_FPS), "i": -1, "f": None}
    n = int(round(t * v["fps"]))
    if n < v["i"] or n > v["i"] + 40:
        v["c"].set(cv2.CAP_PROP_POS_FRAMES, n); v["i"] = n - 1
    while v["i"] < n:
        ok, f = v["c"].read(); v["i"] += 1
        if ok:
            v["f"] = f
        else:
            break
    return v["f"]


def foto(caminho):
    if caminho not in _img:
        im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
        if im.height > 2600:
            im = im.resize((int(im.width * 2600 / im.height), 2600), Image.LANCZOS)
        _img[caminho] = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    return _img[caminho]


def recorte(im, x, y, zoom):
    h, w = im.shape[:2]; ch = h / zoom; cw = ch * W / H
    if cw > w:
        cw = w / zoom; ch = cw * H / W
    x0 = min(max(x * w - cw / 2, 0), w - cw); y0 = min(max(y * h - ch / 2, 0), h - ch); s = W / cw
    return cv2.warpAffine(im, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (W, H),
                          flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


def par(v, padrao):
    v = padrao if v is None else v
    return (v[0], v[-1]) if isinstance(v, list) else (v, v)


def imagem_da_cena(c, u):
    """u = 0..1 dentro da cena."""
    if c.get("estalo"):
        u = 1 - (1 - u) ** 4
    x, y, z = [a + (b - a) * u for a, b in (par(c.get("x"), 0.5), par(c.get("y"), 0.5),
                                            par(c.get("zoom"), 1.0 if "video" in c else [1.0, 1.1]))]
    if "video" in c:
        return recorte(quadro_video(achar(c["video"], "videos"), c["de"] + (c["ate"] - c["de"]) * u * c["_uso"]), x, y, z)
    return recorte(foto(achar(c["foto"], "fotos")), x, y, z)


# ---------------------------------------------------------------- textos
def camada(desenho):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); desenho(im, ImageDraw.Draw(im)); a = np.array(im)
    alfa = a[..., 3]; ys, xs = np.where(alfa > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return a[y0:y1, x0:x1, 2::-1].astype(np.uint16), alfa[y0:y1, x0:x1, None].astype(np.uint16), (y0, y1, x0, x1)


def por(base, c, op=1.0):
    rgb, a, (y0, y1, x0, x1) = c
    a = (a * op).astype(np.uint16) if op < 1 else a
    r = base[y0:y1, x0:x1].astype(np.uint16)
    base[y0:y1, x0:x1] = ((r * (255 - a) + rgb * a + 127) // 255).astype(np.uint8)


def bola(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=AMBAR); w = max(2, r // 7)
    d.line([cx - r, cy, cx + r, cy], fill=AZUL, width=w); d.line([cx, cy - r, cx, cy + r], fill=AZUL, width=w)
    d.arc([cx - r * 1.9, cy - r, cx - r * .35, cy + r], -60, 60, fill=AZUL, width=w)
    d.arc([cx + r * .35, cy - r, cx + r * 1.9, cy + r], 120, 240, fill=AZUL, width=w)


def logo(d, x, y, e=1.0):
    fr, fm = fonte(CAVEAT, int(96 * e)), fonte(SORA, int(64 * e))
    d.text((x, y), "Rona", font=fr, fill=AMBAR, anchor="ls")
    x2 = x + d.textlength("Rona", font=fr) + 22 * e; r = int(22 * e); bola(d, int(x2 + r), int(y - 24 * e), r)
    d.text((x2 + 2 * r + 22 * e, y), "Magic", font=fm, fill=BRANCO, anchor="ls")


def degrade(im, y0, y1, a0, a1):
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = AZUL
    g[..., 3] = np.interp(np.arange(H), [y0, y1], [a0, a1]).astype(np.uint8)[:, None]
    im.alpha_composite(Image.fromarray(g))


def pincel(im, p0, p1, larg, cor, semente=1):
    """Pincelada seca de p0 a p1: cerdas irregulares, falhando mais perto do fim."""
    r = np.random.default_rng(semente); e = 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; comp = float(np.hypot(dx, dy)); L, B = int(comp * e), int(larg * e)
    ruido = lambda a, b: cv2.resize(r.random((max(2, a), max(4, b))).astype(np.float32), (B, L), interpolation=cv2.INTER_CUBIC)
    cerda = .62 * ruido(3, int(B / (2.6 * e))) + .38 * ruido(int(L / (55 * e)) + 2, int(B / (1.6 * e)))
    u = np.linspace(0, 1, L, dtype=np.float32)[:, None]; v = np.linspace(-1, 1, B, dtype=np.float32)[None, :]
    ponta = ruido(1, int(B / (3.2 * e)))
    corte = .20 + .52 * np.clip((u - .50) / .50, 0, 1) ** 1.7 + .30 * np.clip(np.abs(v) - .80, 0, 1) / .20
    m = np.clip((cerda - corte) * 9, 0, 1) * np.clip((u - .05 * ponta) * 60, 0, 1) * np.clip((1 - .16 * ponta - u) * 60, 0, 1)
    rgb = [int(cor.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)]
    faixa = np.zeros((L, B, 4), np.uint8); faixa[..., :3] = rgb; faixa[..., 3] = (m * 255).astype(np.uint8)
    f = Image.fromarray(faixa).rotate(float(np.degrees(np.arctan2(dx, dy))), Image.BICUBIC, expand=True)
    f = f.resize((max(1, f.width // e), max(1, f.height // e)), Image.LANCZOS)
    c = Image.new("RGBA", im.size, (0, 0, 0, 0))
    c.paste(f, (int((p0[0] + p1[0]) / 2 - f.width / 2), int((p0[1] + p1[1]) / 2 - f.height / 2)))
    im.alpha_composite(c)


def caber(d, texto, arquivo, tam, largura):
    f = fonte(arquivo, tam)
    while d.textlength(texto, font=f) > largura and tam > 30:
        tam -= 2; f = fonte(arquivo, tam)
    return f


def camadas(dados, linhas):
    L = {}
    tema = dados.get("tema") or {}; riscos = tema.get("riscos")
    cor_et, cor_tx = tema.get("etiqueta", AMBAR), tema.get("etiqueta_texto", AZUL)
    altura = {l[0]: b["legenda_y"] for b in dados["blocos"] if "legenda_y" in b for l in b["legendas"]}

    def topo(im, d):
        degrade(im, 0, 520, 205, 0); logo(d, 70, 235, .82)
        d.text((W - 70, 215), dados.get("credito", "Imagens: Orlando Magic"), font=fonte(inter("Regular"), 24), fill=PRATA, anchor="rs")

    def titulo(im, d):
        fx = dados.get("titulo_faixa")
        if fx:                                          # de lado a lado, um pouco inclinada
            alt = fx.get("altura", 330); m = 60; f = Image.new("RGBA", (W + 4 * m, alt + 4 * m), (0, 0, 0, 0)); df = ImageDraw.Draw(f)
            df.rectangle([0, 2 * m - 16, f.width, 2 * m + alt + 16], fill=fx.get("fio", cor_tx)); df.rectangle([0, 2 * m, f.width, 2 * m + alt], fill=fx.get("cor", cor_et))
            n = len(dados["titulo"]); ft = min((caber(df, s, SORA, 124, W - 130) for s in dados["titulo"]), key=lambda x: x.size); passo = alt / (n + .12)
            for k, s in enumerate(dados["titulo"]):
                df.text((f.width / 2, 2 * m + alt / 2 + (k - (n - 1) / 2) * passo), s, font=ft, fill=fx.get("texto", cor_tx), anchor="mm")
            f = f.rotate(fx.get("giro", 1.6), Image.BICUBIC); im.paste(f, (-2 * m, int(fx["y"] - alt / 2 - 2 * m)), f)
            return
        if riscos:
            pincel(im, (74, 556), (600, 540), 26, riscos[0], 3); pincel(im, (74, 590), (470, 578), 18, riscos[1], 8)
            d = ImageDraw.Draw(im)
        for k, (t, cor) in enumerate(zip(dados["titulo"], (BRANCO, AMBAR))):
            d.text((70, 300 + k * 104), t, font=caber(d, t, SORA, 92, W - 140), fill=cor, anchor="lt", stroke_width=3, stroke_fill=AZUL)

    def faixa(im, d):
        f = caber(d, dados["faixa"], inter("Bold"), 40, W - 200); lw = d.textlength(dados["faixa"], font=f) + 64
        d.rounded_rectangle([70, 296, 70 + lw, 368], 36, fill=cor_et); d.text((102, 332), dados["faixa"], font=f, fill=cor_tx, anchor="lm")

    def selo(im, d):
        d.text((70, 1545), "Voz de Rod gerada por IA", font=fonte(inter("Medium"), 24), fill=BRANCO, anchor="ls", stroke_width=2, stroke_fill=AZUL)

    def fim(im, d):
        c = dados["final"]; degrade(im, 620, 1010, 0, 250); d.rectangle([0, 1010, W, H], fill=AZUL)
        if riscos:
            sobe = 170 if 70 + d.textlength(c["titulo"], font=caber(d, c["titulo"], SORA, 98, W - 140)) > 790 else 0   # título comprido
            for k, (a, b, l) in enumerate([((800, 1040), (1150, 690), 74), ((905, 1060), (1190, 775), 46)]):
                pincel(im, (a[0], a[1] - sobe), (b[0], b[1] - sobe), l, riscos[k], 11 + k)
            for k, (a, b, l) in enumerate([((830, 1960), (1130, 1735), 70), ((700, 1960), (900, 1810), 34)]):
                pincel(im, a, b, l, riscos[k], 21 + k)
            d = ImageDraw.Draw(im)
        fe = fonte(inter("Bold"), 40); lw = d.textlength(c["etiqueta"], font=fe) + 64
        d.rounded_rectangle([70, 860, 70 + lw, 932], 36, fill=cor_et); d.text((102, 896), c["etiqueta"], font=fe, fill=cor_tx, anchor="lm")
        d.text((70, 966), c["titulo"], font=caber(d, c["titulo"], SORA, 98, W - 140), fill=BRANCO, anchor="lt")
        y = 1100; fl = min((caber(d, t, inter("SemiBold"), 46, W - 140) for t in c.get("linhas", [])), key=lambda f: f.size, default=None)
        for t in c.get("linhas", []):
            d.text((70, y), t, font=fl, fill=PRATA, anchor="lt"); y += 66
        y = max(y + 50, 1290)
        d.rounded_rectangle([70, y, W - 70, y + 116], 30, fill=AMBAR)
        d.text((W / 2, y + 58), c["botao"], font=caber(d, c["botao"], SORA, 46, W - 220), fill=AZUL, anchor="mm")
        s = Image.open(os.path.join(ARTE, "selo-authorized.png")).convert("RGBA")
        im.alpha_composite(s, (W - 70 - s.width, y + 170)); logo(d, 70, y + 236, .7)
        if dados.get("voz_ia", True):
            d.text((70, y + 290), "Voz de Rod gerada por IA", font=fonte(inter("Regular"), 24), fill=PRATA, anchor="ls")

    L["topo"], L["titulo"], L["fim"] = camada(topo), camada(titulo), camada(fim)
    if dados.get("voz_ia", True):
        L["selo"] = camada(selo)
    if dados.get("faixa"):
        L["faixa"] = camada(faixa)
    for _, t, _, _ in linhas:
        if not t:
            continue

        def leg(im, d, t=t):
            f = caber(d, t, SORA, 78, W - 200); lw = max(d.textlength(t, font=f) + 90, 700); x = (W - lw) / 2
            y = altura.get(t, 872)
            d.rounded_rectangle([x, y, x + lw, y + 158], 34, fill=BRANCO); d.text((W / 2, y + 79), t, font=f, fill=AZUL, anchor="mm")
        L["leg:" + t] = camada(leg)
    return L


# ---------------------------------------------------------------- montagem
def main(caminho, saida, so_quadros):
    os.makedirs(saida, exist_ok=True)
    base = os.path.dirname(os.path.abspath(caminho)); dados = json.load(open(caminho, encoding="utf-8"))
    for k in ("narracao", "palavras"):
        if not os.path.isabs(dados[k]):
            dados[k] = os.path.join(base, dados[k])
    cat = json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))
    palavras = ler_palavras(dados["palavras"]); blocos = dados["blocos"]
    if not blocos[-1].get("final"):
        pare('o último bloco precisa de "final": true')
    cortes, mapa = encurtar(palavras)
    linhas = [[b, t, mapa(i), mapa(f)] for b, t, i, f in alinhar(blocos, palavras)]
    inicio = [min(l[2] for l in linhas if l[0] == b) for b in range(len(blocos))]
    inicio = [0.0] + [max(0, i - 0.08) for i in inicio[1:]]
    total = round(max(l[3] for l in linhas) + CAUDA, 2); fim_cenas = inicio[-1]

    cenas = []
    for b, bloco in enumerate(blocos[:-1]):
        lista = [c if isinstance(c, list) else [c, None] for c in bloco["cenas"]]
        legs = [l for l in linhas if l[0] == b]; passo = (inicio[b + 1] - inicio[b]) / len(lista)
        entra = [inicio[b] if k == 0 else inicio[b] + k * passo if n is None else inicio[b] + n if isinstance(n, float)
                 else legs[n][2] - .06 for k, (_, n) in enumerate(lista)]
        for k, (c, _) in enumerate(lista):
            c = dict(cat.get(c) or pare("cena fora do catálogo: %s" % c)) if isinstance(c, str) else dict(c)
            a, z = entra[k], (entra + [inicio[b + 1]])[k + 1]
            if z - a < .4:
                pare("cena com menos de 0,4 s no bloco %d" % b)
            if "video" in c:
                dur = c["ate"] - c["de"]; vel = min(1.0, dur / (z - a)); c["_uso"] = min(1.0, (z - a) / dur)
                if vel < 0.5:
                    print("AVISO: cena de vídeo curta demais (%.1f s para %.1f s): %s" % (dur, z - a, c.get("o_que_e", c["video"])))
            cenas.append((a, z, c))
    if "video" not in cenas[0][2]:
        print("AVISO: a primeira cena é foto; abra com vídeo")
    ultimo = dict(cat[dados["final"].get("cena", "torcida-familia-foto")]); ultimo.setdefault("_uso", 1.0)
    cenas.append((fim_cenas, total, ultimo))
    L = camadas(dados, linhas); fim_titulo = min(inicio[1], 3.2)

    def quadro(t):
        for a, z, c in cenas:
            if a <= t < z or z == total:
                f = imagem_da_cena(c, min(1, (t - a) / (z - a))).copy(); break
        if t >= fim_cenas:
            por(f, L["fim"], min(1, (t - fim_cenas) / .18 + .25)); return f
        por(f, L["topo"])
        if t < fim_titulo:
            por(f, L["titulo"])
        elif "faixa" in L:
            por(f, L["faixa"])
        if "selo" in L:
            por(f, L["selo"])
        atual = [l for l in linhas if l[2] - .04 <= t]
        if atual and atual[-1][1] and (t < atual[-1][3] + .3):
            por(f, L["leg:" + atual[-1][1]])
        return f

    with open(os.path.join(saida, "tempos.txt"), "w", encoding="utf-8") as fh:
        fh.write("total=%.2f s\n" % total)
        fh.writelines("cena %5.2f-%5.2f %s\n" % (a, z, c.get("o_que_e", c.get("video") or c.get("foto"))) for a, z, c in cenas)
        fh.writelines("legenda %5.2f-%5.2f %s\n" % (i, f, t) for _, t, i, f in linhas)

    marcas = sorted({0.0} | {round((a + z) / 2, 2) for a, z, _ in cenas[:-1]} | {round((i + f) / 2, 2) for _, _, i, f in linhas} | {total - .5})
    mini = [cv2.resize(quadro(t), (270, 480), interpolation=cv2.INTER_AREA) for t in marcas]
    for m, t in zip(mini, marcas):
        cv2.putText(m, "%.1f" % t, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 255, 255), 1, cv2.LINE_AA)
    col = 7; mini += [np.zeros_like(mini[0])] * (-len(mini) % col)
    cv2.imwrite(os.path.join(saida, "quadros.jpg"), np.vstack([np.hstack(mini[i:i + col]) for i in range(0, len(mini), col)]), [1, 86])
    print("ok quadros", len(marcas), "| total %.2f s" % total)
    if so_quadros:
        return

    ed, p = [], 0.0
    for a, b in cortes:
        if a > p:
            ed.append((p, a))
        p = b
    ed.append((p, None))
    fc = "".join("[1:a]atrim=start=%.3f%s,asetpts=PTS-STARTPTS,afade=t=in:d=0.01[a%d];" % (a, ":end=%.3f" % b if b else "", i) for i, (a, b) in enumerate(ed))
    fc += "".join("[a%d]" % i for i in range(len(ed))) + "concat=n=%d:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000,apad,atrim=0:%.2f[a]" % (len(ed), total)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                             "-i", dados["narracao"], "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                             os.path.join(saida, "guia.mp4")], stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        proc.stdin.write(cv2.cvtColor(quadro(n / FPS), cv2.COLOR_BGR2RGB).tobytes())
    proc.stdin.close()
    if proc.wait():
        pare("o ffmpeg falhou")
    print("ok guia.mp4")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "--quadros" in sys.argv)
