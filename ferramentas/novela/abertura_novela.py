"""Abertura com movimento e a pergunta do capítulo (Família Silva em Orlando).

Roda DEPOIS do montar_novela.py, sobre o mp4 pronto:
  python3 ferramentas/novela/abertura_novela.py capitulo.json capitulo-pronto.mp4 saida.mp4
      [--assinatura "Siga @ronatriptours para não perder"]   troca a linha do cartão final (versão da Ronatrip)
      [--fim 38.9] [--fala-ate 36.95]                        corta o capítulo e silencia a fala a partir desses segundos
Sai o mp4 e uma folha de conferência com o mesmo nome e final "-quadros.jpg".

O que muda:
- a tela 1 (de 0 até o "inicio" da tela 2) é refeita com a própria imagem dela: sem fade preto, começando perto
  de um rosto, passando para outro rosto e abrindo para a cena inteira. Não gasta crédito;
- a pergunta do capítulo fica na tela desde o primeiro quadro, em faixas; depois volta a legenda normal;
- da tela 2 em diante o vídeo passa igual, com o mesmo áudio.

capitulo.json é o mesmo do montar_novela.py, com um bloco a mais:
  "abertura": {
    "pergunta": ["Bebê paga ingresso", "na NBA?"],   1 a 3 linhas de até 22 letras; a última sai em âmbar
    "foco": [[0.43, 0.45], [0.78, 0.42]],             rosto de quem fala ou reage (x, y de 0 a 1 na imagem); o 2º é opcional.
                                                      Para abrir com o rosto de outra tela: ["../telas/02.jpg", 0.5, 0.42].
                                                      Um número a mais no fim é o zoom inicial (padrão 1,95): use 1,2 a 1,4
                                                      quando o rosto já é grande na imagem, para não cortar a testa
    "segundos": 3.3                                    opcional: quanto tempo a pergunta fica
  }
A pergunta é a que o turista faria e que o capítulo responde. Nada de preço nem data nela.
"""
import argparse, json, os, re, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
AMBAR, AZUL, CINZA, PRETO = (244, 165, 34), (24, 34, 72), (201, 202, 205), (17, 17, 17)
AQUI = os.path.dirname(os.path.abspath(__file__))
PASTAS_FONTE = [os.environ.get("NOVELA_FONTES", ""), "/usr/share/fonts/opentype/inter/"]
Y_ROSTO = 0.36          # altura em que o rosto em foco fica no quadro
BASE_FAIXAS = 1440      # onde termina a última faixa da pergunta (acima dos botões das redes)


def fonte(nome, s):
    for p in PASTAS_FONTE:
        if p and os.path.exists(os.path.join(p, nome)):
            return ImageFont.truetype(os.path.join(p, nome), s)
    sys.exit(f"Fonte {nome} não encontrada: apt install fonts-inter, ou defina NOVELA_FONTES.")


def gradiente():
    g = np.zeros((H, W, 4), np.uint8)
    g[..., :3] = AZUL
    y = np.arange(H)
    g[..., 3] = (np.maximum(np.clip(1 - y / 360, 0, 1) * 0.70, np.clip((y - 1150) / 600, 0, 1)) * 255)[:, None]
    return Image.fromarray(g, "RGBA")


def quebra(d, texto, ft, max_w):
    linhas, atual = [], ""
    for p in texto.split():
        teste = (atual + " " + p).strip()
        if d.textlength(teste, font=ft) > max_w and atual:
            linhas.append(atual); atual = p
        else:
            atual = teste
    return linhas + [atual]


def base(cap):
    """Barra, selo de IA, marca e nome da série: igual ao resto do capítulo."""
    im = gradiente()
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 16], fill=AMBAR)
    selo, fs = "Imagens e voz geradas por IA", fonte("Inter-Regular.otf", 22)
    lw = d.textlength(selo, font=fs)
    d.rounded_rectangle([W - 40 - lw - 28, 40, W - 40, 78], 19, fill=(20, 22, 34, 200))
    d.text((W - 54, 59), selo, font=fs, fill=(225, 226, 230), anchor="rm")
    im.alpha_composite(Image.open(os.path.join(AQUI, "assets", "logo-ronamagic.png")).convert("RGBA"), (75, 150))
    d.text((80, 241), f"FAMÍLIA SILVA EM ORLANDO · CAP. {cap}", font=fonte("Inter-SemiBold.otf", 28), fill=CINZA, anchor="lm")
    return im


def com_pergunta(cap, linhas):
    im = base(cap)
    d = ImageDraw.Draw(im)
    tam = 84
    while tam > 56 and max(d.textlength(l, font=fonte("InterDisplay-ExtraBold.otf", tam)) for l in linhas) > 800:
        tam -= 2
    ft, alt = fonte("InterDisplay-ExtraBold.otf", tam), int(tam * 1.42)
    y = BASE_FAIXAS - len(linhas) * (alt + 8)
    for i, l in enumerate(linhas):
        ultima = i == len(linhas) - 1 and len(linhas) > 1
        w = d.textlength(l, font=ft)
        d.rounded_rectangle([70, y, 70 + w + 68, y + alt], 24, fill=AMBAR if ultima else (255, 255, 255))
        d.text((104, y + alt / 2), l, font=ft, fill=PRETO, anchor="lm")
        y += alt + 8
    return im


def com_legenda(cap, legenda):
    im = base(cap)
    if legenda:
        d = ImageDraw.Draw(im)
        ft = fonte("InterDisplay-ExtraBold.otf", 56)
        linhas = quebra(d, legenda, ft, 880)
        larg = max(d.textlength(l, font=ft) for l in linhas) + 80
        d.rounded_rectangle([80, 1325, 80 + larg, 1325 + len(linhas) * 62 + 62], 34, fill=(255, 255, 255))
        for i, l in enumerate(linhas):
            d.text((120, 1356 + i * 62), l, font=ft, fill=PRETO, anchor="la")
    return im


class Camada:
    """Camada RGBA pronta para somar em quadro uint8 (rápido)."""
    def __init__(self, im):
        a = np.asarray(im.convert("RGBA")).astype(np.uint16)
        alfa = a[..., 3:4]
        self.cor = ((a[..., :3] * alfa + 127) // 255).astype(np.uint8)
        self.inv = np.repeat((255 - alfa).astype(np.uint8), 3, axis=2)

    def sobre(self, q):
        return cv2.add(cv2.multiply(q, self.inv, scale=1 / 255), self.cor)


class Plano:
    """Um enquadramento da imagem: foco, zoom do começo ao fim e duração."""
    def __init__(self, img, foco, z0, z1, n):
        self.n, self.z0, self.z1, self.foco = n, z0, z1, foco
        larg = int(W * max(z0, z1))
        e = larg / img.shape[1]
        g = cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_LANCZOS4)
        if e > 1.2:  # imagem ampliada: devolve um pouco de nitidez
            g = cv2.addWeighted(g, 1.55, cv2.GaussianBlur(g, (0, 0), 2.2), -0.55, 0)
        self.g, self.larg = g, larg

    def quadro(self, i):
        t = i / max(1, self.n - 1)
        estalo = 1 - (1 - min(1, t * self.n / 12)) ** 3     # 0,4 s de movimento rápido
        k = 0.62 * estalo + 0.38 * t                         # e o resto devagar
        z = self.z0 + (self.z1 - self.z0) * k
        s = W * z / self.larg
        gh, gw = self.g.shape[:2]
        fx, fy = self.foco[0] * gw * s, self.foco[1] * gh * s
        tx = min(0, max(W - gw * s, W / 2 - fx))
        ty = min(0, max(H - gh * s, H * Y_ROSTO - fy))
        return cv2.warpAffine(self.g, np.float32([[s, 0, tx], [0, s, ty]]), (W, H),
                              flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def primeira_pausa(mp4):
    """Fim da primeira pausa da fala entre 1,2 e 3 s: é onde a cena abre."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-t", "4", "-i", mp4, "-af", "silencedetect=noise=-38dB:d=0.12",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    for v in re.findall(r"silence_end: ([\d.]+)", r):
        if 1.2 <= float(v) <= 3.0:
            return float(v)
    return 2.0


def montar(cfg, pasta, mp4, saida, assinatura=None, fim=None, fala_ate=None):
    telas, ab = cfg["telas"], cfg["abertura"]
    t2 = telas[1]["inicio"]
    n1 = int(round(t2 * FPS))
    seg = ab.get("segundos", 3.3)
    if t2 - seg < 1.2:
        seg = t2                                             # tela curta: a pergunta fica até o fim dela
    nq = int(round(seg * FPS))
    def abre(nome):
        im = cv2.imread(os.path.join(pasta, nome))
        if im is None:
            sys.exit(f"Imagem não encontrada: {nome}")
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)

    img = abre(telas[0]["imagem"])
    focos = []                                               # (ponto, imagem, é da tela 1?, zoom)
    for k, p in enumerate(ab.get("foco") or [[0.5, 0.42]]):
        outra = isinstance(p[0], str)
        n = p[1:] if outra else p
        focos.append((n[:2], abre(p[0]) if outra else img, not outra, n[2] if len(n) > 2 else (1.95, 1.85)[min(k, 1)]))
    pausa = min(primeira_pausa(mp4), t2 - 1.0)
    planos = []
    if len(focos) > 1:
        a = int(round(pausa * 0.52 * FPS)); b = int(round(pausa * FPS))
        for f, n in zip(focos, (a, b - a)):
            planos.append(Plano(f[1], f[0], f[3], max(1.02, f[3] * 0.89), n))
    else:
        b = int(round(pausa * FPS))
        planos.append(Plano(focos[0][1], focos[0][0], focos[0][3], max(1.02, focos[0][3] * 0.84), b))
    cx = float(np.mean([f[0][0] for f in focos if f[2]] or [0.5]))
    planos += [Plano(img, [cx, 0.42], 1.24, 1.03, n1 - b)]
    cp, cl = Camada(com_pergunta(cfg["capitulo"], ab["pergunta"])), Camada(com_legenda(cfg["capitulo"], telas[0].get("legenda")))

    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                               capture_output=True, text=True).stdout)
    total = min(fim or dur, dur)
    nt = int(round(total * FPS))
    nf = int(round(cfg.get("final_inicio", 1e9) * FPS))
    remendo = None
    if assinatura:
        d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        nl = len(quebra(d0, cfg["legenda_final"], fonte("InterDisplay-ExtraBold.otf", 56), 880))
        yc = 1255 + nl * 62 + 62 + 50                        # linha "Siga @…" do montar_novela.py
        fa = fonte("Inter-SemiBold.otf", 34)
        lw = d0.textlength(assinatura, font=fa)
        larg = max(lw + 56, 640)
        p = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(p)
        d.rounded_rectangle([60, yc - 36, 60 + larg, yc + 36], 36, fill=AZUL + (255,), outline=AMBAR + (255,), width=3)
        d.text((88, yc), assinatura, font=fa, fill=(255, 255, 255), anchor="lm")
        remendo = Camada(p)

    enc = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", mp4, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19", "-preset", "medium",
           "-pix_fmt", "yuv420p"]
    if fala_ate or total < dur:
        corte = min(fala_ate or total, total)
        enc += ["-af", f"atrim=0:{total},afade=t=out:st={max(0, corte - 0.12)}:d=0.12", "-c:a", "aac", "-b:a", "192k"]
    else:
        enc += ["-c:a", "copy"]
    enc += ["-t", f"{total:.3f}", "-movflags", "+faststart", saida]
    pe = subprocess.Popen(enc, stdin=subprocess.PIPE)
    guarda = {}
    cortes = [sum(p.n for p in planos[:k]) for k in range(len(planos))]
    marcos = sorted({0, *[c + 12 for c in cortes], min(nq - 2, n1 - 2), min(nq + 6, n1 - 1), n1 + 10, min(nf + 30, nt - 20)})

    def grava(i, q):
        if i in marcos:
            guarda[i] = cv2.resize(q, (270, 480), interpolation=cv2.INTER_AREA)
        pe.stdin.write(q.tobytes())

    i = 0
    for pl in planos:
        for k in range(pl.n):
            grava(i, (cp if i < nq else cl).sobre(pl.quadro(k)))
            i += 1
    pd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", mp4, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    j = 0
    while j < nt:
        bruto = pd.stdout.read(W * H * 3)
        if len(bruto) < W * H * 3:
            break
        if j >= n1:
            q = np.frombuffer(bruto, np.uint8).reshape(H, W, 3)
            if remendo is not None and j >= nf:
                r = remendo.sobre(q)
                escuro = min(1.0, max(0.0, (dur - j / FPS) / 0.5))   # acompanha o fade final do capítulo
                if escuro < 1:
                    m = remendo.inv < 255
                    r = np.where(m, (r * escuro).astype(np.uint8), r)
                q = r
            grava(j, q)
        j += 1
    pd.kill()
    pe.stdin.close()
    if pe.wait():
        sys.exit("ffmpeg falhou ao gravar o vídeo.")
    folha = np.hstack([cv2.copyMakeBorder(guarda[k], 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(30, 34, 44)) for k in sorted(guarda)])
    cv2.imwrite(os.path.splitext(saida)[0] + "-quadros.jpg", cv2.cvtColor(folha, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{saida}: {total:.2f} s; pergunta até {seg:.1f} s; cena abre em {b / FPS:.2f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("capitulo"); ap.add_argument("mp4"); ap.add_argument("saida")
    ap.add_argument("--assinatura"); ap.add_argument("--fim", type=float)
    ap.add_argument("--fala-ate", type=float)
    a = ap.parse_args()
    c = json.load(open(a.capitulo, encoding="utf-8"))
    if not c.get("abertura", {}).get("pergunta"):
        sys.exit('Falta o bloco "abertura" com a "pergunta" no capitulo.json (veja o começo deste arquivo).')
    montar(c, os.path.dirname(os.path.abspath(a.capitulo)), a.mp4, a.saida, a.assinatura, a.fim, a.fala_ate)
