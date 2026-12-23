"""Tests for the typed Parquet of the ibge-referencia lake (column contracts)."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("quantilica.analytics.lake")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    RESERVADOS,
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.lake_tipos import conform_polars  # noqa: E402
from quantilica.analytics.schema import DataContract  # noqa: E402

from ibge_referencia_fetcher.lake import (  # noqa: E402
    DATASETS,
    DERIVED_COLUMNS,
    contrato,
    converter,
    localidades_frame,
)

from .helpers import FIXTURE_FILES, load_fixture  # noqa: E402

SOURCE_ID = "ibge-referencia"

# Dataset -> colunas do Parquet (sem a partição) e o tipo Arrow de cada uma.
STRING = "string"
BINARY = "binary"
DOUBLE = "double"
SCHEMAS: dict[str, dict[str, str]] = {
    "municipios": dict.fromkeys(
        (
            "codigo_municipio_ibge",
            "codigo_municipio_ibge_6_digitos",
            "nome_municipio",
            "codigo_microrregiao",
            "nome_microrregiao",
            "codigo_mesorregiao",
            "nome_mesorregiao",
            "codigo_regiao_imediata",
            "nome_regiao_imediata",
            "codigo_regiao_intermediaria",
            "nome_regiao_intermediaria",
            "codigo_uf",
            "sigla_uf",
            "nome_uf",
            "codigo_regiao",
            "sigla_regiao",
            "nome_regiao",
        ),
        STRING,
    ),
    "distritos": dict.fromkeys(
        (
            "codigo_distrito",
            "nome_distrito",
            "codigo_municipio_ibge",
            "nome_municipio",
            "codigo_microrregiao",
            "nome_microrregiao",
            "codigo_mesorregiao",
            "nome_mesorregiao",
            "codigo_regiao_imediata",
            "nome_regiao_imediata",
            "codigo_regiao_intermediaria",
            "nome_regiao_intermediaria",
            "codigo_uf",
            "sigla_uf",
            "nome_uf",
            "codigo_regiao",
            "sigla_regiao",
            "nome_regiao",
        ),
        STRING,
    ),
    "estados": dict.fromkeys(
        (
            "codigo_uf",
            "sigla_uf",
            "nome_uf",
            "codigo_regiao",
            "sigla_regiao",
            "nome_regiao",
        ),
        STRING,
    ),
    "paises": dict.fromkeys(
        (
            "codigo_pais",
            "sigla_pais_iso_alfa_2",
            "sigla_pais_iso_alfa_3",
            "nome_pais",
            "codigo_regiao_intermediaria_m49",
            "nome_regiao_intermediaria",
            "codigo_sub_regiao_m49",
            "nome_sub_regiao",
            "codigo_regiao_m49",
            "nome_regiao",
        ),
        STRING,
    ),
    "cnae-subclasses": dict.fromkeys(
        (
            "codigo_subclasse",
            "descricao_subclasse",
            "observacoes_subclasse_json",
            "atividades_subclasse_json",
            "codigo_classe",
            "descricao_classe",
            "observacoes_classe_json",
            "codigo_grupo",
            "descricao_grupo",
            "codigo_divisao",
            "descricao_divisao",
            "codigo_secao",
            "descricao_secao",
        ),
        STRING,
    ),
    "malhas": {
        "codigo_municipio_ibge": STRING,
        "geometria_geojson": STRING,
        "geom_wkb": BINARY,
        "bbox_minx": DOUBLE,
        "bbox_miny": DOUBLE,
        "bbox_maxx": DOUBLE,
        "bbox_maxy": DOUBLE,
    },
}
RAW_NAME = {
    "municipios": "municipios",
    "distritos": "distritos",
    "estados": "estados",
    "paises": "paises",
    "cnae-subclasses": "cnae-subclasses",
}


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


def _meta(parquet: Path) -> dict[str, str]:
    return {
        k.decode(): v.decode()
        for k, v in (pq.read_schema(parquet).metadata or {}).items()
    }


def _read(lake: Path, dataset_id: str) -> list[dict[str, Any]]:
    parquet = _parquets(lake, dataset_id)[0]
    return pq.read_table(parquet).to_pylist()


# --- contracts packaged with the fetcher ----------------------------------------------


def test_schemas_cover_every_dataset() -> None:
    assert set(SCHEMAS) == set(DATASETS)
    assert len(DATASETS) == 6


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_is_packaged_and_found_by_importlib_resources(
    dataset_id: str,
) -> None:
    resource = (
        resources.files("ibge_referencia_fetcher")
        / "contratos"
        / f"{dataset_id}.columns.toml"
    )
    assert resource.is_file()

    contract = contrato(dataset_id)

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == dataset_id
    assert contract.version == 2
    assert contract.conformado
    assert contract.colunas_extras == "erro"
    assert contrato(dataset_id) is contract  # cached


def test_every_packaged_contract_belongs_to_a_dataset() -> None:
    folder = resources.files("ibge_referencia_fetcher") / "contratos"
    names = {
        item.name.removesuffix(".columns.toml")
        for item in folder.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert names == set(DATASETS)


def test_missing_contract_is_an_error() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_definition_names_and_descriptions(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    contract.check_definition()
    for f in contract.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        assert f.name not in RESERVADOS, f"{dataset_id}.{f.name} é reservada do motor"
        # A descrição vai para os docs: frase com ponto final.
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"
        # Só a coluna derivada não existe na fonte.
        if f.name not in DERIVED_COLUMNS.get(dataset_id, ()):
            assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
    assert [f.name for f in contract.fields] == list(SCHEMAS[dataset_id])[
        : len(contract.fields)
    ]


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_survives_a_toml_round_trip(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    again = DataContract.from_toml(contract.to_toml())

    assert again.sha256() == contract.sha256()
    assert [f.name for f in again.fields] == [f.name for f in contract.fields]


def test_glossary_names_are_used() -> None:
    """Os conceitos do glossário conformado usam o nome do glossário."""
    nomes = {f.name for d in DATASETS for f in contrato(d).fields}
    assert {
        "codigo_municipio_ibge",
        "nome_municipio",
        "codigo_uf",
        "sigla_uf",
        "nome_uf",
        "codigo_pais",
        "nome_pais",
    } <= nomes
    # A UF é a mesma coluna nos quatro datasets que a trazem.
    for dataset in ("municipios", "distritos", "estados"):
        assert {"codigo_uf", "sigla_uf", "nome_uf"} <= {
            f.name for f in contrato(dataset).fields
        }


# --- one conversion per dataset -------------------------------------------------------


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_dataset_is_converted_with_names_and_types_of_the_contract(
    dataset_id: str, raw_dir: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"

    result = converter.convert(raw_dir, lake, datasets=[dataset_id])

    assert result.errors == []
    parquets = _parquets(lake, dataset_id)
    assert len(parquets) == (2 if dataset_id == "malhas" else 1)
    for parquet in parquets:
        schema = pq.read_schema(parquet)
        assert {f.name: str(f.type) for f in schema} == SCHEMAS[dataset_id]
        # Ordem das colunas: as do contrato e, em malhas, as reservadas depois.
        assert schema.names == list(SCHEMAS[dataset_id])
        for f in schema:
            assert not pa.types.is_large_string(f.type), f.name
            assert not pa.types.is_null(f.type), f.name
            assert not pa.types.is_dictionary(f.type), f.name
            expected = tipos_logicos_esperados(f.name)
            if expected is not None:
                assert tipo_logico_de_arrow(str(f.type)) in expected, f.name
    assert check_dataset(lake / SOURCE_ID / dataset_id) == []


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_footer_records_schema_contract_and_converter(
    dataset_id: str, raw_dir: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=[dataset_id])

    for parquet in _parquets(lake, dataset_id):
        _assert_footer(parquet, dataset_id)
    descriptor = json.loads(
        (lake / SOURCE_ID / dataset_id / "_dataset.json").read_text()
    )
    assert descriptor["schema_version"] == 2
    assert descriptor["contract_version"] == 2
    assert descriptor["dataset_id"] == dataset_id


def _assert_footer(parquet: Path, dataset_id: str) -> None:
    meta = _meta(parquet)
    assert meta["quantilica.schema_version"] == "2"
    assert meta["quantilica.contract.version"] == "2"
    assert meta["quantilica.contract.id"] == dataset_id
    assert meta["quantilica.source_id"] == SOURCE_ID
    assert meta["quantilica.dataset_id"] == dataset_id
    assert meta["quantilica.contract.sha256"] == contrato(dataset_id).sha256()
    assert "ibge-referencia-fetcher" in meta["quantilica.converter"]
    assert "quantilica.cast_nulls" not in meta


def test_malhas_footer_has_the_full_contract_and_the_reserved_columns(
    raw_dir: Path, tmp_path: Path
) -> None:
    """O contrato vale em malhas como nos outros datasets; as reservadas passam."""
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=["malhas"])

    for parquet in _parquets(lake, "malhas"):
        schema = pq.read_schema(parquet)
        assert schema.names[:2] == ["codigo_municipio_ibge", "geometria_geojson"]
        assert schema.field("geom_wkb").type == pa.binary()
        assert schema.field("bbox_minx").type == pa.float64()
        meta = _meta(parquet)
        assert meta["quantilica.contract.sha256"] == contrato("malhas").sha256()


def test_malhas_contract_leaves_out_the_reserved_columns() -> None:
    names = {f.name for f in contrato("malhas").fields}
    assert names == {"codigo_municipio_ibge", "geometria_geojson"}
    assert not names & set(RESERVADOS)


@pytest.mark.parametrize("dataset_id", list(RAW_NAME))
def test_json_keys_with_other_case_and_accents_still_match(dataset_id: str) -> None:
    """O casamento do contrato ignora caixa, acento e pontuação das chaves."""
    if dataset_id == "cnae-subclasses":
        pytest.skip("o conversor achata a hierarquia: as chaves não vêm do JSON")
    rows = load_fixture(FIXTURE_FILES[dataset_id])
    frame = localidades_frame(dataset_id, rows)
    frame = frame.rename({c: c.lower().replace("-", "_") for c in frame.columns})
    conformed = conform_polars(frame, contrato(dataset_id))

    assert conformed.data.columns == list(SCHEMAS[dataset_id])
    assert conformed.missing == []


# --- values ---------------------------------------------------------------------------


def test_numeric_codes_become_text_without_changes(
    raw_dir: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=["municipios", "paises", "estados"])

    municipio = _read(lake, "municipios")[0]
    assert municipio["codigo_municipio_ibge"] == "1100015"
    assert municipio["codigo_municipio_ibge_6_digitos"] == "110001"
    assert municipio["codigo_uf"] == "11"
    assert municipio["codigo_regiao"] == "1"
    # O M49 da fonte não tem zeros à esquerda e o lake não os acrescenta.
    pais = _read(lake, "paises")[0]
    assert pais["codigo_pais"] == "4"
    assert pais["sigla_pais_iso_alfa_3"] == "AFG"
    assert _read(lake, "estados")[0]["sigla_uf"] == "RO"


def test_text_codes_keep_leading_zeros(raw_dir: Path, tmp_path: Path) -> None:
    """Código que a fonte envia como texto chega igual, com zeros à esquerda."""
    path = raw_dir / "paises" / "paises@20261209.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["pais-M49"] = "004"
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    converter.convert(raw_dir, tmp_path / "lake", datasets=["paises"])

    assert _read(tmp_path / "lake", "paises")[0]["codigo_pais"] == "004"


def test_null_values_stay_null(raw_dir: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=["paises"])

    [parquet] = _parquets(lake, "paises")
    table = pq.read_table(parquet)
    assert table.column("codigo_regiao_intermediaria_m49").null_count > 0
    assert table.column("nome_regiao_intermediaria").null_count > 0


def test_column_that_is_all_null_keeps_the_contract_type(
    raw_dir: Path, tmp_path: Path
) -> None:
    """Uma coluna vazia no arquivo inteiro não vira tipo ``null``."""
    path = raw_dir / "paises" / "paises@20261209.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        row["regiao-intermediaria-M49"] = None
        row["regiao-intermediaria-nome"] = None
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=["paises"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "paises")
    schema = pq.read_schema(parquet)
    assert schema.field("codigo_regiao_intermediaria_m49").type == pa.string()
    assert schema.field("nome_regiao_intermediaria").type == pa.string()


def test_column_missing_from_the_source_is_omitted_and_listed_as_missing(
    raw_dir: Path, tmp_path: Path
) -> None:
    """Chave opcional ausente do JSON (microrregião): coluna omitida e listada."""
    path = raw_dir / "municipios" / "municipios@20261209.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        del row["microrregiao-id"]
        del row["microrregiao-nome"]
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=["municipios"])

    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "municipios")
    schema = pq.read_schema(parquet)
    # analytics 0.24.0: a coluna do contrato que a fonte não traz não é gravada
    assert "codigo_microrregiao" not in schema.names
    assert "nome_microrregiao" not in schema.names
    faltam = json.loads(schema.metadata[b"quantilica.missing_columns"])
    assert {"codigo_microrregiao", "nome_microrregiao"} <= set(faltam)
    assert pq.read_table(parquet).num_rows == len(rows)


# --- failures -------------------------------------------------------------------


@pytest.mark.parametrize("dataset_id", ["municipios", "distritos", "estados", "paises"])
def test_extra_json_key_fails_and_names_the_column(
    dataset_id: str, raw_dir: Path, tmp_path: Path
) -> None:
    path = raw_dir / dataset_id / f"{dataset_id}@20261209.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["populacao-estimada"] = 1
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=[dataset_id])

    assert result.converted == 0
    [error] = result.errors
    assert f"{dataset_id}@20261209.json" in error
    assert "populacao-estimada" in error
    assert not _parquets(tmp_path / "lake", dataset_id)


def test_extra_property_in_a_malha_feature_fails(raw_dir: Path, tmp_path: Path) -> None:
    path = raw_dir / "malhas" / "malhas_df@20261209.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["features"][0]["properties"]["nome"] = "Brasília"
    path.write_text(json.dumps(payload), encoding="utf-8")

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=["malhas"])

    messages = [e for e in result.errors if "malhas_df" in e]
    assert len(messages) == 1 and "nome" in messages[0]
    assert result.converted == 1  # o AP continua


def test_conversion_error_message_is_complete(raw_dir: Path, tmp_path: Path) -> None:
    """A mensagem do motor vem inteira, numa linha, e não só a primeira linha."""
    path = raw_dir / "estados" / "estados@20261209.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0]["UF-pib"] = 1
    path.write_text(json.dumps(rows), encoding="utf-8")

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=["estados"])

    [error] = result.errors
    assert "\n" not in error
    assert "UF-pib" in error and "estados" in error


def test_second_run_skips_and_force_rewrites_typed(
    raw_dir: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    assert converter.convert(raw_dir, lake).errors == []

    again = converter.convert(raw_dir, lake)
    forced = converter.convert(raw_dir, lake, force=True)

    assert (again.converted, again.skipped, again.errors) == (0, 7, [])
    assert (forced.converted, forced.errors) == (7, [])
    for dataset in DATASETS:
        assert check_dataset(lake / SOURCE_ID / dataset) == []


@pytest.mark.parametrize(("dataset_id", "files"), [("estados", 1), ("malhas", 2)])
def test_changed_contract_version_reconverts_without_force(
    dataset_id: str,
    files: int,
    raw_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw_dir, lake, datasets=[dataset_id])
    contract = contrato(dataset_id)
    text = contract.to_toml().replace("contract_version = 2", "contract_version = 3")
    monkeypatch.setattr(
        "ibge_referencia_fetcher.lake.contrato",
        lambda dataset_id: DataContract.from_toml(text),
    )

    res = converter.convert(raw_dir, lake, datasets=[dataset_id])

    assert (res.converted, res.skipped, res.errors) == (files, 0, [])
    for parquet in _parquets(lake, dataset_id):
        assert _meta(parquet)["quantilica.contract.version"] == "3"
