"""Gera o painel interativo da due diligence (outputs/painel_due_diligence.html).

Escolha o perfil (banco, trader, carbono ou comprador de terras): o mapa da carteira, o ranking e a
ficha de cada imóvel se recalculam. A ficha mostra o veredito com a conta dos pontos, os pontos
principais em linguagem simples, os documentos a pedir e as 16 checagens com evidência e base legal.

Uso:  python src/painel_dd.py   (depois de src/diligencia.py)
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

import diligencia as dd
from painel import gerar

RAIZ = Path(__file__).resolve().parents[1]


def geo(gdf, tol=40, cols=()):
    g = gdf.copy()
    g["geometry"] = g.geometry.simplify(tol)
    return json.loads(g[list(cols) + ["geometry"]].to_crs("EPSG:4326").to_json(drop_id=True, to_wgs84=False))


def main():
    D, OUT = dd.DATA, dd.OUT
    spec = json.loads((D / "especificacao_checagens.json").read_text(encoding="utf-8"))
    attrs = pd.read_csv(OUT / "imoveis_atributos.csv")
    res = pd.read_csv(OUT / "imoveis_resultado.csv")
    res = res.astype(object).where(res.notna(), None)   # sem pontos (não recomendado) vira null no JSON
    band = pd.read_csv(OUT / "bandeiras.csv").fillna("")
    car = dd.ler("car_imoveis.gpkg")
    cart = car.merge(attrs[["cod_imovel", "id", "area_calc_ha", "modulos_fiscais", "rl_exigida_ha", "veg_nativa_2026_ha"]], on="cod_imovel")
    viz = car[~car.cod_imovel.isin(cart.cod_imovel)]
    prodes = dd.ler("prodes.gpkg")

    dados = {
        "imoveis": geo(cart, 30, ("id", "municipio", "area_calc_ha", "modulos_fiscais", "situacao")),
        "vizinhos": geo(viz, 60, ()),
        "camadas": {
            "Unidade de conservação": geo(dd.ler("unidades_conservacao.gpkg"), 40, ("nome",)),
            "Terra indígena": geo(dd.ler("terras_indigenas.gpkg"), 40, ("terra_indigena",)),
            "Quilombo": geo(dd.ler("quilombolas.gpkg"), 40, ("territorio",)),
            "Floresta pública": geo(dd.ler("cnfp_florestas_publicas.gpkg"), 40, ("nome",)),
            "Assentamento": geo(dd.ler("assentamentos.gpkg"), 40, ("nome",)),
            "Embargo": geo(dd.ler("embargos.gpkg"), 15, ("termo",)),
            "Desmatamento após 2019": geo(prodes[prodes.ano >= 2020], 15, ("ano",)),
            "Alerta recente": geo(dd.ler("alertas.gpkg"), 15, ("fonte", "data_deteccao")),
        },
        "rios": geo(dd.ler("hidrografia.gpkg"), 40, ("nome",)),
        "resultado": res.to_dict("records"),
        "bandeiras": band[["imovel", "codigo", "nivel_banco", "nivel_trader", "nivel_carbono", "nivel_comprador", "evidencia", "ha",
                           "pct_imovel", "data_evento", "base", "excecao_banco", "excecao_trader", "excecao_carbono", "excecao_comprador"]].to_dict("records"),
        "checagens": [{k: c.get(k, "") for k in ("codigo", "nome", "categoria", "texto_para_leigo", "base_legal", "url_base_legal", "fonte_real", "rotulo_leigo")}
                      for c in spec["checagens_finais"]],
        "atributos": attrs[["id", "cod_imovel", "municipio", "area_calc_ha", "modulos_fiscais", "situacao", "condicao"]].to_dict("records"),
    }

    css = """
.perfis{display:flex;flex-wrap:wrap;gap:8px}
.perfis button{font:500 .88rem var(--f-text);padding:9px 14px;border-radius:4px;border:1px solid var(--line2);background:transparent;color:var(--text);cursor:pointer}
.perfis button[aria-pressed=true]{background:var(--text);color:var(--bg);border-color:var(--text)}
.perfil-desc{margin:8px 0 0;color:var(--text2);font-size:.88rem}
.layout{display:grid;grid-template-columns:1fr minmax(300px,400px);gap:14px}
@media (max-width:980px){.layout{grid-template-columns:1fr}}
#mapa{height:560px}
.layout .tabela-wrap{max-height:500px}
.veredito{border-radius:10px;padding:14px 16px;margin:10px 0;border:1px solid var(--line);border-left:6px solid var(--c)}
.veredito b{font:500 1.35rem var(--f-display)}
.conta{font:500 .8rem var(--f-mono);color:var(--text2);margin-top:4px}
.pontos-chave{margin:6px 0 0;padding-left:18px}
.pontos-chave li{margin:4px 0}
.docs{border:1px dashed var(--line2);border-radius:8px;padding:10px 14px;margin:10px 0;font-size:.9rem}
.cat{font:500 .7rem var(--f-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--text2)}
td.ev{white-space:normal;min-width:260px}
.ok{color:var(--text2)}
.resalvas li{margin:4px 0;color:var(--text2);font-size:.88rem}
@media print{.filtros,.perfis,#mapa,.links,.marca-topo,.so-tela{display:none!important}.cartao{break-inside:avoid}}
"""
    corpo = """
<div class="cartao largo" style="margin-bottom:14px">
  <div class="perfis" role="group" aria-label="Perfil de análise" id="perfis"></div>
  <p class="perfil-desc" id="perfil-desc"></p>
</div>
<section class="kpis" id="kpis"></section>
<div class="layout">
  <div class="cartao" style="min-width:0"><div id="mapa" class="mapa"></div><div class="legenda" id="legenda"></div></div>
  <div class="cartao"><h2>Imóveis da carteira</h2><p class="nota">Do maior para o menor risco. Clique para abrir a ficha.</p><div class="tabela-wrap" id="ranking"></div></div>
</div>
<div class="grade" style="margin-top:14px">
  <div class="cartao largo" id="ficha"></div>
  <div class="cartao largo so-tela"><h2>O que mais aparece na carteira</h2><p class="nota">Imóveis com cada tipo de bandeira, no perfil escolhido. "Baixo" é informativo (por exemplo, CAR aguardando análise ou terra indígena a até 10 km, sem sobreposição).</p><div class="area-grafico alto"><canvas id="g-freq"></canvas></div></div>
  <div class="cartao largo so-tela"><h2>Como ler este relatório</h2><ul class="resalvas">
    <li><b>Não recomendado:</b> há um impedimento legal (por exemplo, terra indígena homologada, embargo por desmatamento ou trabalho escravo). Alguns têm exceção prevista em norma, mediante documentos.</li>
    <li><b>Risco alto, médio ou baixo:</b> soma de pontos das bandeiras (alta = 25, média = 10, baixa = 2, com limite de 100). Uma bandeira alta já leva a risco médio; duas, a alto.</li>
    <li>Bandeiras são indícios para triagem, não prova de irregularidade. A decisão final exige documentos (matrícula, certidões, licenças) e, às vezes, vistoria.</li>
    <li>Todos os imóveis, pessoas e camadas são fictícios; os critérios seguem normas reais (Manual de Crédito Rural, Código Florestal, regulamento europeu antidesmatamento).</li>
  </ul></div>
</div>"""

    script = r"""
const PERFIS = {
  banco: ["Banco · crédito rural", "Segue os impedimentos do Manual de Crédito Rural (seção 2-9): o que impede o banco de conceder crédito rural ao imóvel."],
  trader: ["Trader · exportação para a UE", "Igual ao banco, mas qualquer desmatamento após 31/12/2020 impede vender para a União Europeia (EUDR)."],
  carbono: ["Projeto de carbono", "Igual ao banco, mas dúvidas sobre a posse da terra impedem o projeto: outro CAR sobre mais de 10% do imóvel, terra certificada de terceiros ou floresta pública não destinada (mesmo com matrícula)."],
  comprador: ["Comprador de terras", "Mesmos critérios e resultados do banco; a ficha destaca primeiro as checagens fundiárias (posse e documentação da terra)."],
};
const COR_V = { "Não recomendado": "--crit", "Risco alto": "--serious", "Risco médio": "--warn", "Risco baixo": "--good" };
const COR_N = { impeditivo: "--crit", alto: "--serious", medio: "--warn", baixo: "--text2" };
const NOME_N = { impeditivo: "Impeditivo", alto: "Alto", medio: "Médio", baixo: "Baixo" };
const PESO = { alto: 25, medio: 10, baixo: 2 };
const DOCS = {
  "FUN-03": "Matrícula do imóvel no cartório (MCR 2-9-15).",
  "AMB-02": "Comprovante de pagamento das multas, projeto de recuperação protocolado, prova de isolamento da área embargada, certidão de que não há auto por descumprimento do embargo e recibo do CAR ativo sem pendências. Exceção transitória até 30/06/2027 (MCR 2-9-12).",
};
let perfil = "banco", sel = null;
// base legal resumida: primeira frase, cortada em palavra inteira (o texto completo fica no title)
const curta = (s) => {
  s = String(s);
  // fim da 1ª frase: ". " seguido de maiúscula, ignorando abreviações curtas (Res., art., nº)
  let fim = s.length;
  for (const m of s.matchAll(/\.\s(?=[A-ZÁÉÍÓÚ])/g)) { const antes = s.slice(0, m.index).split(/\s/).pop(); if (antes.length > 4 || /\)$/.test(antes)) { fim = m.index; break; } }
  let t = s.slice(0, fim);
  if (t.length > 120) t = t.slice(0, 120).replace(/\s+\S*$/, "") + "…";
  return t;
};
const classe = (v) => (v.startsWith("Não") ? "Não recomendado" : v);
const R = Object.fromEntries(D.resultado.map((r) => [r.id, r]));
const A = Object.fromEntries(D.atributos.map((r) => [r.id, r]));
const CK = Object.fromEntries(D.checagens.map((c) => [c.codigo, c]));
const bandeirasDe = (id) => D.bandeiras.filter((b) => b.imovel === id).map((b) => ({ ...b, nivel: b["nivel_" + perfil], excecao: b["excecao_" + perfil] }));

$("#perfis").innerHTML = Object.entries(PERFIS).map(([k, [n]]) => `<button type="button" data-p="${k}" aria-pressed="${k === perfil}">${esc(n)}</button>`).join("");
$$("#perfis button").forEach((b) => b.addEventListener("click", () => { perfil = b.dataset.p; $$("#perfis button").forEach((x) => x.setAttribute("aria-pressed", x === b)); tudo(); }));

// ---------- mapa
const mapa = mapaBase("mapa");
L.geoJSON(D.vizinhos, { style: { color: cor("--axis"), weight: .6, fill: false }, interactive: false }).addTo(mapa);
const ESTILO_C = { "Unidade de conservação": ["#2f7d4f", "6 4"], "Terra indígena": ["#8E4420", "6 4"], "Quilombo": ["#6E5410", "6 4"],
  "Floresta pública": ["#1E5A70", "6 4"], "Assentamento": ["#6a4ce2", "6 4"], "Embargo": ["#15241C", null], "Desmatamento após 2019": ["#4b1d6e", null], "Alerta recente": ["#dc3c3d", null] };
const sobre = {};
for (const [nome, gj] of Object.entries(D.camadas)) {
  const [c, dash] = ESTILO_C[nome], cheio = !dash;
  sobre[nome] = L.geoJSON(gj, { style: { color: c, weight: cheio ? 1 : 1.8, dashArray: dash, fillColor: c, fillOpacity: cheio ? .55 : .06 },
    onEachFeature: (f, l) => l.bindTooltip(nome + (Object.values(f.properties)[0] ? " · " + Object.values(f.properties)[0] : "")) }).addTo(mapa);
}
L.geoJSON(D.rios, { style: { color: "#5FA8D3", weight: 2 }, interactive: false }).addTo(mapa);
L.control.layers(null, sobre, { collapsed: true }).addTo(mapa);
const camadaImovel = {};
const imoveis = L.geoJSON(D.imoveis, { style: () => ({ weight: 1 }),
  onEachFeature: (f, l) => { camadaImovel[f.properties.id] = l; l.on("click", () => abrir(f.properties.id)); l.bindTooltip(() => f.properties.id + " · " + R[f.properties.id]["veredito_" + perfil]); } }).addTo(mapa);
mapa.fitBounds(imoveis.getBounds());
$("#legenda").innerHTML = Object.entries(COR_V).map(([k, c]) => `<span><i style="background:var(${c});opacity:.7"></i>${k}</span>`).join("") +
  Object.entries(ESTILO_C).map(([k, [c, d]]) => `<span><i style="${d ? `border:2px dashed ${c}` : `background:${c}`}"></i>${k}</span>`).join("");

function pintar() {
  imoveis.setStyle((f) => { const v = classe(R[f.properties.id]["veredito_" + perfil]), c = cor(COR_V[v]);
    return f.properties.id === sel ? { color: cor("--text"), weight: 3.5, fillColor: c, fillOpacity: .6 } : { color: "#fff", weight: 1, fillColor: c, fillOpacity: .5 }; });
}

// ---------- KPIs, ranking e gráfico
function ordem(r) { const v = r["veredito_" + perfil]; return v.startsWith("Não") ? 1000 + (r.n_bandeiras || 0) : r["pontos_" + perfil]; }
function tudo() {
  $("#perfil-desc").textContent = PERFIS[perfil][1];
  const rs = D.resultado, n = rs.length, cnt = (c) => rs.filter((r) => classe(r["veredito_" + perfil]) === c).length;
  kpis("#kpis", [
    { rotulo: "Imóveis analisados", valor: nf(n), nota: nf(soma(rs, (r) => r.area_ha)) + " ha" },
    { rotulo: "Não recomendados", valor: nf(cnt("Não recomendado")), nota: pct(100 * cnt("Não recomendado") / n, 0) + " da carteira" },
    { rotulo: "Risco alto", valor: nf(cnt("Risco alto")) }, { rotulo: "Risco médio", valor: nf(cnt("Risco médio")) },
    { rotulo: "Risco baixo", valor: nf(cnt("Risco baixo")) },
  ]);
  pintar();
  tabela("#ranking", [{ chave: "id", rotulo: "Imóvel" }, { chave: "municipio", rotulo: "Município" },
    { chave: "v", rotulo: "Resultado", html: (r) => selo(r.v + (r.pts != null ? ` · ${r.pts}` : ""), COR_V[classe(r.v)]) }],
    [...rs].sort((a, b) => ordem(b) - ordem(a)).map((r) => ({ ...r, v: r["veredito_" + perfil], pts: r["pontos_" + perfil] })),
    { aoClicar: (r) => abrir(r.id), chaveLinha: (r) => r.id, selecionada: sel, ordem: null });
  const cods = D.checagens.map((c) => c.codigo), niv = ["impeditivo", "alto", "medio", "baixo"];
  grafico("g-freq", { type: "bar", data: { labels: cods.map((c) => CK[c].rotulo_leigo || CK[c].nome.split(" (")[0]),
      datasets: niv.map((nv) => ({ label: NOME_N[nv], backgroundColor: cor(COR_N[nv]), borderColor: cor("--surface"), borderWidth: { left: 2 },
        data: cods.map((c) => D.bandeiras.filter((b) => b.codigo === c && b["nivel_" + perfil] === nv).length) })) },
    options: { indexAxis: "y", scales: { x: { stacked: true, ticks: { precision: 0 } }, y: { stacked: true, grid: { display: false }, ticks: { font: { size: 11 } } } } } });
  if (sel) abrir(sel, false); else abrir([...rs].sort((a, b) => ordem(b) - ordem(a))[3].id, false);
}

// ---------- ficha do imóvel
function abrir(id, zoom = true) {
  sel = id; const r = R[id], a = A[id], bs = bandeirasDe(id), v = r["veredito_" + perfil], c = classe(v);
  pintar(); if (zoom) mapa.fitBounds(camadaImovel[id].getBounds().pad(.8));
  const imped = bs.filter((b) => b.nivel === "impeditivo");
  const pontuadas = bs.filter((b) => b.nivel !== "impeditivo");
  const bruto = pontuadas.reduce((s, b) => s + PESO[b.nivel], 0);
  const conta = imped.length ? `${imped.length} impedimento(s) legal(is): a nota em pontos não se aplica`
    : (pontuadas.length ? ["alto", "medio", "baixo"].map((nv) => { const k = pontuadas.filter((b) => b.nivel === nv).length; return k ? `${k} ${NOME_N[nv].toLowerCase()}${k > 1 ? "s" : ""} (${k * PESO[nv]})` : ""; }).filter(Boolean).join(" + ") + (bruto > 100 ? ` = ${bruto}, limitado a 100 pontos` : ` = ${bruto} pontos`) : "Nenhuma bandeira: 0 pontos");
  const grav = (b) => ["impeditivo", "alto", "medio", "baixo"].indexOf(b.nivel) - (perfil === "comprador" && b.codigo.startsWith("FUN") ? 10 : 0);
  const principais = [...bs].sort((x, y) => grav(x) - grav(y)).slice(0, 3);
  const docs = bs.filter((b) => b.excecao).map((b) => `<li><b>${esc(b.codigo)}:</b> exceção possível (${esc(b.excecao)}). ${esc(DOCS[b.codigo] || "Pedir documentos que comprovem a exceção.")}</li>`);
  const linhas = D.checagens.map((ck) => { const b = bs.find((x) => x.codigo === ck.codigo);
    return { codigo: ck.codigo, cat: ck.categoria, nome: ck.nome, leigo: ck.texto_para_leigo, b, base: ck.base_legal, url: ck.url_base_legal }; });
  $("#ficha").innerHTML = `<h2>Ficha de due diligence · ${esc(id)}</h2>
    <p class="nota">${esc(a.municipio)} (MT) · ${nf(a.area_calc_ha)} ha · ${nf(a.modulos_fiscais, 1)} módulos fiscais · CAR ${esc(a.cod_imovel.slice(0, 24))}… · perfil: ${esc(PERFIS[perfil][0])} · análise em 29/11/2026</p>
    <div class="veredito" style="--c:var(${COR_V[c]})"><b>${esc(v)}</b><div class="conta">${esc(conta)}</div></div>
    ${principais.length ? `<p class="cat">Principais pontos</p><ul class="pontos-chave">${principais.map((b) => `<li>${selo(NOME_N[b.nivel], COR_N[b.nivel])} ${esc(CK[b.codigo].texto_para_leigo)} <span class="dica">${esc(b.evidencia)}</span></li>`).join("")}</ul>` : `<p>Nenhuma das 16 checagens encontrou problema.</p>`}
    ${docs.length ? `<div class="docs"><span class="cat">Documentos a pedir</span><ul class="pontos-chave">${docs.join("")}</ul></div>` : ""}
    <div class="barra-acoes so-tela" style="display:flex;gap:8px;margin:10px 0"><button class="botao" id="imprimir">Imprimir ficha</button><button class="botao" id="csv">Baixar bandeiras (CSV)</button></div>
    <div class="tabela-wrap" id="t-ck" style="max-height:none"></div>`;
  tabela("#t-ck", [{ chave: "codigo", rotulo: "Código" }, { chave: "cat", rotulo: "Categoria" },
    { chave: "nome", rotulo: "O que foi checado", html: (l) => `<span style="white-space:normal;display:block;min-width:220px">${esc(l.leigo)}</span>` },
    { chave: "res", rotulo: "Resultado", html: (l) => (l.b ? selo(NOME_N[l.b.nivel], COR_N[l.b.nivel]) : '<span class="ok">OK</span>') },
    { chave: "ev", rotulo: "Evidência", html: (l) => `<span style="white-space:normal;display:block;min-width:240px">${l.b ? esc(l.b.evidencia) + (l.b.ha !== "" ? ` · ${nf(l.b.ha, 1)} ha` : "") : ""}</span>` },
    { chave: "base", rotulo: "Base legal", html: (l) => { const t = curta(l.base); return `<span style="white-space:normal;display:block;min-width:200px;font-size:.78rem">${l.url ? `<a href="${esc(l.url)}" target="_blank" rel="noopener" title="${esc(l.base)}">${esc(t)}</a>` : esc(t)}</span>`; } }],
    linhas, { ordem: null });
  $("#imprimir").addEventListener("click", () => print());
  $("#csv").addEventListener("click", () => {
    const cab = ["imovel", "codigo", "checagem", "nivel", "evidencia", "ha", "pct_imovel", "data_evento", "base", "excecao"];
    const q = (x) => `"${String(x ?? "").replace(/"/g, '""')}"`;
    baixar(`due_diligence_${id}_${perfil}.csv`, "﻿" + [cab.join(",")].concat(bs.map((b) => [b.imovel, b.codigo, CK[b.codigo].nome, b.nivel, b.evidencia, b.ha, b.pct_imovel, b.data_evento, b.base, b.excecao].map(q).join(","))).join("\n"), "text/csv");
  });
  tabela("#ranking", [{ chave: "id", rotulo: "Imóvel" }, { chave: "municipio", rotulo: "Município" },
    { chave: "v", rotulo: "Resultado", html: (x) => selo(x.v + (x.pts != null ? ` · ${x.pts}` : ""), COR_V[classe(x.v)]) }],
    [...D.resultado].sort((a, b) => ordem(b) - ordem(a)).map((x) => ({ ...x, v: x["veredito_" + perfil], pts: x["pontos_" + perfil] })),
    { aoClicar: (x) => abrir(x.id), chaveLinha: (x) => x.id, selecionada: sel, ordem: null });
}
tudo();
if (location.hash.slice(1) && R[location.hash.slice(1)]) abrir(location.hash.slice(1));
"""
    destino = gerar(OUT / "painel_due_diligence.html", "Due diligence socioambiental de imóveis rurais",
                    "60 imóveis checados em 16 critérios ambientais, fundiários, sociais e de mercado. Escolha o perfil de quem vai usar o "
                    "resultado e abra a ficha de cada imóvel.", dados, corpo, script, libs=("chart", "leaflet"),
                    repo="14-due-diligence-socioambiental", css_extra=css, rodape="Imóveis, pessoas e documentos fictícios.")
    print(f"Painel salvo em {destino} ({destino.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
