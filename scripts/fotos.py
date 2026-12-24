# Baixa as fotos oficiais dos vereadores do SAPL (mesmas do site da Câmara),
# aplica o recorte de rosto cadastrado pela Câmara e grava <dados>/fotos.json (data URIs 160x160).
#     CIDADE=eusebio python3 scripts/fotos.py   (padrão: horizonte)
import json,os,urllib.request,io,base64
from PIL import Image
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CID=json.load(open(os.path.join(RAIZ,"cidades",os.environ.get("CIDADE","horizonte")+".json"),encoding="utf-8"))
parl={p["id"]:p for p in json.load(open(CID["raw"]+"/parlamentar.json"))}
out={}
for pid,p in parl.items():
    u=(p["fotografia"] or "").replace("http://","https://")
    if not u: continue
    try:
        with urllib.request.urlopen(u,timeout=60) as r: im=Image.open(io.BytesIO(r.read())).convert("RGB")
    except Exception as e:
        print("sem foto",pid,p["nome_parlamentar"],e); continue
    if p.get("cropping"): im=im.crop(tuple(map(int,p["cropping"].split(","))))
    im=im.resize((160,160),Image.LANCZOS); buf=io.BytesIO(); im.save(buf,"JPEG",quality=82)
    out[pid]="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
json.dump(out,open(os.path.join(RAIZ,CID.get("dados","data"),"fotos.json"),"w"))
print(len(out),"fotos")
