"""Atualiza o Radar com os dados mais novos do SAPL da Câmara de Horizonte.

1. Baixa da API pública do SAPL tudo o que o build.py usa (/tmp/radar/raw).
2. Roda o build.py, que gera /tmp/radar/data.json.
3. Monta o index.html a partir do scripts/template.html, com as fotos de
   data/fotos.json, os dados do TSE de data/tse.json (scripts/tse.py) e as
   emendas que já estão no index.html.

    python3 scripts/atualizar.py            # baixa, gera e monta
    python3 scripts/atualizar.py --sem-baixar   # só gera e monta

Roda todo dia pelo GitHub Actions (.github/workflows/atualizar.yml).
"""
import json, os, re, subprocess, sys, time, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
# Cidade: CIDADE=eusebio python3 scripts/atualizar.py (padrão: horizonte). Config em cidades/<slug>.json
CID = json.load(open(os.path.join(RAIZ, "cidades", os.environ.get("CIDADE", "horizonte") + ".json"), encoding="utf-8"))
RAW = CID["raw"]
B = CID["sapl"] + "/api/"


def g(url):
    err = None
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "RadarObservaHorizonte/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(3 * (i + 1))
    raise err


def allp(path, name, keep=None):
    out, page, sep = [], 1, "&" if "?" in path else "?"
    while True:
        # o=id: sem ordem fixa, a API repete e pula registros entre as páginas
        d = g(f"{B}{path}{sep}o=id&page={page}&page_size=100")
        rs = d["results"]
        out += [{k: r.get(k) for k in keep} for r in rs] if keep else rs
        if not d["pagination"].get("next_page"):
            break
        page += 1
    total = d["pagination"].get("total_entries")
    if total is not None and len(out) != total:
        raise SystemExit(f"{name}: baixei {len(out)} de {total} registros")
    json.dump(out, open(f"{RAW}/{name}.json", "w"), ensure_ascii=False)
    print(name, len(out), flush=True)


def baixar():
    os.makedirs(RAW, exist_ok=True)
    allp("parlamentares/parlamentar/", "parlamentar")
    allp("parlamentares/filiacao/", "filiacao")
    allp("parlamentares/partido/", "partido")
    allp("base/autor/", "autor")
    allp("materia/tipomaterialegislativa/", "tipos")
    allp("parlamentares/mandato/", "mandato_all")
    allp("parlamentares/legislatura/", "legislaturas")
    allp("sessao/sessaoplenaria/", "sessoes_all")
    allp("sessao/sessaoplenariapresenca/", "pres_all")
    allp("sessao/justificativaausencia/", "just_all")
    allp("materia/materialegislativa/", "materias_all")
    allp("sessao/votoparlamentar/", "votos_all")
    allp("sessao/registrovotacao/", "registros_all")
    allp("sessao/tiporesultadovotacao/", "tiporesultado")
    k = ["id", "sessao_plenaria", "materia", "numero_ordem", "resultado", "tipo_votacao", "observacao"]
    allp("sessao/ordemdia/", "ordemdia", k)
    allp("sessao/expedientemateria/", "expmat", k)
    allp("sessao/tiposessaoplenaria/", "tiposessao", ["id", "nome"])
    allp("sessao/presencaordemdia/", "pod_all", ["sessao_plenaria", "parlamentar"])


def montar():
    d = json.load(open(os.path.join(os.path.dirname(RAW), "data.json")))
    fp = os.path.join(RAIZ, CID.get("dados", "data"), "fotos.json")
    fotos = json.load(open(fp)) if os.path.exists(fp) else {}
    for v in d["vereadores"]:
        v["foto"] = fotos.get(str(v["id"]), "")
    js = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    idx = os.path.join(RAIZ, CID.get("saida", "index.html"))
    atual = open(idx, encoding="utf-8").read() if os.path.exists(idx) else ""
    m = re.search(r'<script id="emendas-data" type="application/json">(.*?)</script>', atual, re.S)
    emendas = m.group(1) if m else "null"
    t = open(os.path.join(AQUI, "template.html"), encoding="utf-8").read()
    tp = os.path.join(RAIZ, CID.get("dados", "data"), "tse.json")
    tse = json.dumps(json.load(open(tp)), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") if os.path.exists(tp) else "null"
    cfg = {k: CID.get(k) for k in ("nome", "sal", "salp", "exec")}
    t = t.replace("__CFG__", json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/"), 1)
    if CID["slug"] != "horizonte":
        t = re.sub(r'<span data-so="horizonte">.*?</span>', "", t, flags=re.S)
        host = CID["sapl"].split("//")[1]
        t = t.replace("sapl.horizonte.ce.leg.br", host).replace("Horizonte", CID["nome"])
    t = t.replace("__DATA__", js, 1).replace("__EMBED__", "true", 1).replace("__EMENDAS__", emendas, 1).replace("__TSE__", tse, 1)
    open(idx, "w", encoding="utf-8").write(t)
    print("index.html montado; última sessão", d["ultima_sessao"], "; gerado", d["gerado"])


if __name__ == "__main__":
    if "--sem-baixar" not in sys.argv:
        baixar()
    subprocess.run([sys.executable, os.path.join(AQUI, "build.py")], check=True, env=os.environ)
    montar()
