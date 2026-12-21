# Baixa as fotos oficiais dos vereadores do SAPL (mesmas do site da Câmara),
# aplica o recorte de rosto cadastrado pela Câmara e gera /tmp/radar/fotos.json (data URIs 160x160)
import json,urllib.request,io,base64
from PIL import Image
parl={p["id"]:p for p in json.load(open('/tmp/radar/raw/parlamentar.json'))}
out={}
for pid,p in parl.items():
    u=(p["fotografia"] or "").replace("http://","https://")
    if not u: continue
    with urllib.request.urlopen(u,timeout=60) as r: im=Image.open(io.BytesIO(r.read())).convert("RGB")
    if p.get("cropping"): im=im.crop(tuple(map(int,p["cropping"].split(","))))
    im=im.resize((160,160),Image.LANCZOS); buf=io.BytesIO(); im.save(buf,"JPEG",quality=82)
    out[pid]="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
json.dump(out,open('/tmp/radar/fotos.json','w'))
