import json, urllib.request
B="https://sapl.horizonte.ce.leg.br/api/"
def g(p):
    for i in range(4):
        try:
            with urllib.request.urlopen(B+p, timeout=120) as r: return json.load(r)
        except Exception as e: err=e
    raise err
def allp(p, name):
    out=[];page=1;sep='&' if '?' in p else '?'
    while True:
        d=g(f"{p}{sep}page={page}&page_size=100"); out+=d["results"]
        if not d["pagination"].get("next_page"): break
        page+=1
    json.dump(out,open(f"/tmp/radar/raw/{name}.json","w"),ensure_ascii=False)
    print(name,len(out),flush=True)
allp("parlamentares/mandato/","mandato_all")
allp("parlamentares/legislatura/","legislaturas")
allp("sessao/sessaoplenaria/","sessoes_all")
allp("sessao/sessaoplenariapresenca/","pres_all")
allp("sessao/justificativaausencia/","just_all")
allp("materia/materialegislativa/","materias_all")
allp("sessao/votoparlamentar/","votos_all")
allp("sessao/registrovotacao/","registros_all")
allp("sessao/tiporesultadovotacao/","tiporesultado")
