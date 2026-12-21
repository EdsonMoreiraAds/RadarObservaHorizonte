# Radar Observa Horizonte

Painel independente sobre a Câmara Municipal de Horizonte (CE): presença, projetos de lei, pedidos por bairro, homenagens, sessões e votos de cada vereador, com filtros por mandato, ano e sessão.

- `index.html`: o painel, em um arquivo só, com os dados embutidos (2017 até a última sessão baixada).
- `scripts/`: baixam os dados da API pública do SAPL da Câmara (https://sapl.horizonte.ce.leg.br/api/) e geram o `index.html`.
- `bairros-horizonte.csv`: bairros (CEPs dos Correios) e localidades citadas nos pedidos.

## Atualizar os dados

```
python3 scripts/dl3.py        # vereadores, sessões, presença, votos, matérias
python3 scripts/dl_extra.py   # ordem do dia, expediente, tipos de sessão
python3 scripts/build.py      # gera /tmp/radar/data.json
python3 scripts/emendas.py --embed   # emendas federais (CGU) direto no index.html
```
Depois, substitua `__DATA__` em `scripts/template.html` pelo JSON gerado e `__EMBED__` por `true`. As emendas ficam na tag `<script id="emendas-data">` (no template, `__EMENDAS__`).

Fontes: SAPL da Câmara Municipal de Horizonte e, para as emendas parlamentares, o Portal da Transparência (CGU). Protótipo sem vínculo com a Câmara, a Prefeitura ou partidos.
