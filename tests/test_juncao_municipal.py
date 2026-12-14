"""Cobertura de junção municipal de ``ibge-referencia/municipios``.

O dataset existe para destravar os joins municipais das outras fontes: código de
7 dígitos (IBGE, com dígito verificador), código de 6 dígitos (o de 7 sem o
dígito: SIOPE, DATASUS e outros) e a região imediata e a intermediária. Os testes
usam a resposta gravada com os 5.571 municípios.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import polars as pl
import pytest
from quantilica.analytics.geo import calc_ibge_dv, mun_6_to_7, mun_7_to_6
from quantilica.analytics.lake import scan_dataset

from ibge_referencia_fetcher.constants import UF_CODES
from ibge_referencia_fetcher.lake import converter, localidades_frame

from .helpers import FIXTURE_FILES, load_fixture

LAKE_SOURCE = "ibge-referencia"


@pytest.fixture(scope="module")
def municipios(municipios_completo: list[dict[str, Any]]) -> pl.DataFrame:
    return localidades_frame("municipios", municipios_completo)


def test_tem_os_5571_municipios(municipios: pl.DataFrame) -> None:
    assert municipios.height == 5571
    assert municipios["municipio_id"].n_unique() == 5571


# Códigos que o IBGE publica com dígito verificador fora do algoritmo (módulo 10
# do código de 6 dígitos). São códigos oficiais e não erro de leitura: por isso o
# lake guarda o de 7 dígitos como vem e o de 6 como coluna, e a junção entre os
# dois é por igualdade, nunca por recálculo do dígito.
DV_FORA_DO_ALGORITMO = {
    "2201919",  # Bom Princípio do Piauí
    "2201988",  # Brejo do Piauí
    "2202251",  # Canavieira
    "2611533",  # Quixaba
    "3117836",  # Cônego Marinho
    "3152131",  # Ponto Chique
    "4305871",  # Coronel Barros
    "5203939",  # Buriti de Goiás
    "5203962",  # Buritinópolis
}


def test_codigo_de_7_digitos_e_o_dv_so_difere_nas_excecoes_do_ibge(
    municipios: pl.DataFrame,
) -> None:
    fora = set()
    for code in municipios["municipio_id"]:
        assert len(code) == 7 and code.isdigit()
        if calc_ibge_dv(code[:6]) != int(code[6]):
            fora.add(code)
    assert fora == DV_FORA_DO_ALGORITMO


def test_codigo_de_6_digitos_e_unico_e_e_prefixo_do_de_7(
    municipios: pl.DataFrame,
) -> None:
    """Sem colisão: o de 6 dígitos identifica um município; é o de 7 sem o dígito."""
    assert municipios["municipio_id_6"].n_unique() == 5571
    for code7, code6 in zip(
        municipios["municipio_id"], municipios["municipio_id_6"], strict=True
    ):
        assert len(code6) == 6 and code7[:6] == code6
        assert mun_7_to_6(code7) == int(code6)


def test_junta_codigo_de_6_digitos_sem_recalcular_o_dv(
    municipios: pl.DataFrame,
) -> None:
    """Um código de 6 dígitos (SIOPE, DATASUS) volta ao de 7 pela tabela, mesmo nas
    nove exceções, em que recalcular o dígito pelo Módulo 10 daria outro código."""
    externa = pl.DataFrame({"codigo_6": ["110001", "220191", "320530", "520396"]})
    juntado = externa.join(
        municipios, left_on="codigo_6", right_on="municipio_id_6", how="left"
    )
    assert juntado["municipio_id"].to_list() == [
        "1100015",
        "2201919",
        "3205309",
        "5203962",
    ]
    assert calc_ibge_dv("220191") != 9  # o Módulo 10 puro erra nas exceções


def test_mun_6_to_7_do_analytics_confere_com_a_tabela(
    municipios: pl.DataFrame,
) -> None:
    """Fora das nove exceções o ``mun_6_to_7`` concorda com a tabela em qualquer
    versão do analytics. Nas nove, o analytics com a tabela de exceções devolve o
    código oficial e o anterior recalculava o dígito; o piso do pacote admite os dois,
    então o teste aceita qualquer um e não fixa a versão."""
    for code7, code6 in zip(
        municipios["municipio_id"], municipios["municipio_id_6"], strict=True
    ):
        obtido = mun_6_to_7(code6)
        if code7 in DV_FORA_DO_ALGORITMO:
            recalculado = int(code6) * 10 + calc_ibge_dv(code6)
            assert obtido in {int(code7), recalculado}, code7
        else:
            assert obtido == int(code7), code7


def test_regiao_imediata_e_intermediaria_em_todos(municipios: pl.DataFrame) -> None:
    for col in (
        "regiao_imediata_id",
        "regiao_imediata_nome",
        "regiao_intermediaria_id",
        "regiao_intermediaria_nome",
    ):
        assert municipios[col].null_count() == 0, col
    assert municipios["regiao_imediata_id"].str.len_chars().unique().to_list() == [6]
    assert municipios["regiao_intermediaria_id"].str.len_chars().unique().to_list() == [
        4
    ]
    # Cada região imediata pertence a uma só intermediária.
    pares = municipios.select("regiao_imediata_id", "regiao_intermediaria_id").unique()
    assert pares["regiao_imediata_id"].n_unique() == pares.height
    # 510 imediatas e 133 intermediárias (divisão regional de 2017).
    assert municipios["regiao_imediata_id"].n_unique() == 510
    assert municipios["regiao_intermediaria_id"].n_unique() == 133


def test_uf_do_codigo_bate_com_a_uf_da_linha(municipios: pl.DataFrame) -> None:
    for code, uf_id, sigla in zip(
        municipios["municipio_id"],
        municipios["uf_id"],
        municipios["uf_sigla"],
        strict=True,
    ):
        assert code[:2] == uf_id == UF_CODES[sigla]
    assert municipios["uf_sigla"].n_unique() == 27


def test_regioes_ficam_dentro_da_uf(municipios: pl.DataFrame) -> None:
    for col in ("regiao_imediata_id", "regiao_intermediaria_id"):
        assert (municipios[col].str.slice(0, 2) == municipios["uf_id"]).all(), col


def test_junta_com_distritos_estados_e_malhas(raw_dir: Path, tmp_path: Path) -> None:
    """Os códigos dos outros datasets achados no lake apontam para ``municipios``."""
    lake = tmp_path / "lake"
    # Lake com a lista completa de municípios no lugar da amostra.
    import json

    completo = load_fixture("municipios.json.gz")
    (raw_dir / "municipios" / "municipios@20261209.json").write_text(
        json.dumps(completo, ensure_ascii=False), encoding="utf-8"
    )
    assert converter.convert(raw_dir, lake).errors == []

    def read(dataset: str) -> pl.DataFrame:
        return scan_dataset(lake / LAKE_SOURCE / dataset).collect()

    mun = read("municipios")
    dist = read("distritos")
    ufs = read("estados")
    malhas = read("malhas")

    assert set(dist["municipio_id"]) <= set(mun["municipio_id"])
    assert set(malhas["codarea"]) <= set(mun["municipio_id"])
    assert set(mun["uf_id"]) == set(ufs["uf_id"])
    # A malha do AP (16 municípios) cobre todos os municípios do AP; a do DF, o único.
    for uf in ("AP", "DF"):
        em_malha = set(malhas.filter(pl.col("uf") == uf)["codarea"])
        assert em_malha == set(mun.filter(pl.col("uf_sigla") == uf)["municipio_id"])
    # Um distrito traz a mesma classificação regional do seu município.
    juntado = dist.join(mun, on="municipio_id", suffix="_mun")
    assert juntado.height == dist.height
    assert (juntado["regiao_imediata_id"] == juntado["regiao_imediata_id_mun"]).all()
    assert (
        juntado["regiao_intermediaria_id"] == juntado["regiao_intermediaria_id_mun"]
    ).all()


def test_codigo_fora_do_formato_e_recusado() -> None:
    rows = load_fixture(FIXTURE_FILES["municipios"])
    rows[0]["municipio-id"] = 110001
    with pytest.raises(ValueError, match="7 dígitos"):
        localidades_frame("municipios", rows)
