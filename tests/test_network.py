"""Verificação real de rede, só de amostras pequenas (``pytest -m network``)."""

from __future__ import annotations

import json

import pytest

from ibge_referencia_fetcher.catalog import list_datasets
from ibge_referencia_fetcher.constants import UF_CODES
from ibge_referencia_fetcher.plugin import build_client
from ibge_referencia_fetcher.validate import validate_payload

pytestmark = pytest.mark.network


def _get(url: str) -> bytes:
    with build_client() as client:
        return client.get_bytes(url)


def test_estados_reais_batem_com_o_catalogo() -> None:
    (entry,) = list_datasets("estados")
    rows = json.loads(_get(entry["url"]))
    validate_payload("estados", rows)
    assert {r["UF-sigla"]: str(r["UF-id"]) for r in rows} == UF_CODES


def test_malha_real_do_df_e_geojson() -> None:
    entry = next(e for e in list_datasets("malhas") if e["uf"] == "DF")
    payload = json.loads(_get(entry["url"]))
    validate_payload("malhas", payload, uf="DF")
    assert [f["properties"]["codarea"] for f in payload["features"]] == ["5300108"]


def test_head_da_api_e_recusado_e_o_get_responde() -> None:
    from quantilica.core.http import HttpStatusError

    (entry,) = list_datasets("estados")
    with build_client() as client:
        with pytest.raises(HttpStatusError) as info:
            client.head(entry["url"])
        assert info.value.status_code == 405
        assert client.head_or_get(entry["url"]).status_code == 200
