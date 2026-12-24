"""Emendas parlamentares federais pagas a Horizonte (CE).

Baixa o arquivo único de emendas do Portal da Transparência (CGU), fica com o
que foi pago à Prefeitura, ao Fundo Municipal de Saúde e a entidades de
Horizonte, e grava /tmp/radar/emendas.json. Com --embed, grava o JSON dentro
do index.html (tag <script id="emendas-data">).

    python3 scripts/emendas.py --embed
"""
import csv, io, json, os, re, sys, urllib.request, zipfile, collections

URL = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"
WORK = "/tmp/radar/emendas"
_CID = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cidades", os.environ.get("CIDADE", "horizonte") + ".json"), encoding="utf-8"))
UF, MUN = "CE", _CID.get("emendas_mun", "HORIZONTE")
# Quem recebe em nome da cidade. Empresas de Horizonte que só venderam para
# emendas de outros lugares ficam de fora.
_FAV = _CID.get("emendas_fav", MUN)  # nome sem acento, como vem no favorecido
PUBLICOS = ("MUNICIPIO DE " + _FAV, "FUNDO MUNICIPAL DE SAUDE DE " + _FAV)
# Senadores do Ceará desde 2015. Eunício Oliveira aparece como deputado federal
# (mandato desde 2023), que é quando mandou verba para Horizonte.
SENADORES = {"TASSO JEREISSATI", "EDUARDO GIRAO", "CID GOMES", "CAMILO SANTANA",
             "AUGUSTA BRITO"}
APELIDOS = {"JOSE AIRTON FELIX CIRILO": "JOSE AIRTON CIRILO"}
# Nome como aparece no painel (o arquivo vem sem acento).
NOMES = {"CELIO STUDART": "Célio Studart", "EUNICIO OLIVEIRA": "Eunício Oliveira", "LUIZ GASTAO": "Luiz Gastão",
         "JOSE AIRTON CIRILO": "José Airton Cirilo", "DR. JAZIEL": "Dr. Jaziel", "VITOR VALIM": "Vitor Valim",
         "TASSO JEREISSATI": "Tasso Jereissati", "LUIZIANNE LINS": "Luizianne Lins", "GORETE PEREIRA": "Gorete Pereira",
         "RAIMUNDO GOMES DE MATOS": "Raimundo Gomes de Matos", "HEITOR FREIRE": "Heitor Freire",
         "DENIS BEZERRA": "Denis Bezerra", "MOSES RODRIGUES": "Moses Rodrigues", "IDILVAN ALENCAR": "Idilvan Alencar",
         "CHICO LOPES": "Chico Lopes", "EDUARDO GIRAO": "Eduardo Girão", "ANDRE FIGUEIREDO": "André Figueiredo",
         "CAPITAO WAGNER": "Capitão Wagner", "CABO SABINO": "Cabo Sabino", "DANILO FORTE": "Danilo Forte",
         "ROBERIO MONTEIRO": "Robério Monteiro", "BANCADA DO CEARA": "Bancada do Ceará", "RELATOR GERAL": "Relator geral",
         "COM. DA SAUDE": "Comissão de Saúde",
         "COM. DE INTEGRACAO NACIONAL E DES. REGIONAL": "Comissão de Integração Nacional e Desenvolvimento Regional", "Sem informação": "Sem autor informado"}


def val(s):
    return float((s or "0").replace(".", "").replace(",", ".") or 0)


def baixar():
    os.makedirs(WORK, exist_ok=True)
    z = os.path.join(WORK, "emendas.zip")
    if not os.path.exists(z):
        urllib.request.urlretrieve(URL, z)
    return zipfile.ZipFile(z)


def ler(zf, nome):
    with zf.open(nome) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="latin1"), delimiter=";")


def categoria(autor, tipo):
    if autor in SENADORES:
        return "Senador"
    if tipo.startswith("Emenda Individual") and autor != "Sem informação":
        return "Deputado federal"
    if "Bancada" in tipo:
        return "Bancada do Ceará"
    if "Relator" in tipo:
        return "Relator geral"
    if "Comiss" in tipo:
        return "Comissão"
    return "Sem autor"


def main():
    zf = baixar()
    objetos = collections.defaultdict(set)
    for r in ler(zf, "EmendasParlamentares_PlanodeTrabalhoTransferenciasEspeciais.csv"):
        if r["UF do Beneficiário"] == UF and r["Beneficiário"].startswith(PUBLICOS):
            objetos[r["Emenda Parlamentar"]].add(r["Detalhamento do Objeto"].strip())
    for r in ler(zf, "EmendasParlamentares_Parcerias.csv"):
        if r["UF"] == UF and r["Município"].strip() == MUN:
            objetos[r["Emenda Parlamentar"]].add(r["Objeto"].strip())
    for r in ler(zf, "EmendasParlamentares_Convenios.csv"):
        if r["Localidade do gasto"].strip() == MUN + " - CE":
            objetos[r["Código da Emenda"]].add(r["Objeto Convênio"].strip())

    em = {}
    ultimo = ""
    for r in ler(zf, "EmendasParlamentares_PorFavorecido.csv"):
        if r["UF Favorecido"] != UF or r["Município Favorecido"].strip() != MUN:
            continue
        fav = r["Favorecido"]
        if not (fav.startswith(PUBLICOS) or r["Natureza Jurídica"] == "Associação Privada"):
            continue
        autor = APELIDOS.get(r["Nome do Autor da Emenda"], r["Nome do Autor da Emenda"])
        cod = r["Código da Emenda"]
        key = cod if cod != "Sem informação" else "s/i-" + r["Ano/Mês"] + autor
        e = em.setdefault(key, {"cod": cod, "autor": autor, "cat": categoria(autor, r["Tipo de Emenda"]),
                                "tipo": r["Tipo de Emenda"], "fav": set(), "anos": collections.Counter(), "v": 0.0})
        v = val(r["Valor Recebido"])
        e["v"] += v
        e["anos"][r["Ano/Mês"][:4]] += v
        e["fav"].add(fav)
        ultimo = max(ultimo, r["Ano/Mês"])

    lista = []
    for e in em.values():
        if e["v"] <= 0:
            continue
        obj = sorted(objetos.get(e["cod"], []))
        obj = [re.sub(r"\s+", " ", o)[:400] for o in obj][:4]
        lista.append({"cod": e["cod"], "autor": NOMES.get(e["autor"], e["autor"].title()),
                      "cat": e["cat"], "tipo": e["tipo"], "fav": sorted(e["fav"]),
                      "anos": {k: round(x, 2) for k, x in sorted(e["anos"].items()) if x > 0},
                      "v": round(e["v"], 2), "obj": obj})
    lista.sort(key=lambda x: -x["v"])
    out = {"fonte": "Portal da Transparência (CGU), arquivo de emendas parlamentares",
           "ate": ultimo, "emendas": lista}
    os.makedirs("/tmp/radar", exist_ok=True)
    js = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    open("/tmp/radar/emendas.json", "w").write(js)
    print(len(lista), "emendas, total R$", round(sum(x["v"] for x in lista), 2), "até", ultimo)

    if "--embed" in sys.argv:
        p = os.path.join(os.path.dirname(__file__), "..", _CID.get("saida", "index.html"))
        html = open(p, encoding="utf-8").read()
        js = js.replace("</", "<\\/")
        new, n = re.subn(r'(<script id="emendas-data" type="application/json">).*?(</script>)',
                         lambda m: m.group(1) + js + m.group(2), html, count=1, flags=re.S)
        assert n == 1, "tag <script id=\"emendas-data\"> não encontrada no index.html"
        open(p, "w", encoding="utf-8").write(new)
        print("index.html atualizado")


if __name__ == "__main__":
    main()
