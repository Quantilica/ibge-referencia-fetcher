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


@pytest.mark.parametrize(
    ("dataset", "key", "bad"),
    [
        ("municipios", "municipio-id", 110001),  # 6 dígitos, não 7
        ("municipios", "municipio-id", "ABC"),  # texto não numérico
        ("municipios", "UF-id", 1),  # 1 dígito, não 2
        ("distritos", "distrito-id", 5200050),  # 7 dígitos, não 9
        ("distritos", "municipio-id", 520005),  # 6 dígitos, não 7
        ("estados", "UF-id", "XX"),
        ("paises", "pais-M49", "MIL"),
    ],
)
def test_codigo_fora_de_formato_e_recusado(dataset: str, key: str, bad: object) -> None:
    rows = load_fixture(FIXTURE_FILES[dataset])
    rows[0][key] = bad
    with pytest.raises(PayloadError, match="fora do formato"):
        validate_payload(dataset, rows)


def test_uf_sigla_desconhecida_e_recusada() -> None:
    rows = load_fixture(FIXTURE_FILES["municipios"])
    rows[0]["UF-sigla"] = "XX"
    with pytest.raises(PayloadError, match="UF-sigla desconhecida"):
        validate_payload("municipios", rows)


def test_cnae_sem_hierarquia_completa_e_recusada() -> None:
    rows = load_fixture(FIXTURE_FILES["cnae-subclasses"])
    del rows[0]["classe"]["grupo"]
    with pytest.raises(PayloadError, match="sem grupo"):
        validate_payload("cnae-subclasses", rows)
    rows = load_fixture(FIXTURE_FILES["cnae-subclasses"])
    del rows[0]["classe"]["grupo"]["divisao"]["secao"]["descricao"]
    with pytest.raises(PayloadError, match="secao sem as chaves"):
        validate_payload("cnae-subclasses", rows)
    rows = load_fixture(FIXTURE_FILES["cnae-subclasses"])
    rows[0]["id"] = "123"
    with pytest.raises(PayloadError, match="7 dígitos"):
        validate_payload("cnae-subclasses", rows)


def test_malha_com_coordenadas_vazias_e_recusada() -> None:
    payload = load_fixture("malha_df.json")
    payload["features"][0]["geometry"]["coordinates"] = []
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
