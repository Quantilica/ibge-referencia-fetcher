"""Fidelidade à fonte: o lake tem as colunas do bruto, mais só as derivadas.

Nenhuma chave do JSON é descartada nem alterada (só o nome vira ``snake_case`` e
o código inteiro vira texto). A única coluna que a fonte não traz e que o
conversor acrescenta em localidades é ``municipio_id_6``; em ``malhas`` entram o
GeoJSON da geometria e as colunas de WKB e envelope da norma do lake.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from quantilica.analytics.lake import scan_dataset

from ibge_referencia_fetcher.lake import DERIVED_COLUMNS, column_name, converter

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


@pytest.mark.parametrize("dataset", LOCALIDADES)
def test_localidades_colunas_e_valores_iguais_ao_bruto(
    lake: Path, dataset: str
) -> None:
    rows: list[dict[str, Any]] = load_fixture(FIXTURE_FILES[dataset])
    frame = _frame(lake, dataset)
    derived = set(DERIVED_COLUMNS.get(dataset, ()))

    raw_columns = [column_name(k) for k in rows[0]]
    assert [c for c in frame.columns if c not in derived] == raw_columns
    assert set(frame.columns) - set(raw_columns) == derived
    assert frame.height == len(rows)
    for key in rows[0]:
        expected = [None if r[key] is None else str(r[key]) for r in rows]
        assert frame[column_name(key)].to_list() == expected, key


def test_cnae_colunas_e_valores_iguais_ao_bruto(lake: Path) -> None:
    rows = load_fixture("cnae_subclasses_amostra.json")
    frame = _frame(lake, "cnae-subclasses")

    assert frame.height == len(rows)
    assert frame["id"].to_list() == [r["id"] for r in rows]
    assert frame["descricao"].to_list() == [r["descricao"] for r in rows]
    assert frame["observacoes"].to_list() == [r["observacoes"] for r in rows]
    assert frame["atividades"].to_list() == [r["atividades"] for r in rows]
    classe = [r["classe"] for r in rows]
    assert frame["classe_id"].to_list() == [c["id"] for c in classe]
    assert frame["classe_descricao"].to_list() == [c["descricao"] for c in classe]
    assert frame["classe_observacoes"].to_list() == [c["observacoes"] for c in classe]
    grupo = [c["grupo"] for c in classe]
    assert frame["grupo_id"].to_list() == [g["id"] for g in grupo]
    divisao = [g["divisao"] for g in grupo]
    assert frame["divisao_id"].to_list() == [d["id"] for d in divisao]
    secao = [d["secao"] for d in divisao]
    assert frame["secao_id"].to_list() == [s["id"] for s in secao]
    assert frame["secao_descricao"].to_list() == [s["descricao"] for s in secao]


def test_cnae_aceita_listas_vazias_e_ausentes(tmp_path: Path) -> None:
    """Subclasse sem observações nem atividades fica com listas vazias, não nulas."""
    from ibge_referencia_fetcher.lake import cnae_frame

    row = load_fixture("cnae_subclasses_amostra.json")[0]
    row["observacoes"] = []
    del row["atividades"]
    row["classe"]["observacoes"] = []
    frame = cnae_frame([row])

    assert frame["observacoes"].to_list() == [[]]
    assert frame["atividades"].to_list() == [[]]
    assert frame["classe_observacoes"].to_list() == [[]]
    assert frame.schema["atividades"] == pl.List(pl.Utf8)


def test_codigos_ficam_como_texto(lake: Path) -> None:
    for dataset in LOCALIDADES:
        frame = _frame(lake, dataset)
        assert all(dtype == pl.Utf8 for dtype in frame.schema.values()), dataset
    cnae = _frame(lake, "cnae-subclasses")
    assert cnae.schema["id"] == pl.Utf8 and cnae.schema["divisao_id"] == pl.Utf8
    # A divisão 01 da CNAE não perde o zero à esquerda.
    assert "01" in cnae["divisao_id"].to_list() or all(
        len(d) == 2 for d in cnae["divisao_id"].to_list()
    )


def test_nulos_da_fonte_continuam_nulos(lake: Path) -> None:
    """O município sem micro e mesorregião (criado depois delas) fica com nulos."""
    municipios = _frame(lake, "municipios")
    sem_micro = municipios.filter(pl.col("microrregiao_id").is_null())
    assert sem_micro.height == 1
    assert sem_micro["mesorregiao_id"].null_count() == 1
    assert sem_micro["regiao_imediata_id"].null_count() == 0


def test_malhas_colunas_e_valores(lake: Path) -> None:
    ap = load_fixture("malha_ap.json")
    frame = _frame(lake, "malhas").filter(pl.col("uf") == "AP")

    assert frame.columns == [
        "codarea",
        "geometry",
        "geom_wkb",
        "bbox_minx",
        "bbox_miny",
        "bbox_maxx",
        "bbox_maxy",
        "uf",
    ]
    assert frame.height == len(ap["features"])
    assert frame["codarea"].to_list() == [
        f["properties"]["codarea"] for f in ap["features"]
    ]
    # A geometria da fonte volta intacta do texto GeoJSON.
    assert [json.loads(g) for g in frame["geometry"].to_list()] == [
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
