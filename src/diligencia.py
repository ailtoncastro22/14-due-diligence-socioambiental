"""Due diligence socioambiental de imóveis rurais: 16 checagens, 4 perfis de uso e nota de risco.

Para cada imóvel da carteira (polígono do CAR), cruza camadas geoespaciais e listas públicas
(versões sintéticas) e gera "bandeiras" com nível impeditivo / alto / médio / baixo. A nota segue
dois passos:
  1. Portão: qualquer bandeira impeditiva => "Não recomendado" (com aviso se houver exceção possível)
  2. Pontos: alto = 25, médio = 10, baixo = 2 (teto 100) => risco Baixo (0–14), Médio (15–39), Alto (40+)

Os perfis mudam só a severidade de algumas checagens:
  banco (crédito rural, MCR 2-9) · trader (EUDR) · carbono (titularidade dos créditos) · comprador de terras

Uso:  python src/diligencia.py [--data-analise 2026-11-29]
"""
import argparse
import json
import logging
import re
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.patches import Patch
import shapely
from rasterio.features import rasterize

logging.getLogger("pyogrio").setLevel(logging.WARNING)

RAIZ = Path(__file__).resolve().parents[1]
DATA, OUT = RAIZ / "data", RAIZ / "outputs"
ALBERS = "+proj=aea +lat_0=-12 +lon_0=-54 +lat_1=-2 +lat_2=-22 +x_0=5000000 +y_0=10000000 +ellps=GRS80 +units=m +no_defs"
TOL_BORDA_M, AREA_MIN_HA = 10, 0.1           # tolerância de borda e área mínima (critério do projeto)
PESOS = {"alto": 25, "medio": 10, "baixo": 2}
NIVEIS = ["impeditivo", "alto", "medio", "baixo"]
PERFIS = ["banco", "trader", "carbono", "comprador"]
NATIVA, PASTO, AGRI = 1, 3, 4
VERSOES = {  # versões das bases reais que estes dados imitam (registradas em cada bandeira)
    "SICAR": "SICAR (sintético)", "SIGEF": "SIGEF/SNCI (sintético)", "CNFP": "CNFP 2025/2 (sintético)",
    "INCRA": "INCRA assentamentos/quilombolas (sintético)", "FUNAI": "Funai TIs (sintético)", "CNUC": "CNUC 2026/07 (sintético)",
    "IBAMA": "Ibama termos de embargo (sintético)", "MTE": "Cadastro de Empregadores 24/11/2026 (sintético)",
    "PRODES": "PRODES 16/10/2026 (sintético)", "ALERTAS": "DETER/MapBiomas Alerta (sintético)", "USO": "MapBiomas 2008/2026 (sintético)"}


# ------------------------------------------------------------------ utilidades
def ler(nome):
    return gpd.read_file(DATA / nome).to_crs(ALBERS)


def sobreposicao(geom, camada, filtro=None):
    """Área (ha) de `geom` coberta por `camada`, com tolerância de borda; devolve (ha, linhas tocadas)."""
    cand = camada[camada.intersects(geom)]
    if filtro is not None:
        cand = cand[filtro(cand)]
    if cand.empty:
        return 0.0, cand
    enc = cand.geometry.buffer(-TOL_BORDA_M)
    inter = enc.intersection(geom)
    ha = inter.area / 1e4
    tocadas = cand[ha.values >= AREA_MIN_HA].copy()
    tocadas["ha_sobreposto"] = ha[ha >= AREA_MIN_HA].values
    return float(ha[ha >= AREA_MIN_HA].sum()), tocadas


def data_exigivel_mcr(mf, coletivo=False):
    """MCR 2-9-17 e 17-A: a partir de quando a supressão após 31/07/2019 passa a ser verificada."""
    if coletivo:
        return "2028-01-03"
    return "2027-01-04" if mf > 15 else ("2027-07-01" if mf > 4 else "2028-01-03")


def digitos(s):
    return re.sub(r"\D", "", str(s))


class Coletor:
    def __init__(self, spec):
        self.spec = {c["codigo"]: c for c in spec["checagens_finais"]}
        self.linhas = []

    def add(self, imovel, codigo, nivel, evidencia, ha=None, pct=None, data=None, base="", excecao=""):
        s = self.spec[codigo]
        self.linhas.append({"imovel": imovel, "codigo": codigo, "checagem": s["nome"], "categoria": s["categoria"], "nivel": nivel,
                            "evidencia": evidencia, "ha": None if ha is None else round(ha, 2), "pct_imovel": None if pct is None else round(pct, 1),
                            "data_evento": data, "base": base, "excecao": excecao, "texto_leigo": s["texto_para_leigo"],
                            "base_legal": s["base_legal"]})


def nivel_no_perfil(b, perfil):
    """Ajustes de severidade por perfil (o peso de cada nível não muda)."""
    n = b["nivel"]
    if perfil == "trader" and b["codigo"] == "CLM-01":
        return "impeditivo"
    if perfil == "carbono":
        if b["codigo"] == "FUN-01" and (b["pct_imovel"] or 0) > 10:
            return "impeditivo"
        if b["codigo"] in ("FUN-02", "FUN-03") and n in ("alto", "impeditivo"):
            return "impeditivo"
    return n


def veredito(bands):
    if any(b == "impeditivo" for b, _ in bands):
        exc = all(e for b, e in bands if b == "impeditivo")
        return ("Não recomendado" + (" · exceção possível" if exc else "")), None
    pontos = min(100, sum(PESOS[b] for b, _ in bands))
    faixa = "Risco baixo" if pontos < 15 else ("Risco médio" if pontos < 40 else "Risco alto")
    return faixa, pontos


# ------------------------------------------------------------------ checagens
def checar(data_analise):
    spec = json.loads((DATA / "especificacao_checagens.json").read_text(encoding="utf-8"))
    car = ler("car_imoveis.gpkg")
    ids = pd.read_csv(DATA / "carteira.csv").cod_imovel.tolist()
    cart = gpd.GeoDataFrame(car.set_index("cod_imovel").reindex(ids).reset_index(), geometry="geometry", crs=car.crs)
    invalida = cart.geometry.notna() & ~cart.geometry.is_valid
    cart.loc[invalida, "geometry"] = cart.loc[invalida, "geometry"].apply(shapely.make_valid)
    cart["id"] = [f"IMV-{i + 1:02d}" for i in range(len(cart))]
    sigef, cnfp, pa = ler("sigef_parcelas.gpkg"), ler("cnfp_florestas_publicas.gpkg"), ler("assentamentos.gpkg")
    ti, quil, uc = ler("terras_indigenas.gpkg"), ler("quilombolas.gpkg"), ler("unidades_conservacao.gpkg")
    emb, prodes, alertas = ler("embargos.gpkg"), ler("prodes.gpkg"), ler("alertas.gpkg")
    rios, nasc, tip = ler("hidrografia.gpkg"), ler("nascentes.gpkg"), ler("tipologia_vegetal.gpkg")
    termos = pd.read_csv(DATA / "embargos_termos.csv")
    mte = pd.read_csv(DATA / "cadastro_empregadores_mte.csv")
    prodes["data_deteccao"] = pd.to_datetime(prodes.data_deteccao)
    alertas["data_deteccao"] = pd.to_datetime(alertas.data_deteccao)
    hoje = pd.Timestamp(data_analise)

    # uso do solo: contagem de pixels por imóvel (raster de ids)
    with rasterio.open(DATA / "uso_solo_2026.tif") as src:
        u26, tr, shape, px_ha = src.read(1), src.transform, src.shape, abs(src.transform.a * src.transform.e) / 1e4
    with rasterio.open(DATA / "uso_solo_2008.tif") as src:
        u08 = src.read(1)
    rid = rasterize([(g, i + 1) for i, g in enumerate(cart.geometry) if g is not None], out_shape=shape, transform=tr, dtype="int32")
    app_geom = pd.concat([gpd.GeoSeries(rios.apply(lambda r: r.geometry.buffer(
        r.largura_m / 2 + (30 if r.largura_m < 10 else 50 if r.largura_m <= 50 else 100 if r.largura_m <= 200 else 200 if r.largura_m <= 600 else 500)), axis=1)),
        nasc.geometry.buffer(50)]).union_all()
    app = rasterize([(app_geom, 1)], out_shape=shape, transform=tr, dtype="uint8", all_touched=False)
    n = len(cart) + 1
    cont = lambda m: np.bincount(rid[m & (rid > 0)], minlength=n)[1:] * px_ha
    nat08, nat26 = cont(u08 == NATIVA), cont(u26 == NATIVA)
    antr26 = (u26 == PASTO) | (u26 == AGRI)
    app_antr = cont((app == 1) & antr26)
    app_novo = cont((app == 1) & antr26 & (u08 == NATIVA))

    perda_eudr = pd.concat([prodes.loc[prodes.data_deteccao > "2020-12-31", ["geometry", "data_deteccao"]],
                            alertas.loc[alertas.data_deteccao > "2020-12-31", ["geometry", "data_deteccao"]]], ignore_index=True)
    perda_eudr = gpd.GeoDataFrame(perda_eudr, geometry="geometry", crs=prodes.crs)
    docs_mte = {digitos(d): d for d in mte.cpf_cnpj}

    col = Coletor(spec)
    for k, r in cart.iterrows():
        g, im = r.geometry, r.id
        if g is None:
            col.add(im, "CAD-01", "impeditivo", "CAR inexistente na base do SICAR", base=VERSOES["SICAR"])
            continue
        area = g.area / 1e4
        mf = area / r.modulo_fiscal_ha
        cart.loc[k, ["area_calc_ha", "modulos_fiscais"]] = [round(area, 1), round(mf, 1)]

        # CAD-01
        if r.situacao in ("CA", "SU"):
            col.add(im, "CAD-01", "impeditivo", f"CAR {'cancelado' if r.situacao == 'CA' else 'suspenso'}: {r.condicao}", base=VERSOES["SICAR"])
        elif r.situacao == "PE":
            col.add(im, "CAD-01", "medio", f"CAR pendente: {r.condicao}", base=VERSOES["SICAR"])
        elif r.condicao == "Aguardando análise":
            col.add(im, "CAD-01", "baixo", "CAR ativo, aguardando análise do órgão ambiental (APP e RL não validadas)", base=VERSOES["SICAR"])
        # CAD-02
        dif = abs(area - r.num_area) / r.num_area * 100
        if invalida[k]:
            col.add(im, "CAD-02", "medio", "Geometria inválida (corrigida com make_valid para as demais checagens)", base=VERSOES["SICAR"])
        if g.geom_type == "MultiPolygon":
            partes_g = list(g.geoms)
            if max(a.distance(b) for i, a in enumerate(partes_g) for b in partes_g[i + 1:]) > 1000:
                col.add(im, "CAD-02", "medio", "Polígono em várias partes distantes mais de 1 km entre si", base=VERSOES["SICAR"])
        if area < .1:
            col.add(im, "CAD-02", "medio", "Área menor que 0,1 ha", base=VERSOES["SICAR"])
        if dif > 5:
            col.add(im, "CAD-02", "alto" if dif > 20 else "medio", f"Área declarada {r.num_area:,.0f} ha × calculada {area:,.0f} ha ({dif:.0f}% de diferença)",
                    ha=abs(area - r.num_area), pct=dif, base=VERSOES["SICAR"])
        # FUN-01
        outros = car[car.cod_imovel != r.cod_imovel]
        ha, toc = sobreposicao(g, outros)
        pct = ha / area * 100
        if ha:
            nivel = "baixo" if pct < 2 else ("medio" if pct <= 10 else "alto")
            rot = " · CAR duplicado, revisão manual" if pct > 90 else ""
            col.add(im, "FUN-01", nivel, f"Sobreposição com {len(toc)} outro(s) CAR(s){rot}", ha=ha, pct=pct, base=VERSOES["SICAR"])
        # FUN-02
        ha, toc = sobreposicao(g, sigef, lambda c: c.titular_doc != r.documento)
        if ha >= 1 and ha / area * 100 >= 2:
            col.add(im, "FUN-02", "alto", f"Cobre parcela certificada de outro titular ({', '.join(toc.parcela)})", ha=ha, pct=ha / area * 100, base=VERSOES["SIGEF"])
        proprio = sigef[(sigef.titular_doc == r.documento) & sigef.intersects(g)]
        if len(proprio):
            razao = area / (proprio.area.sum() / 1e4)
            if not .9 <= razao <= 1.1:
                col.add(im, "FUN-02", "medio", f"Área do CAR é {razao:.2f}× a da parcela certificada do mesmo titular", base=VERSOES["SIGEF"])
        # FUN-03
        ha, toc = sobreposicao(g, cnfp, lambda c: c.tipo == "B")
        if ha:
            if bool(r.matriculado):
                col.add(im, "FUN-03", "alto", f"Sobre floresta pública não destinada ({toc.nome.iloc[0]}), mas com matrícula", ha=ha, pct=ha / area * 100,
                        base=VERSOES["CNFP"], excecao="MCR 2-9-15: imóvel matriculado")
            else:
                col.add(im, "FUN-03", "impeditivo", f"Sobre floresta pública não destinada ({toc.nome.iloc[0]})", ha=ha, pct=ha / area * 100, base=VERSOES["CNFP"])
        # FUN-04
        ha, toc = sobreposicao(g, pa) if r.tipo_imovel != "AST" else (0.0, None)
        if ha:
            pct = ha / area * 100
            col.add(im, "FUN-04", "alto" if pct >= 5 else "medio", f"Sobreposição com {toc.nome.iloc[0]}", ha=ha, pct=pct, base=VERSOES["INCRA"])
        # SOC-01
        dg = digitos(r.documento)
        if dg in docs_mte:
            reg = mte[mte.cpf_cnpj == docs_mte[dg]].iloc[0]
            col.add(im, "SOC-01", "impeditivo", f"Proprietário consta no Cadastro de Empregadores (inclusão em {reg.inclusao})", data=reg.inclusao, base=VERSOES["MTE"])
        elif len(dg) == 14 and any(len(d) == 14 and d[:8] == dg[:8] for d in docs_mte):
            col.add(im, "SOC-01", "alto", "Mesma raiz de CNPJ de um empregador do Cadastro (revisão manual)", base=VERSOES["MTE"])
        # SOC-02
        ha, toc = sobreposicao(g, ti)
        if ha:
            for _, t0 in toc.iterrows():
                nivel = "impeditivo" if t0.fase in ("homologada", "regularizada", "reserva indígena") and not r.proponente_indigena else "alto"
                col.add(im, "SOC-02", nivel, f"Sobreposição com {t0.terra_indigena} (fase: {t0.fase})", ha=t0.ha_sobreposto, pct=t0.ha_sobreposto / area * 100, base=VERSOES["FUNAI"])
        elif ti.distance(g).min() <= 10_000:
            col.add(im, "SOC-02", "baixo", f"A {ti.distance(g).min() / 1000:.1f} km de uma terra indígena (sem sobreposição)", base=VERSOES["FUNAI"])
        # SOC-03
        ha, toc = sobreposicao(g, quil)
        if ha:
            for _, q in toc.iterrows():
                nivel = "impeditivo" if q.status in ("titulado", "titulo_parcial") and not r.proponente_quilombola else "alto"
                col.add(im, "SOC-03", nivel, f"Sobreposição com {q.territorio} ({q.status.replace('_', ' ')})", ha=q.ha_sobreposto, pct=q.ha_sobreposto / area * 100, base=VERSOES["INCRA"])
        # AMB-01
        ha, toc = sobreposicao(g, uc)
        if ha:
            for _, u in toc.iterrows():
                # MCR 2-9-6: em UC de domínio público, a vedação só vale depois de concluída a regularização fundiária
                if u.dominio_publico and not u.regularizacao_concluida:
                    nivel, obs = "alto", "domínio público com regularização fundiária pendente (risco de desapropriação)"
                elif u.grupo == "PI" or u.get("atividade_conforme_plano_manejo") is False:
                    nivel, obs = "impeditivo", "proteção integral" if u.grupo == "PI" else "atividade em desacordo com o plano de manejo"
                else:
                    nivel, obs = "alto", "uso sustentável: comprovar conformidade com o plano de manejo"
                col.add(im, "AMB-01", nivel, f"Dentro de {u.nome} ({obs})", ha=u.ha_sobreposto, pct=u.ha_sobreposto / area * 100, base=VERSOES["CNUC"])
        elif uc.distance(g).min() <= 3000:
            col.add(im, "AMB-01", "baixo", f"A {uc.distance(g).min() / 1000:.1f} km de uma unidade de conservação", base=VERSOES["CNUC"])
        # AMB-04 (antes do AMB-02, que depende dele para a exceção)
        partes = tip[tip.intersects(g)]
        rl_exig = float(sum(p.rl_pct / 100 * p.geometry.intersection(g).area / 1e4 for p in partes.itertuples()))
        v08, v26 = nat08[k], nat26[k]
        if mf <= 4 and v08 < rl_exig:   # Lei 12.651/2012, art. 67: RL = vegetação existente em 22/07/2008
            rl_exig = v08
        deficit = rl_exig - v26
        amb04 = False
        if deficit >= 1 and deficit >= .05 * rl_exig:
            pos2008 = v08 >= rl_exig > v26
            col.add(im, "AMB-04", "alto" if pos2008 else "medio",
                    f"Reserva Legal: exige {rl_exig:,.0f} ha, tem {v26:,.0f} ha de vegetação nativa"
                    + (" (parte do déficit é de conversão após 22/07/2008)" if pos2008 else " (déficit anterior a 2008, área consolidada)"),
                    ha=deficit, pct=deficit / area * 100, base=VERSOES["USO"])
            amb04 = True
        # AMB-05
        amb05 = False
        if app_antr[k] >= AREA_MIN_HA:
            novo = app_novo[k] >= AREA_MIN_HA
            faixa = 5 if mf <= 1 else 8 if mf <= 2 else 15 if mf <= 4 else 20
            col.add(im, "AMB-05", "alto" if novo else "medio",
                    f"{app_antr[k]:.1f} ha de pasto ou lavoura em APP de rio ou nascente"
                    + (f"; {app_novo[k]:.1f} ha convertidos após 22/07/2008" if novo else f"; uso consolidado, recompor faixa mínima de {faixa} m"),
                    ha=app_antr[k], pct=app_antr[k] / area * 100, base=VERSOES["USO"])
            amb05 = True
        # AMB-02
        _, toc = sobreposicao(g, emb)
        docs = termos[(termos.documento == r.documento) & (~termos.desembargado)]
        vistos = set(toc.termo) if len(toc) else set()
        cands = [(t0, t0.ha_sobreposto) for _, t0 in toc.iterrows()] + [(t0, 0.0) for _, t0 in docs.iterrows() if t0.termo not in vistos]
        for t0, ha_e in cands:
            pct_e = ha_e / area * 100
            if t0.orgao == "IBAMA" and "uso econômico" in t0.motivo:
                limite_area = pd.Timestamp(t0.data_embargo) < pd.Timestamp("2025-01-02") or ha_e <= min(.05 * area, 20)
                exc_ok = (ha_e > 0 and bool(t0.multas_pagas) and bool(t0.projeto_recuperacao_protocolado) and bool(t0.area_isolada)
                          and not bool(t0.get("auto_descumprimento", False)) and r.situacao == "AT" and r.condicao == "Aguardando análise"
                          and not amb04 and not amb05 and pct_e <= 5 and limite_area)
                col.add(im, "AMB-02", "impeditivo", f"Embargo {t0.orgao} {t0.termo}: {t0.motivo}" + ("" if ha_e else " (localizado pelo documento do proprietário)"),
                        ha=ha_e or None, pct=pct_e if ha_e else None, data=t0.data_embargo, base=VERSOES["IBAMA"],
                        excecao="MCR 2-9-12: exceção transitória até 30/06/2027" if exc_ok else "")
            else:
                col.add(im, "AMB-02", "alto", f"Embargo {t0.orgao} {t0.termo}: {t0.motivo}", ha=ha_e or None, pct=pct_e if ha_e else None,
                        data=t0.data_embargo, base=VERSOES["IBAMA"])
        # AMB-03
        rec = prodes[(prodes.ano >= 2020) & prodes.intersects(g)]
        ha, toc = sobreposicao(g, rec)
        if ha >= 1:
            anos = ", ".join(str(a) for a in sorted(toc.ano.unique()))
            col.add(im, "AMB-03", "alto", f"{ha:.1f} ha suprimidos após 31/07/2019 (PRODES {anos}); verificação exigível no crédito rural a partir de "
                    f"{pd.Timestamp(data_exigivel_mcr(mf, r.tipo_imovel == 'AST')).strftime('%d/%m/%Y')}", ha=ha, pct=ha / area * 100,
                    data=str(toc.data_deteccao.max().date()), base=VERSOES["PRODES"])
        # CLM-01
        cand = perda_eudr[perda_eudr.intersects(g)]
        ha = cand.geometry.buffer(-TOL_BORDA_M).union_all().intersection(g).area / 1e4 if len(cand) else 0.0
        if ha >= .5:
            col.add(im, "CLM-01", "alto", f"{ha:.1f} ha de desmatamento após 31/12/2020 (data de corte do EUDR), por PRODES e alertas", ha=ha,
                    pct=ha / area * 100, data=str(cand.data_deteccao.max().date()), base=VERSOES["PRODES"] + " + " + VERSOES["ALERTAS"])
        # CLM-02
        rec12 = alertas[alertas.data_deteccao >= hoje - pd.DateOffset(months=12)]
        ha, toc = sobreposicao(g, rec12)
        if ha >= 1:
            col.add(im, "CLM-02", "alto", f"{len(toc)} alerta(s) nos últimos 12 meses ({', '.join(sorted(set(toc.fonte)))})", ha=ha, pct=ha / area * 100,
                    data=str(toc.data_deteccao.max().date()), base=VERSOES["ALERTAS"])
        else:
            antigos = alertas[(alertas.data_deteccao < hoje - pd.DateOffset(months=12)) & (alertas.data_deteccao >= hoje - pd.DateOffset(months=24))]
            ha2, toc2 = sobreposicao(g, antigos)
            if ha2 >= 1 and not prodes.intersects(toc2.union_all()).any():
                col.add(im, "CLM-02", "medio", "Alerta entre 12 e 24 meses, ainda não confirmado pelo PRODES", ha=ha2, base=VERSOES["ALERTAS"])
        cart.loc[k, ["rl_exigida_ha", "veg_nativa_2008_ha", "veg_nativa_2026_ha", "app_antropica_ha"]] = [round(rl_exig, 1), round(v08, 1), round(v26, 1), round(app_antr[k], 2)]

    band = pd.DataFrame(col.linhas)
    # uma bandeira por checagem e imóvel (a mais grave)
    band["ordem"] = band.nivel.map({n: i for i, n in enumerate(NIVEIS)})
    band = band.sort_values(["imovel", "codigo", "ordem"]).drop_duplicates(["imovel", "codigo"]).drop(columns="ordem")
    for p in PERFIS:
        band[f"nivel_{p}"] = band.apply(lambda b: nivel_no_perfil(b, p), axis=1)
        band[f"excecao_{p}"] = band.excecao.fillna("") if p in ("banco", "comprador") else ""
    return cart, band


def resumir(cart, band, pesos=PESOS):
    linhas = []
    for _, r in cart.iterrows():
        b = band[band.imovel == r.id]
        lin = {"id": r.id, "cod_imovel": r.cod_imovel, "municipio": r.municipio, "area_ha": r.get("area_calc_ha"), "modulos_fiscais": r.get("modulos_fiscais"),
               "n_bandeiras": len(b)}
        for p in PERFIS:
            bands = list(zip(b[f"nivel_{p}"], b[f"excecao_{p}"].fillna("")))
            if any(x == "impeditivo" for x, _ in bands):
                v, pts = veredito(bands)
            else:
                pts = min(100, sum(pesos[x] for x, _ in bands))
                v = "Risco baixo" if pts < 15 else ("Risco médio" if pts < 40 else "Risco alto")
            lin[f"veredito_{p}"], lin[f"pontos_{p}"] = v, pts
        linhas.append(lin)
    return pd.DataFrame(linhas)


# ------------------------------------------------------------------ figuras
COR_V = {"Não recomendado": "#dc3c3d", "Risco alto": "#f18a59", "Risco médio": "#fbb315", "Risco baixo": "#0aac23"}
COR_N = {"impeditivo": "#dc3c3d", "alto": "#f18a59", "medio": "#fbb315", "baixo": "#9fb3a6"}
TINTA, TINTA2 = "#15241C", "#4B5A50"


def classe_v(v):
    return "Não recomendado" if v.startswith("Não") else v


def figuras(cart, res, band):
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#B7B09B", "axes.labelcolor": TINTA2, "xtick.color": TINTA2, "ytick.color": TINTA2})
    car = ler("car_imoveis.gpkg")
    camadas = [("unidades_conservacao.gpkg", "#2f7d4f", "UC"), ("terras_indigenas.gpkg", "#8E4420", "TI"), ("quilombolas.gpkg", "#6E5410", "Quilombo"),
               ("cnfp_florestas_publicas.gpkg", "#1E5A70", "Floresta pública"), ("assentamentos.gpkg", "#6a4ce2", "Assentamento")]
    fig, ax = plt.subplots(figsize=(10, 8.4))
    car.plot(ax=ax, facecolor="none", edgecolor="#cfc8b4", linewidth=.5)
    g = cart.merge(res[["id", "veredito_banco"]], on="id")
    g["classe"] = g.veredito_banco.map(classe_v)
    for c, cor in COR_V.items():
        s = g[g.classe == c]
        if len(s):
            s.plot(ax=ax, color=cor, alpha=.55, edgecolor="white", linewidth=.8)
    for arq, cor, _ in camadas:
        ler(arq).plot(ax=ax, facecolor="none", edgecolor=cor, linewidth=1.6, linestyle="--")
    ler("embargos.gpkg").plot(ax=ax, facecolor="none", edgecolor=TINTA, hatch="////", linewidth=.8)
    ler("hidrografia.gpkg").plot(ax=ax, color="#5FA8D3", linewidth=1.4)
    for _, r in g.iterrows():
        p = r.geometry.representative_point()
        ax.annotate(r.id[-2:], (p.x, p.y), ha="center", va="center", fontsize=6.5, color=TINTA)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    ax.annotate("N", xy=(x1 - 2500, y1 - 2500), xytext=(x1 - 2500, y1 - 7000), ha="center", fontsize=11, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=TINTA, lw=1.6))
    ax.plot([x0 + 2000, x0 + 12000], [y0 + 2000, y0 + 2000], color=TINTA, lw=3)
    ax.text(x0 + 7000, y0 + 2800, "10 km", ha="center", fontsize=8, color=TINTA)
    ax.set_axis_off()
    leg = [Patch(color=c, alpha=.6, label=k) for k, c in COR_V.items()]
    leg += [Patch(facecolor="none", edgecolor=c, linestyle="--", label=n) for _, c, n in camadas]
    leg += [Patch(facecolor="none", edgecolor=TINTA, hatch="////", label="Embargo")]
    ax.legend(handles=leg, loc="upper left", bbox_to_anchor=(0, -.01), ncol=4, frameon=False, fontsize=8)
    ax.set_title("Carteira de 60 imóveis · perfil banco (crédito rural)", loc="left", fontsize=13, color=TINTA, fontweight="bold")
    fig.savefig(OUT / "mapa_carteira.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # frequência por checagem e nível (perfil banco)
    tab = band.pivot_table(index=["codigo", "checagem"], columns="nivel_banco", values="imovel", aggfunc="count", fill_value=0)
    tab = tab.reindex(columns=NIVEIS, fill_value=0)
    tab["total"] = tab.sum(axis=1)
    tab = tab.sort_values("total")
    fig, ax = plt.subplots(figsize=(10, 6))
    esq = np.zeros(len(tab))
    rot = [f"{c} · {n.split(' (')[0]}" for c, n in tab.index]
    for nv in NIVEIS:
        ax.barh(rot, tab[nv], left=esq, color=COR_N[nv], edgecolor="white", linewidth=1.5, label=nv.replace("medio", "médio"))
        esq += tab[nv].values
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("imóveis com bandeira")
    ax.tick_params(axis="y", labelsize=8)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Bandeiras por checagem (perfil banco)", loc="left", fontsize=13, color=TINTA, fontweight="bold")
    fig.savefig(OUT / "bandeiras_por_checagem.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-analise", default="2026-11-29")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    cart, band = checar(a.data_analise)
    res = resumir(cart, band)
    band.to_csv(OUT / "bandeiras.csv", index=False)
    res.to_csv(OUT / "imoveis_resultado.csv", index=False)
    cart.drop(columns="geometry").to_csv(OUT / "imoveis_atributos.csv", index=False)
    figuras(cart, res, band)

    # sensibilidade dos pesos
    sens = []
    for nome, p in [("20/8/2", {"alto": 20, "medio": 8, "baixo": 2}), ("25/10/2 (padrão)", PESOS), ("30/12/3", {"alto": 30, "medio": 12, "baixo": 3})]:
        r = resumir(cart, band, p)
        sens.append({"pesos": nome, **r.veredito_banco.map(classe_v).value_counts().to_dict()})
    sens = pd.DataFrame(sens).fillna(0)
    sens.to_csv(OUT / "sensibilidade_pesos.csv", index=False)

    print(f"{len(res)} imóveis · {len(band)} bandeiras em {band.codigo.nunique()} checagens")
    for p in ("banco", "trader", "carbono", "comprador"):
        print(f"  {p:9s}", res[f"veredito_{p}"].map(classe_v).value_counts().reindex(list(COR_V), fill_value=0).to_dict())
    print("Sensibilidade dos pesos (perfil banco):")
    print(sens.to_string(index=False))


if __name__ == "__main__":
    main()
