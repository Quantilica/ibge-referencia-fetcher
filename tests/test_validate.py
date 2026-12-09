"""Conferência do conteúdo dos JSON (``validate``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ibge_referencia_fetcher.validate import PayloadError, load_json, validate_payload

from .helpers import FIXTURE_FILES, FIXTURES, load_fixture


@pytest.mark.parametrize("dataset", sorted(FIXTURE_FILES))
def test_respostas_gravadas_passam(dataset: str) -> None:
    validate_payload(dataset, load_fixture(FIXTURE_FILES[dataset]))


@pytest.mark.parametrize(
    ("uf", "fixture"), [("DF", "malha_df.json"), ("AP", "malha_ap.json")]
)
def test_malhas_gravadas_passam(uf: str, fixture: str) -> None:
    validate_payload("malhas", load_fixture(fixture), uf=uf)


@pytest.mark.parametrize("dataset", sorted(FIXTURE_FILES))
@pytest.mark.parametrize("payload", [[], {}, "texto", None, [1, 2]])
def test_forma_errada_e_recusada(dataset: str, payload: object) -> None:
    with pytest.raises(PayloadError):
        validate_payload(dataset, payload)


def test_linha_sem_chave_obrigatoria_e_recusada() -> None:
    rows = load_fixture("municipios_amostra.json")
    del rows[3]["regiao-imediata-id"]
    with pytest.raises(PayloadError, match="regiao-imediata-id"):
        validate_payload("municipios", rows)


def test_malha_de_outra_uf_e_recusada() -> None:
    with pytest.raises(PayloadError, match="não é de AC"):
        validate_payload("malhas", load_fixture("malha_ap.json"), uf="AC")


def test_malha_svg_ou_vazia_e_recusada() -> None:
    with pytest.raises(PayloadError):
        validate_payload("malhas", {"type": "FeatureCollection", "features": []})
    with pytest.raises(PayloadError):
        validate_payload("malhas", ["<svg/>"])


def test_malha_sem_geometria_e_recusada() -> None:
    payload = load_fixture("malha_df.json")
    payload["features"][0]["geometry"] = None
    with pytest.raises(PayloadError, match="sem geometria"):
        validate_payload("malhas", payload, uf="DF")


def test_dataset_desconhecido() -> None:
    with pytest.raises(PayloadError, match="desconhecido"):
        validate_payload("populacao", [{"a": 1}])


def test_load_json_ilegivel(tmp_path: Path) -> None:
    truncado = tmp_path / "x.json"
    truncado.write_text(
        (FIXTURES / "estados.json").read_text(encoding="utf-8")[:100], encoding="utf-8"
    )
    with pytest.raises(PayloadError, match="ilegível"):
        load_json(truncado)
    assert load_json(FIXTURES / "estados.json") == json.loads(
        (FIXTURES / "estados.json").read_text(encoding="utf-8")
    )
