import json,collections,re,unicodedata,os
CID=json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"cidades",os.environ.get("CIDADE","horizonte")+".json"),encoding="utf-8"))
R=CID["raw"]+"/"
OUT=os.path.join(os.path.dirname(CID["raw"]),"data.json")
TP=CID.get("tipos",{"lei":[1,5,9],"pdl":[6],"hom":[7,11],"ped":[3,8]})
TS=CID.get("tipos_sessao",[1,2])
L=lambda n:json.load(open(R+n+".json"))
parl={p["id"]:p for p in L("parlamentar")}
autor={a["id"]:a for a in L("autor")}
partidos={p["id"]:p for p in L("partido")}
fil=L("filiacao"); mand=L("mandato_all"); legs={l["id"]:l for l in L("legislaturas")}
ses=L("sessoes_all"); pres=L("pres_all"); just=L("just_all")
mats=L("materias_all"); votos=L("votos_all"); regs={r["id"]:r for r in L("registros_all")}
tipos={t["id"]:t["descricao"] for t in L("tipos")}
tres={t["id"]:t["nome"] for t in L("tiporesultado")}
LEGS=CID.get("legs",[11,9,8])
def leg_of(d):
    for l in LEGS:
        if legs[l]["data_inicio"]<=d<=legs[l]["data_fim"]: return l
def norm(s): return unicodedata.normalize("NFD",s or "").encode("ascii","ignore").decode().lower()
# party: latest filiacao
def partido(pid, ate="9999"):
    fs=[f for f in fil if f["parlamentar"]==pid and f["data"]<=ate]
    if not fs: return ""
    f=max(fs,key=lambda f:f["data"]); p=partidos.get(f["partido"],{})
    return p.get("sigla") or p.get("nome","")
# autor->parlamentar
a2p={a["id"]:a["object_id"] for a in autor.values() if a.get("content_type")==CID.get("ct_parlamentar",27) or (a.get("autor_related") and a["object_id"] in parl and a["nome"]==parl[a["object_id"]]["nome_parlamentar"])}
# sessions with presence
sesd={s["id"]:s for s in ses}
pres_by=collections.defaultdict(set)
for x in pres+L("pod_all"): pres_by[x["sessao_plenaria"]].add(x["parlamentar"])
just_set={(j["sessao_plenaria"],j["parlamentar"]) for j in just}
# mandates per leg
mand_by=collections.defaultdict(list)
for m in mand:
    if m["legislatura"] in LEGS: mand_by[m["legislatura"]].append(m)
def in_mand(pid,leg,d):
    for m in mand_by[leg]:
        if m["parlamentar"]==pid:
            a=m["data_inicio_mandato"] or legs[leg]["data_inicio"]; b=m["data_fim_mandato"] or legs[leg]["data_fim"]
            if a<=d<=b: return True
    return False
# bairros
B=[("Buenos Aires",["buenos aires","buenos ayres"]),("Diadema",["diadema"]),("Catolé",["catole"]),("Zumbi",["zumbi"]),
("Mal Cozinhado",["mal cozinhado","malcozinhado"]),("Centro",["bairro centro","no centro","do centro"]),("Gameleira",["gameleira i","gameleira ii","bairro gameleira","gameleira,","gameleira."]),
("Gameleira do Sul",["gameleira do sul"]),("Planalto Horizonte",["planalto horizonte"]),("Cajueiro da Malhada",["cajueiro da malhada"]),("Mangueiral",["mangueiral","mangueral"]),
("Cachoeira",["cachoeira","cahoeira"]),("Lagoinha",["lagoinha"]),("Planalto da Galileia",["galileia"]),("Catu",["catu"]),("Dourado",["dourado"]),("Alto Alegre",["alto alegre"]),
("Vertente",["vertente"]),("Alto da Estrela",["alto da estrela","alto estrela","alto do estrela"]),("Pica-Pau",["pica pau","pica-pau","picapau"]),
("Canavieira dos Pinheiros",["canavieira dos pinheiros","canavieiras dos pinheiros"]),("Canavieira dos Muniz",["canavieira do muniz","canavieira dos muniz"]),
("Distrito Industrial",["distrito industrial"]),("Carnaubal",["carnaubal"]),("Córrego das Quintas",["corrego das quintas"]),("Queimadas",["queimadas"]),("Coqueiros",["coqueiros"]),
("Jordão",["jordao"]),("Croatá",["croata"]),("Área Verde",["area verde"]),("Nova Timbaúba",["timbauba"]),("Tanques",["tanques","tamques"]),("Malhada",["malhada"]),
("Alto da Boa Vista",["alto da boa vista"]),("Mundo Novo",["mundo novo"]),("Aningas",["aningas"]),("São José",["sao jose"]),("Bicudo",["bicudo"]),
("Vila Nascimento",["vila nascimento"]),("Vila Nova",["vila nova"]),("Jenipapeiro",["jenipapeiro"]),("Olho D'Água",["olho d'agua","olho dagua","olho d agua"])]
CEP={"Alto da Estrela","Buenos Aires","Cachoeira","Cajueiro da Malhada","Catolé","Catu","Centro","Diadema","Distrito Industrial","Gameleira","Jenipapeiro","Lagoinha","Mal Cozinhado","Mangueiral","Olho D'Água","Planalto Horizonte","São José","Tanques","Vertente","Zumbi"}
AMB={"Queimadas","Coqueiros","Tanques","Malhada","Vila Nova","São José","Mundo Novo","Área Verde","Alto Alegre","Croatá","Bicudo","Vertente","Centro","Catu","Dourado","Cachoeira","Lagoinha","Planalto da Galileia"}
if "bairros" in CID:
    B=[(b[0],b[1]) for b in CID["bairros"]]; CEP=set(CID.get("cep",[])); AMB=set(CID.get("amb",[]))
def bairros_de(t):
    n=" "+norm(t)+" "; out=[]
    for name,al in B:
        for a in al:
            pat=r"(?<![a-z])"+re.escape(a)+r"(?![a-z])"
            if name in AMB: pat=r"(bairro|bairros|localidade|distrito|comunidade|sitio|loteamento|regiao|conjunto)[^.;]{0,25}?"+pat
            if re.search(pat,n):
                if name=="Malhada" and "cajueiro da malhada" in n: continue
                if name=="Gameleira" and "gameleira do sul" in n and not re.search(r"gameleira i|bairro gameleira[ ,.]",n): continue
                out.append(name); break
    return out
def classe(m):
    t=m["tipo"]; e=norm(m["ementa"])
    if t in TP["lei"]:
        if re.search(r"denomina|utilidade publica",e): return "homenagem"
        return "lei"
    if t in TP["pdl"]:
        if re.search(r"cidadao|titulo|comenda|medalha|honra|denomina|merito",e): return "homenagem"
        return "outro"
    if t in TP["hom"]: return "homenagem"
    if t in TP["ped"]:
        if re.search(r"aplauso|congratula|parabeniza|pesar|homenage",e): return "homenagem"
        return "pedido"
    return "outro"
RUA=re.compile(r"\b(rua|avenida|av\.|travessa|estrada|rodovia)\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][^,;.()]{2,40}?)(?=,| no | na | localizad| bairro| neste| do bairro| e |\.|;|$)",re.I)
M=[];
for m in mats:
    d=m["data_apresentacao"] or f"{m['ano']}-01-01"; lg=leg_of(d)
    if not lg: continue
    ps=sorted({a2p[a] for a in m["autores"] if a in a2p})
    ex=[autor[a]["nome"] for a in m["autores"] if a in autor and a not in a2p]
    e=(m["ementa"] or "").strip()
    ruas=sorted({norm(r[0])+" "+norm(r[1]).strip() for r in RUA.findall(e)}) if m["tipo"] in TP["ped"] else []
    M.append({"id":m["id"],"t":tipos.get(m["tipo"],""),"n":m["numero"],"a":m["ano"],"d":d,"l":lg,"c":classe(m),"p":ps,"x":ex,"e":e[:400],"b":bairros_de(e) if m["tipo"] in TP["ped"] else [],"r":ruas})
# votes
V=collections.defaultdict(lambda:collections.Counter()); VY=collections.defaultdict(lambda:collections.Counter()); NAO=[]
mat_by={m["id"]:m for m in mats}
for v in votos:
    d=(v["data_hora"] or "")[:10]; lg=leg_of(d)
    if not lg: continue
    V[(lg,v["parlamentar"])][v["voto"]]+=1
    VY[(lg,v["parlamentar"],d[:4])][v["voto"]]+=1
    if v["voto"]=="Não":
        r=regs.get(v["votacao"],{}); mm=mat_by.get(r.get("materia"),{})
        NAO.append({"p":v["parlamentar"],"l":lg,"d":d,"m":mm.get("id"),"tt":f'{tipos.get(mm.get("tipo"),"")} nº {mm.get("numero")}/{mm.get("ano")}' if mm else "","e":(mm.get("ementa") or "")[:250],"res":tres.get(r.get("tipo_resultado_votacao"),"")})
# per vereador per leg
VER=[]; SESS={}; SESSY={}
for lg in LEGS:
    ss=[s for s in ses if s["legislatura"]==lg and s["tipo"] in TS and pres_by.get(s["id"])]
    SESS[lg]=len(ss)
    SESSY[lg]=dict(collections.Counter(x["data_inicio"][:4] for x in ss))
    pids={m["parlamentar"] for m in mand_by[lg]}
    for pid in pids:
        if pid not in parl: continue
        el0=sorted([s for s in ss if in_mand(pid,lg,s["data_inicio"])],key=lambda s:(s["data_inicio"],s["id"]))
        # runs of >=4 consecutive absences = licenca/afastamento, not counted
        el=[];run=[];lic=0
        for s in el0+[None]:
            if s is not None and pid not in pres_by[s["id"]]: run.append(s); continue
            if len(run)>=4: lic+=len(run)
            else: el+=run
            run=[]
            if s is not None: el.append(s)
        pr=sum(1 for s in el if pid in pres_by[s["id"]])
        jf=sum(1 for s in el if pid not in pres_by[s["id"]] and (s["id"],pid) in just_set)
        mm=[x for x in M if x["l"]==lg and pid in x["p"]]
        c=collections.Counter(x["c"] for x in mm)
        mds=[m for m in mand_by[lg] if m["parlamentar"]==pid]
        vc=V[(lg,pid)]
        anos={}
        for y in sorted({x["data_inicio"][:4] for x in el0}|{k[2] for k in VY if k[0]==lg and k[1]==pid}):
            ey=[x for x in el if x["data_inicio"][:4]==y]; py=sum(1 for x in ey if pid in pres_by[x["id"]])
            jy=sum(1 for x in ey if pid not in pres_by[x["id"]] and (x["id"],pid) in just_set)
            vy=VY[(lg,pid,y)]
            anos[y]={"sessoes":len(ey),"presencas":py,"faltas":len(ey)-py,"justificadas":jy,"sim":vy["Sim"],"nao":vy["Não"],"abst":vy["Abstenção"],"naovotou":vy["Não Votou"]}
        p=parl[pid]
        VER.append({"id":pid,"l":lg,"nome":p["nome_parlamentar"],"completo":p["nome_completo"],"sexo":p["sexo"],
          "foto":(p["fotografia"] or "").replace("http://","https://"),"partido":partido(pid,legs[lg]["data_fim"]),
          "votos_eleicao":max((m["votos_recebidos"] or 0) for m in mds),"titular":any(m["titular"] for m in mds),
          "inicio":min((m["data_inicio_mandato"] or legs[lg]["data_inicio"]) for m in mds),"fim":max((m["data_fim_mandato"] or legs[lg]["data_fim"]) for m in mds),
          "obs":" ".join(m["observacao"] for m in mds if m["observacao"])[:300],
          "sessoes":len(el),"licenca":lic,"presencas":pr,"faltas":len(el)-pr,"justificadas":jf,
          "leis":c["lei"],"pedidos":c["pedido"],"homenagens":c["homenagem"],"outros":c["outro"],
          "bairro_pedidos":sum(1 for x in mm if x["b"]),
          "sim":vc["Sim"],"nao":vc["Não"],"abst":vc["Abstenção"],"naovotou":vc["Não Votou"],"ativo":p["ativo"] and lg==LEGS[0],"anos":anos})
# ---- sessoes detalhadas
tses={t["id"]:t["nome"] for t in L("tiposessao")}
vot_by=collections.defaultdict(dict)
VC={"Sim":"S","Não":"N","Abstenção":"A","Não Votou":"X"}
for v in votos: vot_by[v["votacao"]][v["parlamentar"]]=VC.get(v["voto"],"X")
reg_by_ordem={r["ordem"]:r for r in regs.values() if r.get("ordem")}
reg_by_exp={r["expediente"]:r for r in regs.values() if r.get("expediente")}
SES=[];MRES={}
items=[(x,"Ordem do Dia",reg_by_ordem) for x in L("ordemdia")]+[(x,"Expediente",reg_by_exp) for x in L("expmat")]
it_by=collections.defaultdict(list)
for x,fase,rb in items: it_by[x["sessao_plenaria"]].append((x,fase,rb.get(x["id"])))
for s0 in sorted(ses,key=lambda s:(s["data_inicio"],s["id"])):
    lg=s0["legislatura"]
    if lg not in LEGS: continue
    its=[]
    for x,fase,r in sorted(it_by[s0["id"]],key=lambda t:(t[1]!="Expediente",t[0]["numero_ordem"] or 0)):
        mm=mat_by.get(x["materia"],{})
        res=((tres.get(r["tipo_resultado_votacao"]) if r else "") or x["resultado"] or "").replace("Matéria Lida","Matéria lida")
        it={"m":x["materia"],"f":fase[0],"t":f'{tipos.get(mm.get("tipo"),"")} nº {mm.get("numero")}/{mm.get("ano")}',"e":(mm.get("ementa") or x["observacao"] or "")[:220],"r":res}
        if r:
            it["c"]=[r["numero_votos_sim"],r["numero_votos_nao"],r["numero_abstencoes"]]
            vb=vot_by.get(r["id"]); 
            if vb: it["v"]={str(k):v for k,v in vb.items()}
        if res and x["materia"]: MRES[x["materia"]]=res
        its.append(it)
    SES.append({"id":s0["id"],"d":s0["data_inicio"],"n":s0["numero"],"tp":tses.get(s0["tipo"],""),"l":lg,"pr":sorted(pres_by.get(s0["id"],[])),
      "vid":s0.get("url_video") or "","ata":(s0.get("upload_ata") or "").replace("http://","https://"),"it":its})
for x in M: x["res"]=MRES.get(x["id"],"")
LG={l:{"nome":legs[l]["__str__"].replace("(Atual)","").strip(),"ini":legs[l]["data_inicio"],"fim":legs[l]["data_fim"],"sessoes":SESS[l],"anos":SESSY[l]} for l in LEGS}
last=max(s["data_inicio"] for s in ses)
import datetime
out={"gerado":datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%Y-%m-%dT%H:%M"),"ultima_sessao":last,"legs":LG,"vereadores":VER,"materias":M,"nao":NAO,"cep":sorted(CEP),"sessoes":SES,"bairros":[b for b,_ in B]}
json.dump(out,open(OUT,"w"),ensure_ascii=False,separators=(",",":"))
import os; print(os.path.getsize(OUT))
for v in sorted([v for v in VER if v["l"]==LEGS[0]],key=lambda v:-v["faltas"]): print(v["nome"],v["partido"],v["sessoes"],v["faltas"],v["leis"],v["pedidos"],v["homenagens"],v["bairro_pedidos"],v["sim"],v["nao"],v["naovotou"],v["ativo"])
print(LG); print("autores ext", collections.Counter(n for x in M for n in x["x"]).most_common(5))
print("sem autor parl", sum(1 for x in M if not x["p"]))
print("classes", collections.Counter((x["l"],x["c"]) for x in M))
print("bairro", sum(1 for x in M if x["b"]), "ruas rep", sum(1 for k,v in collections.Counter(r for x in M for r in x["r"]).items() if v>1))
print("nao",len(NAO))
