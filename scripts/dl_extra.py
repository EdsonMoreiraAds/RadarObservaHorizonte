# Baixa ordem do dia, expediente e tipos de sessão do SAPL (complementa dl3.py)
import json, urllib.request
B="https://sapl.horizonte.ce.leg.br/api/"
def allp(p,name,keep):
    out=[];page=1;sep='&' if '?' in p else '?'
    while True:
        with urllib.request.urlopen(f"{B}{p}{sep}page={page}&page_size=100",timeout=120) as r: d=json.load(r)
        out+=[{k:x.get(k) for k in keep} for x in d["results"]]
        if not d["pagination"].get("next_page"): break
        page+=1
    json.dump(out,open(f"/tmp/radar/raw/{name}.json","w"),ensure_ascii=False)
k=["id","sessao_plenaria","materia","numero_ordem","resultado","tipo_votacao","observacao"]
allp("sessao/ordemdia/","ordemdia",k)
allp("sessao/expedientemateria/","expmat",k)
allp("sessao/tiposessaoplenaria/","tiposessao",["id","nome"])
allp("sessao/presencaordemdia/","pod_all",["sessao_plenaria","parlamentar"])
