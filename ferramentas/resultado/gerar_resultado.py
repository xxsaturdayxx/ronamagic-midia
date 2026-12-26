#!/usr/bin/env python3
"""Gera o Reel "Resultado do jogo" da RonaMagic, versão 4 (26/12/2026).

Uso (da raiz do clone): python3 ferramentas/resultado/gerar_resultado.py dados.json pasta-de-saida

O formato do dados.json é o MESMO da versão 3 (ver exemplo-utah.json). O que mudou na v4, aprovado pelo
Rod em 26/12/2026: abre direto na foto com o placar grande (antes era um cartão escuro parado), a foto
fica visível e em movimento nos 5 quadros, e as cores e letras são as da marca.

dados.json:
- "fotos": 5 entradas [arquivo, foco horizontal 0-1], só de material-oficial/fotos ("fotos_dir").
  A primeira é a abertura: escolha torcida, mascote ou quadra cheia, nunca foto escura ou arena vazia.
  O texto ocupa a metade de baixo: a fachada (kia-center-tourism-4-full.jpg) só mostra céu, evite.
- "narracao": mp3/wav da narração (opcional; sem ela o vídeo sai mudo, 20 s).
- "narracao_texto": 5 frases, uma por quadro (a mesma usada na voz, sem IPA). Serve para achar os cortes.
- "cortes": opcional, 4 instantes em segundos para forçar os cortes (sobrepõe a detecção).

Saída: quadro-1..5.jpg, quadros.jpg (folha de contato), cortes.txt e resultado.mp4.
O crédito "Foto: Orlando Magic" e o selo "Voz de Rod gerada por IA" vão em todo quadro.
"""
import json, os, re, subprocess, sys
import cv2
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "guia")); sys.dont_write_bytecode = True
import gerar_guia as g
from gerar_guia import W, H, FPS, AZUL, AMBAR, BRANCO, PRATA, SORA, inter, fonte, caber

DUR_MUDO = [3, 4, 4, 4, 5]
CAUDA = 0.7
BASE = 1470          # linha em que o texto de cada quadro termina (abaixo dela fica a interface do app)
# foto com letreiro de data antiga: enquadramento que deixa o letreiro de fora
ENQUADRE = {"kia-center-tourism-4-full.jpg": (0.6275, 0.4545, 1.10)}


def bloco(im, d, selo, etiqueta, altura, pintar):
    """Escurece só a parte de baixo, põe a etiqueta e chama pintar(y) com o topo do texto."""
    y = BASE - altura
    g.degrade(im, y - 330, y - 60, 0, 238)
    g.degrade(im, 0, 420, 150, 0)
    g.logo(d, 70, 235, .82)
    d.text((W - 70, 215), "Foto: Orlando Magic", font=fonte(inter("Regular"), 24), fill=PRATA, anchor="rs")
    if selo:
        d.text((70, 1560), "Voz de Rod gerada por IA", font=fonte(inter("Medium"), 24), fill=PRATA, anchor="ls")
    fe = fonte(inter("Bold"), 38); lw = d.textlength(etiqueta, font=fe) + 60
    d.rounded_rectangle([70, y - 104, 70 + lw, y - 36], 34, fill=AMBAR)
    d.text((100, y - 70), etiqueta, font=fe, fill=AZUL, anchor="lm")
    pintar(y)


def camadas(dados, selo):
    q = []

    def linha(d, y, t, arq, tam, cor):
        d.text((70, y), t, font=caber(d, t, arq, tam, W - 140), fill=cor, anchor="lt")

    def q1(im, d):
        m = re.match(r"\s*(\S+)\s+(\d+)\s*[×xX]\s*(\d+)\s+(\S+)", dados["placar"])

        def p(y):
            linha(d, y, dados["titulo1"], SORA, 96, BRANCO); linha(d, y + 108, dados["titulo2"], SORA, 96, AMBAR)
            if m:
                fn, x = fonte(SORA, 210), 66
                for t, cor in ((m[2], BRANCO), ("×", PRATA), (m[3], PRATA)):
                    f = fonte(SORA, 120) if t == "×" else fn
                    d.text((x, y + 440), t, font=f, fill=cor, anchor="ls"); x += d.textlength(t, font=f) + 34
                x2 = 66 + d.textlength(m[2], font=fn) + d.textlength("×", font=fonte(SORA, 120)) + 68
                d.text((74, y + 470), m[1], font=fonte(inter("Bold"), 46), fill=BRANCO, anchor="lt")
                d.text((x2 + 8, y + 470), m[4], font=fonte(inter("Bold"), 46), fill=PRATA, anchor="lt")
            else:
                linha(d, y + 280, dados["placar"], SORA, 130, BRANCO)
            linha(d, y + 540, dados["data"], inter("SemiBold"), 44, PRATA)
        bloco(im, d, selo, "RESULTADO", 590, p)

    def q2(im, d):
        ls, ex = dados["destaque_linhas"], dados.get("destaque_extra", [])

        def p(y):
            linha(d, y, dados["destaque"], SORA, 104, BRANCO); y += 142
            for t in ls:
                linha(d, y, t, inter("SemiBold"), 58, BRANCO); y += 78
            y += 26
            for t in ex:
                linha(d, y, t, SORA, 54, AMBAR); y += 72
        bloco(im, d, selo, "QUEM DECIDIU", 142 + 78 * len(ls) + 26 + 72 * len(ex), p)

    def q3(im, d):
        def p(y):
            for t in dados["virada"]:
                linha(d, y, t, SORA, 68, BRANCO); y += 92
        bloco(im, d, selo, "COMO O JOGO VIROU", 92 * len(dados["virada"]), p)

    def q4(im, d):
        def linha_tab(y, pos, t, r, cor, cor_pos):
            f = fonte(SORA, 54)
            d.text((96, y), pos, font=f, fill=cor_pos, anchor="lm"); d.text((230, y), t, font=caber(d, t, SORA, 54, 560), fill=cor, anchor="lm")
            d.text((W - 96, y), r, font=f, fill=cor, anchor="rm")

        def p(y):
            y += 40
            for pos, t, r in dados["top3"]:
                linha_tab(y, pos, t, r, BRANCO, PRATA); y += 92
            if dados.get("top3_nota"):
                d.text((96, y - 34), dados["top3_nota"], font=fonte(inter("Regular"), 30), fill=PRATA, anchor="lt")
            y += 36
            d.rounded_rectangle([70, y - 54, W - 70, y + 54], 24, fill=AMBAR); linha_tab(y, *dados["magic"], AZUL, AZUL)
            y += 76
            for t in (dados.get("magic_nota"), dados["fonte_classificacao"]):
                if t:
                    d.text((96, y), t, font=fonte(inter("Regular"), 30), fill=PRATA, anchor="lt"); y += 42
        bloco(im, d, selo, "CLASSIFICAÇÃO DO LESTE", 40 + 92 * len(dados["top3"]) + 36 + 76 + 42 * (2 if dados.get("magic_nota") else 1), p)

    def q5(im, d):
        def p(y):
            linha(d, y, dados["proximo"], SORA, 100, BRANCO); y += 140
            for t in (dados["proximo_data"], dados["proximo_hora"]):
                linha(d, y, t, inter("SemiBold"), 50, BRANCO); y += 68
            if dados.get("preco"):
                linha(d, y + 18, dados["preco"], SORA, 50, AMBAR); y += 96
            y += 24
            d.rounded_rectangle([70, y, W - 70, y + 108], 30, fill=AMBAR)
            d.text((W / 2, y + 54), "Ingressos em ronamagic.com", font=fonte(SORA, 46), fill=AZUL, anchor="mm")
            d.text((70, y + 160), "WhatsApp +1 (407) 409-6253", font=fonte(inter("SemiBold"), 38), fill=PRATA, anchor="lm")
            s = Image.open(os.path.join(g.ARTE, "selo-authorized.png")).convert("RGBA")
            im.alpha_composite(s, (W - 70 - s.width, int(y + 160 - s.height / 2)))
        bloco(im, d, selo, "PRÓXIMO JOGO EM ORLANDO", 140 + 136 + (96 if dados.get("preco") else 0) + 24 + 190, p)

    return [g.camada(fn) for fn in (q1, q2, q3, q4, q5)]


def quadro(dados, L, i, u):
    nome, foco = dados["fotos"][i]
    x, y, z = ENQUADRE.get(nome, (foco, 0.5, 1.0))
    u = u if i % 2 == 0 else 1 - u                       # um quadro aproxima, o seguinte afasta
    f = g.recorte(g.foto(os.path.join(dados["fotos_dir"], nome)), x, y, z * (1.0 + 0.10 * u)).copy()
    g.por(f, L[i]); return f


def duracao_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def silencios(p):
    r = subprocess.run(["ffmpeg", "-i", p, "-af", "silencedetect=noise=-35dB:d=0.25", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(a + b) / 2 for a, b in zip(ini, fim)]


def calcular_cortes(dados, total_audio):
    if dados.get("cortes"):
        return [float(x) for x in dados["cortes"]]
    textos = dados["narracao_texto"]
    tam = [len(t) for t in textos]
    alvo, soma = [], 0
    for t in tam[:-1]:
        soma += t
        alvo.append(total_audio * soma / sum(tam))
    meios = silencios(dados["narracao"])
    cortes, ultimo = [], 0.0
    for a in alvo:
        cand = [m for m in meios if m > ultimo + 1.0 and abs(m - a) < 2.5]
        corte = min(cand, key=lambda m: abs(m - a)) if cand else a
        cortes.append(corte); ultimo = corte
    return cortes


def gerar(dados, out):
    os.makedirs(out, exist_ok=True)
    narr = dados.get("narracao"); L = camadas(dados, bool(narr))
    ims = [quadro(dados, L, i, 0.0 if i == 0 else .5) for i in range(5)]
    for i, im in enumerate(ims, 1):
        cv2.imwrite(os.path.join(out, f"quadro-{i}.jpg"), im, [1, 92])
    cv2.imwrite(os.path.join(out, "quadros.jpg"), np.hstack([cv2.resize(im, (378, 672), interpolation=cv2.INTER_AREA) for im in ims]), [1, 90])

    if narr:
        audio = duracao_audio(narr); cortes = calcular_cortes(dados, audio); total = audio + CAUDA
        marcas = [0.0] + cortes + [total]; dur = [round(b - a, 3) for a, b in zip(marcas, marcas[1:])]
    else:
        dur, total, cortes = DUR_MUDO, float(sum(DUR_MUDO)), []
        marcas = [float(sum(DUR_MUDO[:i])) for i in range(6)]
    with open(os.path.join(out, "cortes.txt"), "w") as fh:
        fh.write(f"cortes={cortes}\nduracoes={dur}\ntotal={total:.2f}\n")

    entrada_audio = ["-i", narr] if narr else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             *entrada_audio, *(["-af", "apad"] if narr else []), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{total:.2f}", "-movflags", "+faststart",
                             os.path.join(out, "resultado.mp4")], stdin=subprocess.PIPE)
    i = 0
    for n in range(int(total * FPS)):
        t = n / FPS
        while i < 4 and t >= marcas[i + 1]:
            i += 1
        proc.stdin.write(cv2.cvtColor(quadro(dados, L, i, (t - marcas[i]) / (marcas[i + 1] - marcas[i])), cv2.COLOR_BGR2RGB).tobytes())
    proc.stdin.close()
    if proc.wait():
        sys.exit("ERRO: o ffmpeg falhou")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    gerar(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
