"""Um nome só: grupo, pasta do bruto, dataset do lake e prefixo do arquivo."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

identifiers = pytest.importorskip("quantilica.core.identifiers")

from quantilica.core.lake import file_key  # noqa: E402

from ibge_referencia_fetcher.catalog import GROUPS, list_datasets  # noqa: E402
from ibge_referencia_fetcher.lake import converter  # noqa: E402
from ibge_referencia_fetcher.storage import DataRepository  # noqa: E402

SOURCE_ID = "ibge-referencia"


def test_grupo_pasta_e_dataset_tem_o_mesmo_nome(tmp_path: Path) -> None:
    pastas: set[str] = set()
    for entry in list_datasets():
        caminho = DataRepository(tmp_path).path_for_entry(
            entry, last_modified=dt.date(2026, 12, 9)
        )
        pasta = caminho.relative_to(tmp_path).parts[0]
        assert pasta == entry["group"] == entry["base_id"]
        assert caminho.name.startswith((f"{pasta}_", f"{pasta}@")), caminho.name
        assert file_key(caminho) == entry["id"], entry["id"]
        pastas.add(pasta)

    assert pastas == set(GROUPS) == set(converter.datasets())


def test_ids_seguem_a_gramatica_e_a_ligacao_e_um_para_um() -> None:
    for dataset in converter.datasets():
        problemas = identifiers.check_dataset_id(
            dataset, source_id=SOURCE_ID, strict=True
        )
        assert problemas == [], dataset
    assert (
        identifiers.check_lake_linkage(list(GROUPS), converter.datasets(), strict=True)
        == []
    )
