"""Tests for the optional lake inventory (``LakeConverter.inventory``)."""

from __future__ import annotations

from pathlib import Path

from quantilica.core.lake import Planned, converter_inventory

from ibge_referencia_fetcher.lake import DATASETS, converter


def _write(path: Path, content: bytes = b"[]") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _by_path(items: list[Planned]) -> dict[Path, Planned]:
    return {Path(item.path): item for item in items}


def test_inventory_roteia_cada_arquivo_ao_seu_dataset(raw_dir: Path) -> None:
    items = _by_path(converter.inventory(raw_dir))

    assert len(items) == 7
    for dataset in DATASETS:
        for path in (raw_dir / dataset).glob("*.json"):
            assert items[path] == Planned(path, dataset=dataset)


def test_inventory_marca_versoes_anteriores_como_superadas(raw_dir: Path) -> None:
    antigo = _write(raw_dir / "estados" / "estados@20261101.json")
    sidecar = _write(raw_dir / "estados" / "estados@20261101.json.manifest.json")
    resto = _write(raw_dir / "estados" / "estados@20261209.json.tmp")
    items = _by_path(converter.inventory(raw_dir))

    assert items[antigo] == Planned(antigo, skip_reason="superado")
    assert items[raw_dir / "estados" / "estados@20261209.json"].dataset == "estados"
    assert sidecar not in items and resto not in items


def test_inventory_uma_versao_por_uf_nas_malhas(raw_dir: Path) -> None:
    antigo = _write(raw_dir / "malhas" / "malhas_df@20261001.json")
    items = _by_path(converter.inventory(raw_dir))

    assert items[antigo].skip_reason == "superado"
    vigentes = [
        i for i in items.values() if i.dataset == "malhas" and i.skip_reason is None
    ]
    assert len(vigentes) == 2  # DF e AP, cada um na sua versão mais nova


def test_inventory_arquivo_de_fora_dos_datasets_e_nao_tabular(raw_dir: Path) -> None:
    lixo = _write(raw_dir / "leia-me.txt", b"x")
    items = _by_path(converter.inventory(raw_dir))
    assert items[lixo] == Planned(lixo, skip_reason="nao_tabular")


def test_inventory_malha_com_uf_desconhecida_fica_sem_dataset(
    raw_dir: Path,
) -> None:
    estranho = _write(raw_dir / "malhas" / "malhas_xx@20261209.json")
    items = _by_path(converter.inventory(raw_dir))

    assert items[estranho].dataset is None
    assert items[estranho].skip_reason is None


def test_convert_malha_com_uf_desconhecida_e_erro(
    tmp_path: Path, raw_dir: Path
) -> None:
    import shutil

    estranho = raw_dir / "malhas" / "malhas_xx@20261209.json"
    shutil.copy(raw_dir / "malhas" / "malhas_df@20261209.json", estranho)

    result = converter.convert(raw_dir, tmp_path / "lake", datasets=["malhas"])

    assert any("malhas_xx" in e and "UF não reconhecida" in e for e in result.errors)
    assert result.converted == 2  # DF e AP convertidos; o estranho, não


def test_inventory_de_pasta_inexistente_e_vazio(tmp_path: Path) -> None:
    assert converter.inventory(tmp_path / "nada") == []


def test_converter_inventory_do_core_enxerga_o_inventario(raw_dir: Path) -> None:
    items = converter_inventory(converter, raw_dir)
    assert items is not None and len(items) == 7


def test_todo_arquivo_com_dataset_vira_parquet(raw_dir: Path, tmp_path: Path) -> None:
    """O inventário e o ``convert`` concordam: cada item com dataset gera Parquet."""
    lake = tmp_path / "lake"
    assert converter.convert(raw_dir, lake).errors == []
    esperado = [
        i for i in converter.inventory(raw_dir) if i.dataset and not i.skip_reason
    ]
    parquets = list((lake / "ibge-referencia").rglob("*.parquet"))
    assert len(parquets) == len(esperado)
