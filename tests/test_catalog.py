"""Tests for ibge-referencia-fetcher catalog."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest

from ibge_referencia_fetcher.catalog import GROUP_ALIASES, GROUPS, list_datasets
from ibge_referencia_fetcher.constants import API_HOST, UF_CODES, UFS

from .helpers import load_fixture


def test_list_datasets_all() -> None:
    """Test listing all datasets."""
    datasets = list_datasets()
    assert isinstance(datasets, list)
    assert len(datasets) == 5 + 27


def test_list_datasets_by_group() -> None:
    """Test listing datasets by valid and invalid group."""
    for group in GROUPS:
        entries = list_datasets(group)
        assert entries
        assert all(e["group"] == group for e in entries)

    for alias in GROUP_ALIASES:
        assert list_datasets(alias)

    with pytest.raises(ValueError, match="Grupo desconhecido"):
        list_datasets("grupo_inexistente_xyz")


def test_grupos_sao_os_datasets_do_lake() -> None:
    """Um grupo por dataset do lake (e o raw fica em ``<grupo>/``)."""
    from ibge_referencia_fetcher.validate import REQUIRED_KEYS

    assert set(GROUPS) == {*REQUIRED_KEYS, "malhas"}
    # Sem população nem PIB municipal (vêm pelo SIDRA).
    assert not [g for g in GROUPS if "popula" in g or "pib" in g]


def test_ids_unicos_e_urls_do_host_do_ibge() -> None:
    entries = list_datasets()
    assert len({e["id"] for e in entries}) == len(entries)
    for entry in entries:
        parts = urlsplit(entry["url"])
        assert parts.scheme == "https" and parts.netloc == API_HOST
        assert entry["ext"] == "json"


def test_localidades_usam_a_visao_nivelada() -> None:
    for group in ("municipios", "distritos", "estados", "paises"):
        (entry,) = list_datasets(group)
        assert entry["url"].endswith(f"/v1/localidades/{group}?view=nivelado")


def test_cnae_aponta_para_as_subclasses_da_v2() -> None:
    (entry,) = list_datasets("cnae-subclasses")
    assert entry["url"].endswith("/api/v2/cnae/subclasses")


def test_malhas_uma_por_uf_com_o_mais_do_geojson_codificado() -> None:
    entries = list_datasets("malhas")
    assert [e["uf"] for e in entries] == list(UFS)
    for entry in entries:
        # ``+`` cru viraria espaço e a API devolveria SVG, não GeoJSON.
        assert "vnd.geo%2Bjson" in entry["url"]
        assert "+" not in entry["url"]
        query = parse_qs(urlsplit(entry["url"]).query)
        assert query["formato"] == ["application/vnd.geo+json"]
        assert query["intrarregiao"] == ["municipio"]
        assert query["qualidade"] == ["minima"]
        assert urlsplit(entry["url"]).path.endswith(f"/estados/{entry['uf']}")
        assert entry["base_id"] == "malhas"
        assert entry["id"] == f"malhas_{entry['uf'].lower()}"


def test_ufs_do_catalogo_batem_com_as_do_ibge() -> None:
    """As 27 siglas e os códigos de 2 dígitos são os da resposta gravada de estados."""
    estados = load_fixture("estados.json")
    assert {e["UF-sigla"]: str(e["UF-id"]) for e in estados} == UF_CODES
    assert len(UFS) == 27


def test_aliases_abrem_os_grupos_certos() -> None:
    assert {e["id"] for e in list_datasets("localidades")} == {
        "municipios",
        "distritos",
        "estados",
        "paises",
    }
    assert list_datasets("padrao") == list_datasets()
