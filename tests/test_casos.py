"""Confere se cada caso plantado pelo gerador dispara a checagem e o nível esperados.

Uso:  python src/gerar_dados.py && python src/diligencia.py && python -m pytest -q
"""
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]

# caso -> (checagem, níveis esperados na ordem em que o gerador planta os imóveis)
ESPERADO = {
    "car_cancelado": ("CAD-01", ["impeditivo"]),
    "car_suspenso": ("CAD-01", ["impeditivo"]),
    "area_divergente": ("CAD-02", ["medio", "alto", "alto"]),
    "car_sobreposto": ("FUN-01", ["medio", "alto", "alto"]),
    "sigef_terceiro": ("FUN-02", ["alto", "alto"]),
    "fpb": ("FUN-03", ["impeditivo", "alto"]),
    "assentamento": ("FUN-04", ["alto"]),
    "lista_mte": ("SOC-01", ["impeditivo", "impeditivo"]),
    "terra_indigena": ("SOC-02", ["impeditivo", "alto"]),
    "quilombo": ("SOC-03", ["impeditivo", "alto"]),
    "uc": ("AMB-01", ["impeditivo", "alto", "alto"]),
    "desmat_pos2019": ("AMB-03", ["alto", "alto", "alto"]),
    "desmat_2020": ("AMB-03", ["alto"]),
    "app_rio": ("AMB-05", ["medio", "alto"]),
    "rl_deficit": ("AMB-04", ["medio", "alto"]),
    "alerta_recente": ("CLM-02", ["alto", "alto"]),
    "embargo": ("AMB-02", ["impeditivo", "alto", "alto", "impeditivo"]),
    "embargo_sem_poligono": ("AMB-02", ["impeditivo"]),
}


@pytest.fixture(scope="module")
def dados():
    casos = pd.read_csv(RAIZ / "data" / "casos_plantados.csv")
    ids = pd.read_csv(RAIZ / "outputs" / "imoveis_atributos.csv")[["id", "cod_imovel"]]
    band = pd.read_csv(RAIZ / "outputs" / "bandeiras.csv")
    return casos.merge(ids, on="cod_imovel"), band


@pytest.mark.parametrize("caso", list(ESPERADO))
def test_caso_plantado(dados, caso):
    casos, band = dados
    codigo, niveis = ESPERADO[caso]
    imoveis = casos[casos.caso == caso].id.tolist()
    assert len(imoveis) == len(niveis), f"{caso}: {len(imoveis)} imóveis plantados"
    for im, nivel in zip(imoveis, niveis):
        b = band[(band.imovel == im) & (band.codigo == codigo)]
        assert len(b) == 1, f"{caso}: {im} sem bandeira {codigo}"
        assert b.nivel.iloc[0] == nivel, f"{caso}: {im} deu {b.nivel.iloc[0]}, esperado {nivel}"


def test_excecao_embargo(dados):
    """O 4º embargo plantado tem multa paga, recuperação protocolada e área isolada: exceção MCR 2-9-12 no perfil banco."""
    casos, band = dados
    im = casos[casos.caso == "embargo"].id.tolist()[3]
    b = band[(band.imovel == im) & (band.codigo == "AMB-02")].iloc[0]
    assert str(b.excecao_banco).startswith("MCR 2-9-12")
    assert pd.isna(b.excecao_carbono) or b.excecao_carbono == ""


def test_perfil_trader_bloqueia_eudr(dados):
    _, band = dados
    eudr = band[band.codigo == "CLM-01"]
    assert len(eudr) and (eudr.nivel_trader == "impeditivo").all() and (eudr.nivel_banco == "alto").all()
