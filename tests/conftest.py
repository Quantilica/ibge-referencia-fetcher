"""Pytest configuration and fixtures for ibge-referencia-fetcher."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from .helpers import FIXTURE_FILES, FIXTURES, load_fixture


@pytest.fixture(scope="session")
def municipios_completo() -> list[dict[str, Any]]:
    """Os 5.571 municípios da visão nivelada (resposta gravada em 2026-12-09)."""
    return load_fixture("municipios.json.gz")


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """Acervo bruto com um arquivo por dataset e as malhas do DF e do AP."""
    raw = tmp_path / "raw"
    for dataset, fixture in FIXTURE_FILES.items():
        target = raw / dataset / f"{dataset}@20261209.json"
        target.parent.mkdir(parents=True)
        shutil.copy(FIXTURES / fixture, target)
    malhas = raw / "malhas"
    malhas.mkdir()
    shutil.copy(
        FIXTURES / "malha_df.json", malhas / "malha-municipios-df@20261209.json"
    )
    shutil.copy(
        FIXTURES / "malha_ap.json", malhas / "malha-municipios-ap@20261209.json"
    )
    return raw
