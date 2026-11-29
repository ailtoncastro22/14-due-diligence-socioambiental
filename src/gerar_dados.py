"""Gera dados SINTÉTICOS para a due diligence socioambiental de imóveis rurais.

A região imita uma faixa de transição floresta/cerrado na Amazônia Legal (MT). Todas as camadas
seguem o esquema das bases reais (SICAR, SIGEF, CNFP, INCRA, Funai, CNUC, Ibama, PRODES, DETER,
MapBiomas, Cadastro de Empregadores do MTE), mas nomes, documentos e geometrias são fictícios.
Os documentos dos proprietários usam o formato "FIC-..." de propósito, para nunca coincidir com um
CPF/CNPJ real.

Casos são "plantados" em alguns imóveis da carteira para que cada uma das 16 checagens dispare.

Uso:  python src/gerar_dados.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely import voronoi_polygons
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

RNG = np.random.default_rng(2919)  # MCR 2-9-19
BASE = Path(__file__).resolve().parents[1] / "data"
ALBERS = "+proj=aea +lat_0=-12 +lon_0=-54 +lat_1=-2 +lat_2=-22 +x_0=5000000 +y_0=10000000 +ellps=GRS80 +units=m +no_defs"
SIRGAS = "EPSG:4674"
X0, Y0, W, H = 4_790_000, 10_030_000, 80_000, 64_000   # ~ -55,9° / -11,7° (norte do MT)
RES = 50                                                # pixel dos rasters de uso do solo (m)
NATIVA, PASTO, AGRI, AGUA = 1, 3, 4, 5


def mancha(x, y, area_ha, alongar=1.0):
    r = np.sqrt(area_ha * 1e4 / np.pi)
    partes = [Point(x + RNG.normal(0, r * .45), y + RNG.normal(0, r * .45)).buffer(r * RNG.uniform(.5, .8)) for _ in range(RNG.integers(3, 6))]
    g = scale(unary_union(partes), RNG.uniform(.8, 1.3) * alongar, 1, origin="centroid")
    return rotate(g, RNG.uniform(0, 180), origin="centroid").simplify(8)


def poligono(cx, cy, raio, n=14, irr=.22):
    ang = np.sort(RNG.uniform(0, 2 * np.pi, n))
    rr = raio * (1 + irr * RNG.uniform(-1, 1, n))
    return Polygon(zip(cx + rr * np.cos(ang), cy + rr * np.sin(ang))).buffer(300).buffer(-300)


def salvar(gdf, nome):
    gdf.set_crs(ALBERS, allow_override=True).to_crs(SIRGAS).to_file(BASE / nome)


def main():
    BASE.mkdir(exist_ok=True)
    regiao = box(X0, Y0, X0 + W, Y0 + H)

    # ---------------- municípios e tipologia vegetal (Amazônia Legal: floresta 80% / cerrado 35%)
    meio = X0 + W * .52
    mun = gpd.GeoDataFrame({"municipio": ["Nova Aurora do Norte", "São Bento do Teles", "Campo Verde do Xingu"],
                            "uf": "MT", "modulo_fiscal_ha": [100, 90, 80]},
                           geometry=[box(X0, Y0 + H * .45, meio, Y0 + H), box(meio, Y0 + H * .45, X0 + W, Y0 + H), box(X0, Y0, X0 + W, Y0 + H * .45)])
    fronteira = LineString([(X0, Y0 + H * .42), (X0 + W * .3, Y0 + H * .5), (X0 + W * .65, Y0 + H * .38), (X0 + W, Y0 + H * .47)])
    norte = Polygon(list(fronteira.coords) + [(X0 + W, Y0 + H), (X0, Y0 + H)])
    tipologia = gpd.GeoDataFrame({"tipologia": ["floresta", "cerrado"], "amazonia_legal": True,
                                  "rl_pct": [80, 35]}, geometry=[norte, regiao.difference(norte)])

    # ---------------- hidrografia (largura define a APP) e nascentes
    rios = gpd.GeoDataFrame({"nome": ["Rio Taquaruçu", "Córrego Fundo", "Córrego Seco", "Rio Branco do Norte"],
                             "largura_m": [60, 8, 6, 25]}, geometry=[
        LineString([(X0, Y0 + H * .7), (X0 + W * .3, Y0 + H * .62), (X0 + W * .55, Y0 + H * .66), (X0 + W, Y0 + H * .58)]),
        LineString([(X0 + W * .2, Y0 + H), (X0 + W * .25, Y0 + H * .8), (X0 + W * .3, Y0 + H * .63)]),
        LineString([(X0 + W * .6, Y0), (X0 + W * .62, Y0 + H * .3), (X0 + W * .55, Y0 + H * .66)]),
        LineString([(X0 + W * .82, Y0 + H), (X0 + W * .78, Y0 + H * .75), (X0 + W * .8, Y0 + H * .59)])])
    nascentes = gpd.GeoDataFrame(geometry=gpd.points_from_xy(RNG.uniform(X0, X0 + W, 30), RNG.uniform(Y0, Y0 + H, 30)))

    # ---------------- imóveis rurais (CAR)
    pts = MultiPoint(list(zip(RNG.uniform(X0, X0 + W, 150), RNG.uniform(Y0, Y0 + H, 150))))
    cel = [c.intersection(regiao).buffer(-12) for c in voronoi_polygons(pts, extend_to=regiao).geoms]
    car = gpd.GeoDataFrame(geometry=[c for c in cel if c.area > 50e4])
    n = len(car)
    car["cod_imovel"] = [f"MT-5100000-{RNG.bytes(16).hex().upper()}" for _ in range(n)]
    car["situacao"] = RNG.choice(["AT", "PE"], n, p=[.88, .12])
    car["condicao"] = np.where(car.situacao == "AT", RNG.choice(["Aguardando análise", "Analisado, sem pendências"], n, p=[.7, .3]),
                               "Pendente de documentos do proprietário")
    car["tipo_imovel"] = "IRU"
    car["proprietario"] = [f"Proprietário Fictício {i:03d}" for i in range(n)]
    car["documento"] = [f"FIC-{RNG.integers(10**8, 10**9)}" for _ in range(n)]
    car["proponente_indigena"] = False
    car["proponente_quilombola"] = False
    car = gpd.sjoin(car, mun[["municipio", "modulo_fiscal_ha", "geometry"]], predicate="intersects", how="left").drop_duplicates("cod_imovel").drop(columns="index_right")
    car["num_area"] = (car.area / 1e4 * RNG.normal(1, .012, len(car))).round(2)

    # carteira: 60 imóveis analisados (o resto serve de vizinhança)
    carteira = car.sample(60, random_state=3).copy()
    ids = carteira.cod_imovel.tolist()
    alvo = iter(carteira.index.tolist())
    caso = {}

    reserva = []

    def plantar(nome, k=1, cond=None):
        """Reserva k imóveis da carteira para um caso; `cond` filtra (ex.: imóvel cortado por rio)."""
        esc = []
        for i in [j for j in reserva if cond is None or cond(j)][:k]:
            reserva.remove(i)
            esc.append(i)
        while len(esc) < k:
            i = next(alvo)
            (esc if cond is None or cond(i) else reserva).append(i)
        caso[nome] = esc
        return esc

    # CAD-01: situação do cadastro
    for i in plantar("car_cancelado"): car.loc[i, ["situacao", "condicao"]] = ["CA", "Cancelado por decisão administrativa"]
    for i in plantar("car_suspenso"): car.loc[i, ["situacao", "condicao"]] = ["SU", "Suspenso por sobreposição com área protegida"]
    # CAD-02: área declarada divergente
    for i, f in zip(plantar("area_divergente", 3), [1.09, 1.27, 0.78]):
        car.loc[i, "num_area"] = round(car.loc[i].geometry.area / 1e4 * f, 2)

    extras = []
    # FUN-01: outros CARs sobrepostos (parcial e duplicado)
    for i, frac in zip(plantar("car_sobreposto", 3), [.06, .25, .97]):
        g = car.loc[i].geometry
        if frac > .9:
            sob = g.buffer(-30)
        else:
            c = g.representative_point()
            sob = Point(c.x, c.y).buffer(np.sqrt(frac * g.area / np.pi) * 1.15).intersection(g.buffer(400))
        extras.append({"geometry": sob, "cod_imovel": f"MT-5100000-{RNG.bytes(16).hex().upper()}", "situacao": "PE",
                       "condicao": "Pendente de documentos do proprietário", "tipo_imovel": "IRU", "proprietario": "Declarante Fictício Sobreposto",
                       "documento": f"FIC-{RNG.integers(10**8, 10**9)}", "proponente_indigena": False, "proponente_quilombola": False,
                       "municipio": car.loc[i, "municipio"], "modulo_fiscal_ha": car.loc[i, "modulo_fiscal_ha"], "num_area": round(sob.area / 1e4, 2)})
    ext = gpd.GeoDataFrame(extras)
    ext.index = range(car.index.max() + 1, car.index.max() + 1 + len(ext))
    car = pd.concat([car, ext])

    # FUN-02: SIGEF (mesmo titular, quase igual) e parcela de outro titular invadida
    sigef = []
    for i, r in car.loc[car.index.isin(carteira.index)].iterrows():
        if RNG.random() < .7:
            sigef.append({"parcela": f"SIGEF-{RNG.bytes(6).hex().upper()}", "titular_doc": r.documento, "data_certificacao": f"20{RNG.integers(14, 26)}-0{RNG.integers(1, 10)}-15",
                          "geometry": r.geometry.buffer(RNG.uniform(-60, 60))})
    for i in plantar("sigef_terceiro", 2):
        g = car.loc[i].geometry
        c = g.exterior.interpolate(RNG.uniform(0, 1), normalized=True)
        ret = poligono(c.x, c.y, np.sqrt(2 * .12 * g.area / np.pi), irr=.1)
        sigef.append({"parcela": f"SIGEF-{RNG.bytes(6).hex().upper()}", "titular_doc": f"FIC-{RNG.integers(10**8, 10**9)}", "data_certificacao": "2019-06-10",
                      "geometry": ret})
    sigef = gpd.GeoDataFrame(sigef)

    def sobre(idx, frac):
        """Polígono irregular centrado na divisa do imóvel idx, cobrindo ~frac da área dele (metade fica de fora)."""
        g = car.loc[idx].geometry
        c = g.exterior.interpolate(RNG.uniform(0, 1), normalized=True)
        rr = np.sqrt(2 * frac * g.area / np.pi)
        return poligono(c.x, c.y, rr, irr=.15)

    # FUN-03: floresta pública tipo B (um caso com exceção: matrícula)
    i_fpb, i_fpb_exc = plantar("fpb", 2)
    car.loc[i_fpb_exc, "matriculado"] = True
    cnfp = gpd.GeoDataFrame({"nome": ["Gleba Federal Rio Taquaruçu", "Gleba Estadual Serra Azul"], "tipo": ["B", "B"], "governo": ["Federal", "Estadual"]},
                            geometry=[sobre(i_fpb, .3), sobre(i_fpb_exc, .2)])
    car["matriculado"] = car.get("matriculado", False)
    car["matriculado"] = car["matriculado"].fillna(False).astype(bool)

    # FUN-04: assentamento
    (i_pa,) = plantar("assentamento")
    assent = gpd.GeoDataFrame({"nome": ["PA Nova Esperança"], "cod_sipra": ["MT0000"], "familias": [214]}, geometry=[sobre(i_pa, .12)])

    # SOC-01: lista do MTE (2 documentos exatos)
    i_mte = plantar("lista_mte", 2)
    mte = pd.DataFrame({"id": [101, 102, 103], "ano_acao_fiscal": [2023, 2024, 2025], "uf": "MT",
                        "empregador": ["Proprietário Fictício (lista)", "Proprietário Fictício (lista)", "Empresa Agropecuária Fictícia Ltda."],
                        "cpf_cnpj": [car.loc[i_mte[0], "documento"], car.loc[i_mte[1], "documento"], "FIC-999000111"],
                        "estabelecimento": ["Fazenda fictícia", "Fazenda fictícia", "Fazenda fictícia"], "trabalhadores": [7, 12, 4],
                        "cnae": ["0151-2/01", "0151-2/01", "0115-6/00"], "inclusao": ["2025-04-07", "2025-10-06", "2026-10-06"]})

    # SOC-02: terra indígena (homologada) e em estudo
    i_ti, i_ti_est = plantar("terra_indigena", 2)
    ti = gpd.GeoDataFrame({"terra_indigena": ["TI Rio Formoso", "TI Morro Alto"], "etnia": ["fictícia", "fictícia"],
                           "fase": ["homologada", "em estudo"]}, geometry=[sobre(i_ti, .18), sobre(i_ti_est, .1)])
    # SOC-03: quilombo titulado e em processo
    i_q, i_q2 = plantar("quilombo", 2)
    quil = gpd.GeoDataFrame({"territorio": ["Comunidade Quilombola Água Limpa", "Comunidade Quilombola Pedra Preta"],
                             "status": ["titulado", "em_processo"]}, geometry=[sobre(i_q, .15), sobre(i_q2, .1)])
    # AMB-01: unidades de conservação
    i_pi, i_apa, i_flona = plantar("uc", 3)
    uc = gpd.GeoDataFrame({"nome": ["Parque Estadual Serra do Mirante", "APA do Rio Taquaruçu", "Floresta Nacional do Juruena Novo"],
                           "grupo": ["PI", "US", "US"], "categoria": ["Parque", "Área de Proteção Ambiental", "Floresta Nacional"],
                           "dominio_publico": [True, False, True], "regularizacao_concluida": [True, False, False]},
                          geometry=[sobre(i_pi, .15), sobre(i_apa, .5), sobre(i_flona, .2)])

    # ---------------- uso do solo: vegetação nativa original, conversões datadas
    w, h = W // RES, H // RES
    tr = from_origin(X0, Y0 + H, RES, RES)
    nativa = np.ones((h, w), dtype="uint8") * NATIVA
    agua_m = rasterize([(g.buffer(max(15, r.largura_m / 2)), 1) for g, r in zip(rios.geometry, rios.itertuples())], out_shape=(h, w), transform=tr)
    convs = []
    for _ in range(330):   # desmatamento histórico espalhado, mais perto de estradas/rios
        x, y = RNG.uniform(X0, X0 + W), RNG.uniform(Y0, Y0 + H)
        ano = int(RNG.choice(np.arange(1995, 2027), p=np.r_[np.full(14, 3.2), np.full(18, 1)] / np.r_[np.full(14, 3.2), np.full(18, 1)].sum()))
        convs.append((ano, mancha(x, y, RNG.lognormal(4.3, .9))))
    # casos plantados: desmatamento recente (pós-2019, pós-2020) e alertas
    for i in plantar("desmat_pos2019", 3):
        c = car.loc[i].geometry.representative_point()
        convs.append((int(RNG.integers(2021, 2026)), mancha(c.x, c.y, RNG.uniform(25, 90))))
    for i in plantar("desmat_2020", 1):   # ano PRODES 2020 (ago/2019–jul/2020): pega MCR 2-9-17, não EUDR
        c = car.loc[i].geometry.representative_point()
        convs.append((2020, mancha(c.x, c.y, 40)))
    # APP: uso antrópico na beira do rio, consolidado (até 2008) e novo
    corta_rio = lambda j: any(car.loc[j].geometry.intersects(r) for r in rios.geometry)
    for i, ano in zip(plantar("app_rio", 2, corta_rio), [2003, 2015]):
        g = car.loc[i].geometry
        rio = next(r for r in rios.geometry if g.intersects(r))
        p = rio.intersection(g).representative_point()
        convs.append((ano, Point(p.x, p.y).buffer(500).intersection(g.buffer(200))))
    conv = gpd.GeoDataFrame({"ano": [a for a, _ in convs]}, geometry=[g for _, g in convs])
    conv = conv[~conv.is_empty & conv.is_valid]

    def cobertura(ate):
        r = nativa.copy()
        sel = conv[conv.ano <= ate]
        if len(sel):
            m = rasterize([(g, 1) for g in sel.geometry], out_shape=(h, w), transform=tr)
            uso = np.where(RNG.random((h, w)) < .25, AGRI, PASTO).astype("uint8")
            r[m == 1] = uso[m == 1]
        r[agua_m == 1] = AGUA
        return r

    # RL em déficit: um imóvel quase todo aberto antes de 2008 (consolidado) e outro aberto depois
    for i, ano in zip(plantar("rl_deficit", 2), [2005, 2014]):
        g = car.loc[i].geometry
        conv.loc[conv.index.max() + 1] = [ano, g.buffer(-200)]   # converte quase todo o imóvel
    usos = {}
    for ano in (2008, 2019, 2020, 2026):
        usos[ano] = cobertura(ano)
    for ano, r in usos.items():
        with rasterio.open(BASE / f"uso_solo_{ano}.tif", "w", driver="GTiff", width=w, height=h, count=1, dtype="uint8",
                           crs=ALBERS, transform=tr, compress="lzw") as dst:
            dst.write(r, 1)

    # PRODES: conversões a partir de 2008 com data de detecção (ano PRODES = ago do ano anterior a jul do ano)
    prodes = conv[conv.ano >= 2008].copy()
    prodes["data_deteccao"] = [str((pd.Timestamp(a - 1, 8, 1) + pd.Timedelta(days=int(RNG.integers(0, 364)))).date()) for a in prodes.ano]
    prodes["classe"] = "desmatamento"

    # Alertas DETER/MapBiomas recentes (alguns ainda não no PRODES)
    al = []
    for i in plantar("alerta_recente", 2):
        c = car.loc[i].geometry.representative_point()
        al.append({"fonte": "DETER", "data_deteccao": f"2026-{RNG.integers(3, 11):02d}-{RNG.integers(1, 28):02d}", "geometry": mancha(c.x + 700, c.y - 500, 12)})
    for _, r in prodes[prodes.ano >= 2025].iterrows():
        al.append({"fonte": RNG.choice(["DETER", "MapBiomas Alerta"]), "data_deteccao": r.data_deteccao, "geometry": r.geometry.buffer(-20)})
    alertas = gpd.GeoDataFrame(al)
    alertas["area_ha"] = (alertas.area / 1e4).round(2)

    # AMB-02: embargos (Ibama por desmatamento, ICMBio, estadual) e um só por documento
    emb = []
    i_e1, i_e2, i_e3, i_exc = plantar("embargo", 4)
    for i, orgao, motivo in [(i_e1, "IBAMA", "uso econômico de área desmatada ilegalmente"), (i_e2, "ICMBio", "dano em zona de amortecimento"),
                             (i_e3, "SEMA-MT", "desmatamento sem autorização estadual"), (i_exc, "IBAMA", "uso econômico de área desmatada ilegalmente")]:
        c = car.loc[i].geometry.representative_point()
        tam = 18 if i == i_exc else 60
        emb.append({"termo": f"TE-{RNG.integers(100000, 999999)}", "orgao": orgao, "motivo": motivo, "documento": car.loc[i, "documento"],
                    "data_embargo": f"20{RNG.integers(18, 25)}-0{RNG.integers(1, 10)}-1{RNG.integers(0, 9)}", "desembargado": False,
                    "multas_pagas": i == i_exc, "projeto_recuperacao_protocolado": i == i_exc, "area_isolada": i == i_exc,
                    "geometry": mancha(c.x - 400, c.y + 300, tam)})
    (i_doc,) = plantar("embargo_sem_poligono")
    emb.append({"termo": f"TE-{RNG.integers(100000, 999999)}", "orgao": "IBAMA", "motivo": "uso econômico de área desmatada ilegalmente",
                "documento": car.loc[i_doc, "documento"], "data_embargo": "2022-03-14", "desembargado": False, "multas_pagas": False,
                "projeto_recuperacao_protocolado": False, "area_isolada": False, "geometry": None})
    embargos = gpd.GeoDataFrame(emb, geometry="geometry")

    # ---------------- salvar
    car["carteira"] = car.cod_imovel.isin(ids)
    for nome, g in [("car_imoveis.gpkg", car), ("sigef_parcelas.gpkg", sigef), ("cnfp_florestas_publicas.gpkg", cnfp),
                    ("assentamentos.gpkg", assent), ("terras_indigenas.gpkg", ti), ("quilombolas.gpkg", quil),
                    ("unidades_conservacao.gpkg", uc), ("prodes.gpkg", prodes), ("alertas.gpkg", alertas),
                    ("hidrografia.gpkg", rios), ("nascentes.gpkg", nascentes), ("tipologia_vegetal.gpkg", tipologia), ("municipios.gpkg", mun)]:
        salvar(gpd.GeoDataFrame(g, geometry="geometry"), nome)
    e_geo = embargos[embargos.geometry.notna()]
    salvar(e_geo, "embargos.gpkg")
    embargos.drop(columns="geometry").to_csv(BASE / "embargos_termos.csv", index=False)
    mte.to_csv(BASE / "cadastro_empregadores_mte.csv", index=False)
    pd.DataFrame({"cod_imovel": ids}).to_csv(BASE / "carteira.csv", index=False)
    pd.DataFrame([{"caso": k, "cod_imovel": car.loc[i, "cod_imovel"]} for k, v in caso.items() for i in v]).to_csv(BASE / "casos_plantados.csv", index=False)
    print(f"{len(car)} CARs ({len(ids)} na carteira), {len(prodes)} polígonos PRODES, {len(alertas)} alertas, {len(embargos)} embargos, {len(caso)} tipos de caso plantado")


if __name__ == "__main__":
    main()
