"""Caminho do bruto: ``<grupo>/<base_id>@AAAAMMDD.json``."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from ibge_referencia_fetcher.catalog import list_datasets
from ibge_referencia_fetcher.storage import DataRepository


def test_caminho_do_bruto_por_grupo(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    entry = list_datasets("municipios")[0]
    path = repo.path_for_entry(entry, last_modified=dt.date(2026, 12, 9))
    assert path == tmp_path / "municipios" / "municipios@20261209.json"


def test_malha_por_uf_fica_na_pasta_de_malhas(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    entry = next(e for e in list_datasets("malhas") if e["uf"] == "SP")
    path = repo.path_for_entry(entry, last_modified=dt.date(2026, 12, 9))
    assert path == tmp_path / "malhas" / "malha-municipios-sp@20261209.json"


def test_sem_last_modified_o_carimbo_e_o_dia_da_coleta(tmp_path: Path) -> None:
    """A API não manda Last-Modified: sem carimbo o arquivo perderia a versão."""
    entry = list_datasets("estados")[0]
    path = DataRepository(tmp_path).path_for_entry(entry)
    assert path.name == f"estados@{dt.date.today():%Y%m%d}.json"


def test_cada_entrada_tem_um_caminho_proprio(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    paths = [repo.path_for_entry(e) for e in list_datasets()]
    assert len(set(paths)) == len(paths)
