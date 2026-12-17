"""Fidelidade à fonte: o lake tem as colunas do bruto, mais só as derivadas.

Nenhuma chave do JSON é descartada nem alterada: o contrato só dá o nome da coluna
e o código inteiro vira texto. A única coluna que a fonte não traz e que o conversor
acrescenta em localidades é ``codigo_municipio_ibge_6_digitos``; em ``malhas`` entram
as colunas de WKB e envelope da norma do lake.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from quantilica.analytics.lake import scan_dataset

from ibge_referencia_fetcher.lake import DERIVED_COLUMNS, contrato, converter

from .helpers import FIXTURE_FILES, load_fixture

LAKE_SOURCE = "ibge-referencia"
LOCALIDADES = ("municipios", "distritos", "estados", "paises")


@pytest.fixture
def lake(raw_dir: Path, tmp_path: Path) -> Path:
    lake_dir = tmp_path / "lake"
    assert converter.convert(raw_dir, lake_dir).errors == []
    return lake_dir


def _frame(lake: Path, dataset: str) -> pl.DataFrame:
    return scan_dataset(lake / LAKE_SOURCE / dataset).collect()


def _por_chave_da_fonte(dataset: str) -> dict[str, str]:
    """Chave do JSON -> nome da coluna no lake, pelo contrato."""
    return {
        source: field.name
        for field in contrato(dataset).fields
        for source in field.nome_na_fonte
    }


@pytest.mark.parametrize("dataset", LOCALIDADES)
def test_localidades_colunas_e_valores_iguais_ao_bruto(
    lake: Path, dataset: str
) -> None:
    rows: list[dict[str, Any]] = load_fixture(FIXTURE_FILES[dataset])
    frame = _frame(lake, dataset)
    nomes = _por_chave_da_fonte(dataset)
    derived = set(DERIVED_COLUMNS.get(dataset, ()))

    # Toda chave do JSON tem coluna, e as únicas colunas a mais são as derivadas.
    assert set(rows[0]) == set(nomes), "o contrato cobre exatamente as chaves do JSON"
    assert set(frame.columns) - set(nomes.values()) == derived
    assert frame.height == len(rows)
    for key, name in nomes.items():
        expected = [None if r[key] is None else str(r[key]) for r in rows]
        assert frame[name].to_list() == expected, key


def test_cnae_colunas_e_valores_iguais_ao_bruto(lake: Path) -> None:
    rows = load_fixture("cnae_subclasses_amostra.json")
    frame = _frame(lake, "cnae-subclasses")

    assert frame.height == len(rows)
    assert frame["codigo_subclasse"].to_list() == [r["id"] for r in rows]
    assert frame["descricao_subclasse"].to_list() == [r["descricao"] for r in rows]
    classe = [r["classe"] for r in rows]
    assert frame["codigo_classe"].to_list() == [c["id"] for c in classe]
    assert frame["descricao_classe"].to_list() == [c["descricao"] for c in classe]
    grupo = [c["grupo"] for c in classe]
    assert frame["codigo_grupo"].to_list() == [g["id"] for g in grupo]
    assert frame["descricao_grupo"].to_list() == [g["descricao"] for g in grupo]
    divisao = [g["divisao"] for g in grupo]
    assert frame["codigo_divisao"].to_list() == [d["id"] for d in divisao]
    assert frame["descricao_divisao"].to_list() == [d["descricao"] for d in divisao]
    secao = [d["secao"] for d in divisao]
    assert frame["codigo_secao"].to_list() == [s["id"] for s in secao]
    assert frame["descricao_secao"].to_list() == [s["descricao"] for s in secao]


def test_cnae_listas_voltam_intactas_do_texto_json(lake: Path) -> None:
    """As listas da fonte viram texto JSON e `json.loads` devolve a lista original."""
    rows = load_fixture("cnae_subclasses_amostra.json")
    frame = _frame(lake, "cnae-subclasses")

    def listas(coluna: str) -> list[Any]:
        return [json.loads(texto) for texto in frame[coluna].to_list()]

    assert listas("observacoes_subclasse_json") == [r["observacoes"] for r in rows]
    assert listas("atividades_subclasse_json") == [r["atividades"] for r in rows]
    assert listas("observacoes_classe_json") == [
        r["classe"]["observacoes"] for r in rows
    ]
    # Acentos ficam como caracteres, não como escapes unicode.
    textos = frame["atividades_subclasse_json"].to_list()
    assert any(not t.isascii() for t in textos)
    assert not any("\\u" in t for t in textos)


def test_cnae_aceita_listas_vazias_e_ausentes() -> None:
    """Subclasse sem observações nem atividades fica com ``[]``, não nula."""
    from ibge_referencia_fetcher.lake import cnae_frame

    row = load_fixture("cnae_subclasses_amostra.json")[0]
    row["observacoes"] = []
    del row["atividades"]
    row["classe"]["observacoes"] = None
    frame = cnae_frame([row])

    assert frame["observacoes"].to_list() == ["[]"]
    assert frame["atividades"].to_list() == ["[]"]
    assert frame["classe.observacoes"].to_list() == ["[]"]
    assert frame.schema["atividades"] == pl.Utf8


def test_codigos_ficam_como_texto(lake: Path) -> None:
    for dataset in LOCALIDADES:
        frame = _frame(lake, dataset)
        assert all(dtype == pl.Utf8 for dtype in frame.schema.values()), dataset
    cnae = _frame(lake, "cnae-subclasses")
    assert all(dtype == pl.Utf8 for dtype in cnae.schema.values())
    assert all(len(d) == 2 for d in cnae["codigo_divisao"].to_list())


def test_nulos_da_fonte_continuam_nulos(lake: Path) -> None:
    """O município sem micro e mesorregião (criado depois delas) fica com nulos."""
    municipios = _frame(lake, "municipios")
    sem_micro = municipios.filter(pl.col("codigo_microrregiao").is_null())
    assert sem_micro.height == 1
    assert sem_micro["codigo_mesorregiao"].null_count() == 1
    assert sem_micro["codigo_regiao_imediata"].null_count() == 0


def test_malhas_colunas_e_valores(lake: Path) -> None:
    ap = load_fixture("malha_ap.json")
    frame = _frame(lake, "malhas").filter(pl.col("uf") == "AP")

    assert frame.columns == [
        "codigo_municipio_ibge",
        "geometria_geojson",
        "geom_wkb",
        "bbox_minx",
        "bbox_miny",
        "bbox_maxx",
        "bbox_maxy",
        "uf",
    ]
    assert frame.height == len(ap["features"])
    assert frame["codigo_municipio_ibge"].to_list() == [
        f["properties"]["codarea"] for f in ap["features"]
    ]
    # A geometria da fonte volta intacta do texto GeoJSON.
    assert [json.loads(g) for g in frame["geometria_geojson"].to_list()] == [
        f["geometry"] for f in ap["features"]
    ]
    # Polígonos e multipolígonos viram WKB não vazio, e o envelope contém os pontos.
    assert all(isinstance(w, bytes) and len(w) > 21 for w in frame["geom_wkb"])
    assert (frame["bbox_minx"] < frame["bbox_maxx"]).all()
    assert (frame["bbox_miny"] < frame["bbox_maxy"]).all()


def test_malhas_tem_polygon_e_multipolygon() -> None:
    kinds = {f["geometry"]["type"] for f in load_fixture("malha_ap.json")["features"]}
    assert kinds == {"Polygon", "MultiPolygon"}


def test_bbox_cobre_o_municipio_do_df(lake: Path) -> None:
    df = load_fixture("malha_df.json")
    frame = _frame(lake, "malhas").filter(pl.col("uf") == "DF")
    ring = df["features"][0]["geometry"]["coordinates"][0]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    assert frame["bbox_minx"].to_list() == [min(xs)]
    assert frame["bbox_maxx"].to_list() == [max(xs)]
    assert frame["bbox_miny"].to_list() == [min(ys)]
    assert frame["bbox_maxy"].to_list() == [max(ys)]


def test_colunas_de_particao_nao_ficam_no_parquet(lake: Path) -> None:
    import pyarrow.parquet as pq

    for path in (lake / LAKE_SOURCE / "malhas").rglob("*.parquet"):
        assert "uf" not in pq.read_schema(path).names
