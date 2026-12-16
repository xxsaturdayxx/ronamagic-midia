import subprocess, json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R="/home/claude/ronamagic-midia"
caps=[(1,"2026-10/novela/familia-silva-cap01.mp4")]+[(n,f"2026-11/novela/familia-silva-cap{n:02d}.mp4") for n in range(2,9)]+\
     [(n,f"2026-12/novela/familia-silva-cap{n:02d}.mp4") for n in (9,10)]+[(11,"2026-12/novela/familia-silva-cap11-animada.mp4")]+\
     [(n,f"2026-12/novela/familia-silva-cap{n:02d}.mp4") for n in (12,13,14)]
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
def run(a): subprocess.run(a,check=True)
fonte=lambda n,s: ImageFont.truetype(subprocess.check_output(["fc-match","-f","%{file}",n]).decode(),s)
# abertura
base=Image.open(f"{R}/2026-11/novela/familia-silva-base.jpg").convert("RGB")
w,h=base.size; s=max(1920/w,1080/h); bg=base.resize((int(w*s)+1,int(h*s)+1)).crop((0,0,1920,1080))
fundo=bg.filter(ImageFilter.GaussianBlur(18)); fundo=Image.blend(fundo,Image.new("RGB",fundo.size,(10,22,50)),0.55)
s2=1080/h*0.82; nit=base.resize((int(w*s2),int(h*s2))); fundo.paste(nit,(1920-nit.width-110,(1080-nit.height)//2))
d=ImageDraw.Draw(fundo); d.rectangle((0,0,1920,14),fill=(242,120,30))
d.text((110,330),"FAMÍLIA SILVA",font=fonte("Inter:extrabold",92),fill="white")
d.text((110,440),"EM ORLANDO",font=fonte("Inter:extrabold",92),fill="white")
d.text((114,580),"Capítulos 1 a 14, de uma vez",font=fonte("Inter:semibold",46),fill=(255,200,150))
d.text((114,660),"Imagens e voz geradas por IA",font=fonte("Inter",28),fill=(210,215,230))
fundo.save("abertura.png")
narr=sys.argv[1]; dn=dur(narr)+1.2
run(["ffmpeg","-y","-loglevel","error","-loop","1","-i","abertura.png","-i",narr,"-filter_complex",
     f"[0:v]scale=1920:1080,fps=30,format=yuv420p,fade=t=in:d=0.5,fade=t=out:st={dn-0.5}:d=0.5[v];[1:a]loudnorm=I=-16:TP=-1.5,aresample=48000,apad[a]",
     "-map","[v]","-map","[a]","-t",str(dn),"-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","192k","-ac","2","seg00.mp4"])
partes=["seg00.mp4"]; marcas=[]; t=dn
for n,f in caps:
    out=f"seg{n:02d}.mp4"
    run(["ffmpeg","-y","-loglevel","error","-i",f"{R}/{f}","-filter_complex",
         "[0:v]fps=30,split[a][b];[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,scale=1920:1080,eq=brightness=-0.18[bg];"
         "[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,format=yuv420p[v];[0:a]aresample=48000[a2]",
         "-map","[v]","-map","[a2]","-c:v","libx264","-preset","veryfast","-crf","20","-c:a","aac","-b:a","192k","-ac","2",out])
    marcas.append((t,n)); t+=dur(out); partes.append(out)
open("lista.txt","w").write("".join(f"file '{p}'\n" for p in partes))
run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","lista.txt","-c","copy","-movflags","+faststart","familia-silva-maratona-caps-01-14.mp4"])
json.dump(marcas,open("marcas.json","w")); print("total",t)
