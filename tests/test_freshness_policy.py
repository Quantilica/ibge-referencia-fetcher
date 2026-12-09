"""Política de frescor declarada: ``REMOTE_ONLY`` (sem ETag nem Last-Modified)."""

from __future__ import annotations

from quantilica.core.sync import FreshnessPolicy

from ibge_referencia_fetcher.plugin import fetcher


def test_politica_remote_only() -> None:
    assert fetcher.freshness_policy == FreshnessPolicy.REMOTE_ONLY


def test_procedencia_da_data_e_a_coleta() -> None:
    assert fetcher.default_modified_source == "coleta"
