"""Tests for ibge-referencia-fetcher lake converter."""

from __future__ import annotations

import shutil
from pathlib import Path

import polars as pl
from quantilica.analytics.lake import check_dataset, scan_dataset

from ibge_referencia_fetcher.lake import DATASETS, column_name, converter

from .helpers import FIXTURES, load_fixture

LAKE_SOURCE = "ibge-referencia"


def _dataset_dir(lake: Path, dataset: str) -> Path:
    return lake / LAKE_SOURCE / dataset


def _read(lake: Path, dataset: str) -> pl.DataFrame:
    return scan_dataset(_dataset_dir(lake, dataset)).collect()


def test_converter_metadata() -> None:
    """Verify converter source_id and dataset list."""
    assert converter.source_id == "ibge-referencia"
    assert converter.datasets() == DATASETS
    assert converter.datasets() == [
        "municipios",
        "distritos",
        "estados",
        "paises",
        "cnae-subclasses",
        "malhas",
    ]


def test_converter_empty_dir(tmp_path: Path) -> None:
    """Test convert with empty input directory."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 0
    assert res.skipped == 0
    assert not res.errors


def test_entrada_inexistente_e_erro(tmp_path: Path) -> None:
    res = converter.convert(tmp_path / "nao-existe", tmp_path / "lake")
    assert res.errors and "não existe" in res.errors[0]


def test_converte_todos_os_datasets(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    res = converter.convert(raw_dir, lake)

    assert res.errors == []
    assert res.converted == 5 + 2  # cinco snapshots e as malhas do DF e do AP
    assert res.skipped == 0
    for dataset in DATASETS:
        assert check_dataset(_dataset_dir(lake, dataset)) == []


def test_snapshots_sem_particao_e_malhas_por_uf(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake)

    for dataset in ("municipios", "distritos", "estados", "paises", "cnae-subclasses"):
        files = list(_dataset_dir(lake, dataset).rglob("*.parquet"))
        assert [f.parent for f in files] == [_dataset_dir(lake, dataset)]
    malhas = sorted(
        p.relative_to(_dataset_dir(lake, "malhas")).as_posix()
        for p in _dataset_dir(lake, "malhas").rglob("*.parquet")
    )
    assert malhas == [
        "uf=AP/malha-municipios-ap.parquet",
        "uf=DF/malha-municipios-df.parquet",
    ]


def test_segunda_execucao_pula_tudo(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake)
    again = converter.convert(raw_dir, lake)

    assert again.errors == []
    assert again.converted == 0
    assert again.skipped == 7


def test_force_reconverte(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake)
    res = converter.convert(raw_dir, lake, force=True)

    assert res.errors == []
    assert res.converted == 7


def test_filtra_por_dataset(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    res = converter.convert(raw_dir, lake, datasets=["estados", "malhas"])

    assert res.converted == 3
    assert sorted(p.name for p in (lake / LAKE_SOURCE).iterdir()) == [
        "estados",
        "malhas",
    ]


def test_dataset_desconhecido_vira_erro(raw_dir: Path, tmp_path: Path) -> None:
    res = converter.convert(raw_dir, tmp_path / "lake", datasets=["populacao"])
    assert res.errors == ["dataset desconhecido: populacao"]
    assert res.converted == 0


def test_versao_nova_substitui_a_vigente(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=["estados"])

    novo = load_fixture("estados.json")
    novo[0]["UF-nome"] = "Rondônia (renomeada)"
    import json

    (raw_dir / "estados" / "estados@20271201.json").write_text(
        json.dumps(novo, ensure_ascii=False), encoding="utf-8"
    )
    res = converter.convert(raw_dir, lake, datasets=["estados"])

    assert res.errors == [] and res.converted == 1
    frame = _read(lake, "estados")
    assert frame.height == 27
    assert frame.filter(pl.col("uf_sigla") == "RO")["uf_nome"].to_list() == [
        "Rondônia (renomeada)"
    ]


def test_json_ilegivel_e_erro_sem_derrubar_os_outros(
    raw_dir: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    (raw_dir / "estados" / "estados@20261209.json").write_text("[{", encoding="utf-8")
    res = converter.convert(raw_dir, lake)

    assert len(res.errors) == 1 and "estados@20261209.json" in res.errors[0]
    assert res.converted == 6
    assert not _dataset_dir(lake, "estados").joinpath("estados.parquet").exists()


def test_malha_com_uf_trocada_e_erro(raw_dir: Path, tmp_path: Path) -> None:
    """O bruto do AP gravado como se fosse do AC não entra no lake."""
    shutil.copy(
        FIXTURES / "malha_ap.json",
        raw_dir / "malhas" / "malha-municipios-ac@20261209.json",
    )
    res = converter.convert(raw_dir, tmp_path / "lake", datasets=["malhas"])

    assert len(res.errors) == 1 and "não é de AC" in res.errors[0]
    assert res.converted == 2


def test_malha_com_nome_de_uf_desconhecida(raw_dir: Path, tmp_path: Path) -> None:
    shutil.copy(
        FIXTURES / "malha_ap.json",
        raw_dir / "malhas" / "malha-municipios-xx@20261209.json",
    )
    res = converter.convert(raw_dir, tmp_path / "lake", datasets=["malhas"])
    assert res.errors == ["malha-municipios-xx@20261209.json: UF não reconhecida"]


def test_nome_de_coluna() -> None:
    assert column_name("UF-sigla") == "uf_sigla"
    assert column_name("regiao-imediata-id") == "regiao_imediata_id"
    assert column_name("pais-ISO-ALPHA-2") == "pais_iso_alpha_2"
    assert column_name("regiao-intermediaria-M49") == "regiao_intermediaria_m49"
