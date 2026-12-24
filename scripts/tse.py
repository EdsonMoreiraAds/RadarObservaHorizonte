"""Dados do TSE da eleição municipal de 2024 em Horizonte (CE).

Baixa os dados abertos do TSE (cdn.tse.jus.br): candidaturas, dados
complementares (situação do registro, cassação, diploma), bens declarados e
votação. Fica com os candidatos a prefeito e vice e com os vereadores que
passaram pela Câmara no mandato 2025-2028 (pelo nome completo do SAPL), e grava
data/tse.json. O atualizar.py embute esse arquivo no index.html.

    python3 scripts/tse.py

Não sai CPF, e-mail, título de eleitor nem a descrição dos bens (pode ter
endereço): só o tipo e o valor de cada bem.
"""
import csv, collections, io, json, os, unicodedata, urllib.request, zipfile, datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
B = "https://cdn.tse.jus.br/estatistica/sead/odsele/"
WORK = "/tmp/radar/tse"
CID = json.load(open(os.path.join(RAIZ, "cidades", os.environ.get("CIDADE", "horizonte") + ".json"), encoding="utf-8"))
UE = CID.get("tse_ue", "HORIZONTE")
ARQ = {"cand": "consulta_cand/consulta_cand_2024.zip",
       "comp": "consulta_cand_complementar/consulta_cand_complementar_2024.zip",
       "bens": "bem_candidato/bem_candidato_2024.zip",
       "voto": "votacao_candidato_munzona/votacao_candidato_munzona_2024.zip"}
FOTOS = "https://cdn.tse.jus.br/estatistica/sead/eleicoes/eleicoes2024/fotos/foto_cand2024_CE_div.zip"


def foto(sq):
    """Foto oficial do registro (recorte quadrado do rosto, 160x160, data URI). O zip tem ~380 MB."""
    import base64
    from PIL import Image
    z = os.path.join(WORK, "foto_cand2024_CE_div.zip")
    if not os.path.exists(z):
        urllib.request.urlretrieve(FOTOS, z)
    with zipfile.ZipFile(z) as zf:
        try:
            im = Image.open(io.BytesIO(zf.read(f"FCE{sq}_div.jpg"))).convert("RGB")
        except KeyError:
            return ""
    w, h = im.size
    im = im.crop((0, int(h * 0.04), w, int(h * 0.04) + w)).resize((160, 160), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def tit(s):
    return " ".join(w.lower() if w.lower() in ("da", "das", "de", "do", "dos", "e") else w for w in (s or "").title().split())


def norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().upper()
    return " ".join(s.replace(".", " ").split())


def linhas(chave):
    os.makedirs(WORK, exist_ok=True)
    z = os.path.join(WORK, os.path.basename(ARQ[chave]))
    if not os.path.exists(z):
        urllib.request.urlretrieve(B + ARQ[chave], z)
    with zipfile.ZipFile(z) as zf:
        nome = [n for n in zf.namelist() if n.endswith("_CE.csv")][0]
        with zf.open(nome) as f:
            yield from csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=";")


def main():
    data = json.load(open(os.path.join(os.path.dirname(CID["raw"]), "data.json")))
    sapl = {norm(v["completo"]): v for v in data["vereadores"] if v["l"] == CID.get("legs", [11])[0]}
    cand = {x["SQ_CANDIDATO"]: x for x in linhas("cand") if x["NM_UE"] == UE}
    comp = {x["SQ_CANDIDATO"]: x for x in linhas("comp") if x["SQ_CANDIDATO"] in cand}
    votos = collections.Counter()
    for x in linhas("voto"):
        if x["NM_UE"] == UE and x["NR_TURNO"] == "1":
            votos[x["SQ_CANDIDATO"]] += int(x["QT_VOTOS_NOMINAIS_VALIDOS"] or 0)
    bens = collections.defaultdict(list)
    for x in linhas("bens"):
        if x["SQ_CANDIDATO"] in cand:
            bens[x["SQ_CANDIDATO"]].append([x["DS_TIPO_BEM_CANDIDATO"].capitalize(),
                                            round(float(x["VR_BEM_CANDIDATO"].replace(",", ".")), 2)])
    out = []
    for sq, c in cand.items():
        k = comp.get(sq, {})
        v = sapl.get(norm(c["NM_CANDIDATO"]))
        if c["DS_CARGO"] == "VEREADOR" and not v:
            continue
        out.append({
            "sq": sq, "cargo": c["DS_CARGO"].capitalize(), "urna": tit(c["NM_URNA_CANDIDATO"]),
            "nome": tit(c["NM_CANDIDATO"]), "partido": c["SG_PARTIDO"], "pid": v["id"] if v else None,
            "resultado": c["DS_SIT_TOT_TURNO"].capitalize(), "registro": k.get("DS_SITUACAO_CANDIDATO_TOT", "").capitalize(),
            "cassacao": "" if k.get("DS_SITUACAO_CASSACAO", "#NULO").startswith("#") else k["DS_SITUACAO_CASSACAO"].capitalize(),
            "diploma": "" if k.get("DS_SITUACAO_DIPLOMA", "#NULO").startswith("#") else k["DS_SITUACAO_DIPLOMA"].capitalize(),
            "reeleicao": k.get("ST_REELEICAO") == "S", "idade_posse": int(k.get("NR_IDADE_DATA_POSSE") or 0) or None,
            "ocupacao": c["DS_OCUPACAO"].capitalize(), "instrucao": c["DS_GRAU_INSTRUCAO"].capitalize(),
            "processo": k.get("NR_PROCESSO", ""), "declarou_bens": k.get("ST_DECLARAR_BENS") == "S",
            "votos": votos[sq], "bens": sorted(bens[sq], key=lambda b: -b[1]),
            "bens_total": round(sum(b[1] for b in bens[sq]), 2),
        })
    for o in out:
        if o["cargo"] in ("Prefeito", "Vice-prefeito") and o["resultado"].startswith("Eleito"):
            o["foto"] = foto(o["sq"])
    vp = sum(o["votos"] for o in out if o["cargo"] == "Prefeito")
    for o in out:
        if o["cargo"] == "Prefeito" and vp:
            o["pct"] = round(100 * o["votos"] / vp, 2)
    faltam = [v["nome"] for n, v in sapl.items() if not any(o["pid"] == v["id"] for o in out)]
    gerado = next(iter(cand.values()))["DT_GERACAO"]
    res = {"fonte": "Dados abertos do TSE, eleições municipais de 2024", "gerado_tse": gerado,
           "candidatos": sorted(out, key=lambda o: (o["cargo"], -o["votos"]))}
    fix = CID.get("nomes_tse", {})  # acentos que o arquivo do TSE não traz
    for o in res["candidatos"]:
        o["urna"], o["nome"] = fix.get(o["urna"], o["urna"]), fix.get(o["nome"], o["nome"])
    json.dump(res, open(os.path.join(RAIZ, CID.get("dados", "data"), "tse.json"), "w"), ensure_ascii=False, indent=1)
    print(len(out), "candidatos; sem par no TSE:", faltam)


if __name__ == "__main__":
    main()
