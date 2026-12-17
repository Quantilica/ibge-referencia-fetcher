"""Cobertura de junção municipal de ``ibge-referencia/municipios``.

O dataset existe para destravar os joins municipais das outras fontes: código de
7 dígitos (IBGE, com dígito verificador), código de 6 dígitos (o de 7 sem o
dígito: SIOPE, DATASUS e outros) e a região imediata e a intermediária. Os testes
usam a resposta gravada com os 5.571 municípios.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import polars as pl
import pytest
from quantilica.analytics.geo import calc_ibge_dv, mun_6_to_7, mun_7_to_6
from quantilica.analytics.lake import scan_dataset
from quantilica.analytics.lake_tipos import conform_polars

from ibge_referencia_fetcher.constants import UF_CODES
from ibge_referencia_fetcher.lake import contrato, converter, localidades_frame

from .helpers import FIXTURE_FILES, load_fixture

LAKE_SOURCE = "ibge-referencia"


@pytest.fixture(scope="module")
def municipios(municipios_completo: list[dict[str, Any]]) -> pl.DataFrame:
    """Os 5.571 municípios com os nomes e tipos do contrato (como no lake)."""
    bruto = localidades_frame("municipios", municipios_completo)
    return cast("pl.DataFrame", conform_polars(bruto, contrato("municipios")).data)


def test_tem_os_5571_municipios(municipios: pl.DataFrame) -> None:
    assert municipios.height == 5571
    assert municipios["codigo_municipio_ibge"].n_unique() == 5571


# Códigos que o IBGE publica com dígito verificador fora do algoritmo (módulo 10
# do código de 6 dígitos). São códigos oficiais e não erro de leitura: por isso o
# lake guarda o de 7 dígitos como vem e o de 6 como coluna, e a junção entre os
# dois é por igualdade, nunca por recálculo do dígito.
DV_FORA_DO_ALGORITMO = {
    "2201919",  # Bom Princípio do Piauí
    "2201988",  # Brejo do Piauí
    "2202251",  # Canavieira
    "2611533",  # Quixaba
    "3117836",  # Cônego Marinho
    "3152131",  # Ponto Chique
    "4305871",  # Coronel Barros
    "5203939",  # Buriti de Goiás
    "5203962",  # Buritinópolis
}


def test_codigo_de_7_digitos_e_o_dv_so_difere_nas_excecoes_do_ibge(
    municipios: pl.DataFrame,
) -> None:
    fora = set()
    for code in municipios["codigo_municipio_ibge"]:
        assert len(code) == 7 and code.isdigit()
        if calc_ibge_dv(code[:6]) != int(code[6]):
            fora.add(code)
    assert fora == DV_FORA_DO_ALGORITMO


def test_codigo_de_6_digitos_e_unico_e_e_prefixo_do_de_7(
    municipios: pl.DataFrame,
) -> None:
    """Sem colisão: o de 6 dígitos identifica um município; é o de 7 sem o dígito."""
    assert municipios["codigo_municipio_ibge_6_digitos"].n_unique() == 5571
    for code7, code6 in zip(
        municipios["codigo_municipio_ibge"],
        municipios["codigo_municipio_ibge_6_digitos"],
        strict=True,
    ):
        assert len(code6) == 6 and code7[:6] == code6
        assert mun_7_to_6(code7) == int(code6)


def test_junta_codigo_de_6_digitos_sem_recalcular_o_dv(
    municipios: pl.DataFrame,
) -> None:
    """Um código de 6 dígitos (SIOPE, DATASUS) volta ao de 7 pela tabela, mesmo nas
    nove exceções, em que recalcular o dígito pelo Módulo 10 daria outro código."""
    externa = pl.DataFrame({"codigo_6": ["110001", "220191", "320530", "520396"]})
    juntado = externa.join(
        municipios,
        left_on="codigo_6",
        right_on="codigo_municipio_ibge_6_digitos",
        how="left",
    )
    assert juntado["codigo_municipio_ibge"].to_list() == [
        "1100015",
        "2201919",
        "3205309",
        "5203962",
    ]
    assert calc_ibge_dv("220191") != 9  # o Módulo 10 puro erra nas exceções


def test_mun_6_to_7_do_analytics_confere_com_a_tabela(
    municipios: pl.DataFrame,
) -> None:
    """Fora das nove exceções o ``mun_6_to_7`` concorda com a tabela em qualquer
    versão do analytics. Nas nove, o analytics com a tabela de exceções devolve o
    código oficial e o anterior recalculava o dígito; o piso do pacote admite os dois,
    então o teste aceita qualquer um e não fixa a versão."""
    for code7, code6 in zip(
        municipios["codigo_municipio_ibge"],
        municipios["codigo_municipio_ibge_6_digitos"],
        strict=True,
    ):
        obtido = mun_6_to_7(code6)
        if code7 in DV_FORA_DO_ALGORITMO:
            recalculado = int(code6) * 10 + calc_ibge_dv(code6)
            assert obtido in {int(code7), recalculado}, code7
        else:
            assert obtido == int(code7), code7


def test_regiao_imediata_e_intermediaria_em_todos(municipios: pl.DataFrame) -> None:
    for col in (
        "codigo_regiao_imediata",
        "nome_regiao_imediata",
        "codigo_regiao_intermediaria",
        "nome_regiao_intermediaria",
    ):
        assert municipios[col].null_count() == 0, col
    assert municipios["codigo_regiao_imediata"].str.len_chars().unique().to_list() == [
        6
    ]
    assert municipios[
        "codigo_regiao_intermediaria"
    ].str.len_chars().unique().to_list() == [4]
    # Cada região imediata pertence a uma só intermediária.
    pares = municipios.select(
        "codigo_regiao_imediata", "codigo_regiao_intermediaria"
    ).unique()
    assert pares["codigo_regiao_imediata"].n_unique() == pares.height
    # 510 imediatas e 133 intermediárias (divisão regional de 2017).
    assert municipios["codigo_regiao_imediata"].n_unique() == 510
    assert municipios["codigo_regiao_intermediaria"].n_unique() == 133


def test_uf_do_codigo_bate_com_a_uf_da_linha(municipios: pl.DataFrame) -> None:
    for code, codigo_uf, sigla in zip(
        municipios["codigo_municipio_ibge"],
        municipios["codigo_uf"],
        municipios["sigla_uf"],
        strict=True,
    ):
        assert code[:2] == codigo_uf == UF_CODES[sigla]
    assert municipios["sigla_uf"].n_unique() == 27


def test_regioes_ficam_dentro_da_uf(municipios: pl.DataFrame) -> None:
    for col in ("codigo_regiao_imediata", "codigo_regiao_intermediaria"):
        assert (municipios[col].str.slice(0, 2) == municipios["codigo_uf"]).all(), col


def test_junta_com_distritos_estados_e_malhas(raw_dir: Path, tmp_path: Path) -> None:
    """Os códigos dos outros datasets achados no lake apontam para ``municipios``."""
    lake = tmp_path / "lake"
    # Lake com a lista completa de municípios no lugar da amostra.
    import json

    completo = load_fixture("municipios.json.gz")
    (raw_dir / "municipios" / "municipios@20261209.json").write_text(
        json.dumps(completo, ensure_ascii=False), encoding="utf-8"
    )
    assert converter.convert(raw_dir, lake).errors == []

    def read(dataset: str) -> pl.DataFrame:
        return scan_dataset(lake / LAKE_SOURCE / dataset).collect()

    mun = read("municipios")
    dist = read("distritos")
    ufs = read("estados")
    malhas = read("malhas")

    assert set(dist["codigo_municipio_ibge"]) <= set(mun["codigo_municipio_ibge"])
    assert set(malhas["codigo_municipio_ibge"]) <= set(mun["codigo_municipio_ibge"])
    assert set(mun["codigo_uf"]) == set(ufs["codigo_uf"])
    # A malha do AP (16 municípios) cobre todos os municípios do AP; a do DF, o único.
    for uf in ("AP", "DF"):
        em_malha = set(malhas.filter(pl.col("uf") == uf)["codigo_municipio_ibge"])
        assert em_malha == set(
            mun.filter(pl.col("sigla_uf") == uf)["codigo_municipio_ibge"]
        )
    # Um distrito traz a mesma classificação regional do seu município.
    juntado = dist.join(mun, on="codigo_municipio_ibge", suffix="_mun")
    assert juntado.height == dist.height
    assert (
        juntado["codigo_regiao_imediata"] == juntado["codigo_regiao_imediata_mun"]
    ).all()
    assert (
        juntado["codigo_regiao_intermediaria"]
        == juntado["codigo_regiao_intermediaria_mun"]
    ).all()


def test_codigo_fora_do_formato_e_recusado() -> None:
    rows = load_fixture(FIXTURE_FILES["municipios"])
    rows[0]["municipio-id"] = 110001
    with pytest.raises(ValueError, match="7 dígitos"):
        localidades_frame("municipios", rows)


# ---------------------------------------------------------------------------
# Cobertura contra o lake local publicado (só leitura)
# ---------------------------------------------------------------------------
#
# Critério de "sem perda de linhas" (plano da safra de dezembro, junção municipal):
# juntar à esquerda as linhas de uma fonte com ``municipios`` pelo código municipal
# (1) não muda a contagem de linhas, porque a chave da tabela é única, e
# (2) deixa sem município no máximo ``LIMIAR_PERDA_LINHAS`` das linhas com código e
#     ``LIMIAR_PERDA_DISTINTOS`` dos códigos distintos. A referência é a resposta
#     gravada com os 5.571 municípios (a mesma que o conversor publica); o lake do
#     ``ibge-referencia`` ainda não está publicado.
# Os limiares ficam acima do que o lake mostrou em 16/12/2026 (SIM: 0,11% das linhas
# sem município, todas ``<UF>0000``; RFB por nome e UF: 0,18% das linhas e 0,43% dos
# distintos) e abaixo do que seria uma junção quebrada.
LIMIAR_PERDA_LINHAS = 0.005
LIMIAR_PERDA_DISTINTOS = 0.01
# A base territorial do DATASUS (``tb_municip``) traz também os municípios extintos
# (153 em 16/12/2026): é o único dataset em que a fonte tem MAIS códigos que a tabela.
MAX_EXTRAS_BASE_TERRITORIAL = 300

# (fonte, dataset, coluna, dígitos do código). O DATASUS usa o código de 6 dígitos; o
# SICONFI, o de 7. Só colunas de município de residência/ocorrência/estabelecimento.
CODIGOS_DATASUS = [
    ("sim-do-cid10", "codmunres", 6),
    ("sih-rd", "munic_res", 6),
    ("cnes-st", "codufmun", 6),
    ("sinan-deng", "id_municip", 6),
]


def _lake_local() -> Path:
    return Path(os.environ.get("QUANTILICA_LAKE_DIR") or "/mnt/hd4tb/lake")


def _estado_do_lake() -> Path:
    return Path(
        os.environ.get("QUANTILICA_LAKE_ESTADO")
        or Path.home() / ".local/state/quantilica/lake-estado.json"
    )


def _exigir_fonte_publicada(lake: Path, fonte: str) -> Path:
    """Pasta da fonte no lake local, ou ``pytest.skip`` se ela não estiver publicada.

    Publicada = a pasta existe, não está em atualização (``_em-atualizacao.json``) e,
    havendo arquivo de estado do lake, ele a registra como ``publicado``."""
    pasta = lake / fonte
    if not pasta.is_dir():
        pytest.skip(f"lake local sem a fonte {fonte!r} em {lake}")
    if (pasta / "_em-atualizacao.json").exists():
        pytest.skip(f"fonte {fonte!r} em atualização no lake local")
    estado = _estado_do_lake()
    if estado.is_file():
        try:
            fontes = json.loads(estado.read_text(encoding="utf-8")).get("fontes", {})
        except (OSError, ValueError):
            fontes = {}
        resultado = (fontes.get(fonte) or {}).get("resultado")
        if fontes and resultado != "publicado":
            pytest.skip(f"fonte {fonte!r} não está publicada no lake ({resultado!r})")
    return pasta


def _ultimo_parquet(pasta: Path, dataset: str) -> Path:
    """O Parquet mais recente do dataset (último na ordem do caminho, que é a da
    partição ``ano=/mes=``)."""
    arquivos = sorted((pasta / dataset).rglob("*.parquet"))
    if not arquivos:
        pytest.skip(f"dataset {pasta.name}/{dataset} sem Parquet no lake local")
    return arquivos[-1]


@pytest.fixture(scope="module")
def lake_local() -> Path:
    lake = _lake_local()
    if not lake.is_dir():
        pytest.skip(f"lake local ausente: {lake}")
    return lake


@dataclass(frozen=True)
class Cobertura:
    linhas: int  # linhas com código
    sem_municipio: int  # dessas, as que não acharam município
    distintos: int
    distintos_sem_municipio: int
    desconhecidos: frozenset[str]  # códigos distintos sem município

    @property
    def perda_linhas(self) -> float:
        return self.sem_municipio / self.linhas

    @property
    def perda_distintos(self) -> float:
        return self.distintos_sem_municipio / self.distintos


def medir_cobertura(
    codigos: pl.Series, municipios: pl.DataFrame, digitos: int
) -> Cobertura:
    """Junta à esquerda ``codigos`` (6 ou 7 dígitos) com ``municipios`` e mede a perda.

    Falha se a junção mudar a contagem de linhas (chave duplicada na referência)."""
    chave = (
        "codigo_municipio_ibge_6_digitos" if digitos == 6 else "codigo_municipio_ibge"
    )
    consumidor = pl.DataFrame({"codigo": codigos.cast(pl.Utf8)}).filter(
        pl.col("codigo").is_not_null()
    )
    referencia = municipios.select(
        pl.col(chave).alias("codigo"), pl.col("codigo_municipio_ibge").alias("ibge_id")
    )
    juntado = consumidor.join(referencia, on="codigo", how="left")
    assert juntado.height == consumidor.height, "a junção mudou a contagem de linhas"
    sem = juntado.filter(pl.col("ibge_id").is_null())
    desconhecidos = frozenset(sem["codigo"].unique().to_list())
    return Cobertura(
        linhas=consumidor.height,
        sem_municipio=sem.height,
        distintos=consumidor["codigo"].n_unique(),
        distintos_sem_municipio=len(desconhecidos),
        desconhecidos=desconhecidos,
    )


def _exigir_cobertura(cob: Cobertura) -> None:
    assert cob.linhas > 0
    assert cob.perda_linhas <= LIMIAR_PERDA_LINHAS, cob
    assert cob.perda_distintos <= LIMIAR_PERDA_DISTINTOS, cob


def _municipio_ignorado_da_uf(codigo: str) -> bool:
    """``<UF>0000``: o DATASUS registra assim o município ignorado dentro da UF."""
    return codigo.endswith("0000") and codigo[:2] in set(UF_CODES.values())


def test_medir_cobertura_conta_a_perda_e_mantem_as_linhas(
    municipios: pl.DataFrame,
) -> None:
    codigos = pl.Series(["110001", "110001", "330000", None, "999999"])
    cob = medir_cobertura(codigos, municipios, 6)
    assert (cob.linhas, cob.sem_municipio) == (4, 2)
    assert (cob.distintos, cob.distintos_sem_municipio) == (3, 2)
    assert cob.desconhecidos == {"330000", "999999"}
    assert cob.perda_linhas == 0.5
    assert _municipio_ignorado_da_uf("330000")
    assert not _municipio_ignorado_da_uf("999999")


def test_medir_cobertura_recusa_referencia_com_chave_duplicada(
    municipios: pl.DataFrame,
) -> None:
    duplicada = pl.concat([municipios, municipios.head(1)])
    with pytest.raises(AssertionError, match="contagem de linhas"):
        medir_cobertura(pl.Series(["110001"]), duplicada, 6)


def test_fonte_nao_publicada_e_pulada(tmp_path: Path) -> None:
    (tmp_path / "siconfi").mkdir()
    (tmp_path / "siconfi" / "_em-atualizacao.json").write_text("{}")
    with pytest.raises(pytest.skip.Exception, match="em atualização"):
        _exigir_fonte_publicada(tmp_path, "siconfi")
    with pytest.raises(pytest.skip.Exception, match="sem a fonte"):
        _exigir_fonte_publicada(tmp_path, "datasus")


@pytest.mark.parametrize(
    ("dataset", "coluna", "digitos"),
    CODIGOS_DATASUS,
    ids=[f"{d}.{c}" for d, c, _ in CODIGOS_DATASUS],
)
def test_datasus_cobre_o_codigo_de_6_digitos(
    lake_local: Path,
    municipios: pl.DataFrame,
    dataset: str,
    coluna: str,
    digitos: int,
) -> None:
    pasta = _exigir_fonte_publicada(lake_local, "datasus")
    arquivo = _ultimo_parquet(pasta, dataset)
    codigos = pl.read_parquet(arquivo, columns=[coluna])[coluna]
    cob = medir_cobertura(codigos, municipios, digitos)
    _exigir_cobertura(cob)
    # O que não acha município é só "município ignorado da UF" (<UF>0000), nunca um
    # código de 6 dígitos que a tabela devesse conhecer.
    assert all(_municipio_ignorado_da_uf(c) for c in cob.desconhecidos), sorted(
        cob.desconhecidos
    )[:10]


def test_base_territorial_do_datasus_tem_todos_os_municipios(
    lake_local: Path, municipios: pl.DataFrame
) -> None:
    pasta = _exigir_fonte_publicada(lake_local, "datasus")
    arquivo = _ultimo_parquet(pasta, "base-territorial-tb-municip")
    base = pl.read_parquet(arquivo, columns=["co_municip", "co_municdv"])
    codigos6 = set(base["co_municip"].drop_nulls())
    assert set(municipios["codigo_municipio_ibge_6_digitos"]) <= codigos6
    # A de 7 dígitos (com o DV da fonte) é a mesma da tabela, inclusive nas nove
    # exceções do dígito verificador.
    codigos7 = set(base["co_municdv"].drop_nulls())
    assert set(municipios["codigo_municipio_ibge"]) <= codigos7
    assert len(codigos6 - set(municipios["codigo_municipio_ibge_6_digitos"])) <= (
        MAX_EXTRAS_BASE_TERRITORIAL
    )


def test_siconfi_entes_cobre_o_codigo_de_7_digitos(
    lake_local: Path, municipios: pl.DataFrame
) -> None:
    pasta = _exigir_fonte_publicada(lake_local, "siconfi")
    arquivo = _ultimo_parquet(pasta, "entes")
    entes = pl.read_parquet(arquivo, columns=["cod_ibge"])["cod_ibge"].cast(pl.Utf8)
    # União e estados têm código de 1 e 2 dígitos; só os municípios têm 7.
    municipais = entes.filter(entes.str.len_chars() == 7)
    assert municipais.len() > 5000
    cob = medir_cobertura(municipais, municipios, 7)
    _exigir_cobertura(cob)
    assert cob.sem_municipio == 0, sorted(cob.desconhecidos)[:10]
    # E o caminho inverso: nenhum município da tabela fica fora dos entes.
    assert set(municipios["codigo_municipio_ibge"]) <= set(municipais)


def _nome_normalizado(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento).strip().upper()


def test_rfb_cnpj_cobre_os_municipios_por_nome_e_uf(
    lake_local: Path, municipios: pl.DataFrame
) -> None:
    """O ``municipio`` do ``rfb-cnpj`` é o código da Receita (4 dígitos), não o do
    IBGE: a ponte é o nome em ``rfb-cnpj/municipios``, junto com a UF do
    estabelecimento. Mede a cobertura sobre os estabelecimentos do país (UF ``EX``,
    exterior, fica de fora)."""
    pasta = _exigir_fonte_publicada(lake_local, "rfb-cnpj")
    receita = pl.read_parquet(
        _ultimo_parquet(pasta, "municipios"), columns=["codigo", "descricao"]
    )
    assert receita["codigo"].n_unique() == receita.height
    grupos = (
        pl.scan_parquet(_ultimo_parquet(pasta, "estabelecimentos"))
        .filter(pl.col("uf") != "EX")
        .group_by("uf", "municipio")
        .agg(pl.len().alias("estabelecimentos"))
        .collect()
    )
    nomes = receita.with_columns(
        pl.col("descricao")
        .map_elements(_nome_normalizado, return_dtype=pl.Utf8)
        .alias("nome")
    ).select(pl.col("codigo").alias("municipio"), "nome")
    ibge = municipios.select(
        pl.col("sigla_uf").alias("uf"),
        pl.col("nome_municipio")
        .map_elements(_nome_normalizado, return_dtype=pl.Utf8)
        .alias("nome"),
        pl.col("codigo_municipio_ibge").alias("ibge_id"),
    )
    # nome + UF identifica um município do IBGE (sem homônimos dentro da UF)
    assert ibge.select("uf", "nome").unique().height == ibge.height
    juntado = grupos.join(nomes, on="municipio", how="left").join(
        ibge, on=["uf", "nome"], how="left"
    )
    assert juntado.height == grupos.height, "a junção mudou o número de grupos"
    assert juntado["nome"].null_count() == 0, "código da Receita sem nome em municipios"
    sem = juntado.filter(pl.col("ibge_id").is_null())
    total = int(grupos["estabelecimentos"].sum())
    perda_linhas = int(sem["estabelecimentos"].sum()) / total
    perda_distintos = sem.height / juntado.height
    assert total > 50_000_000  # o retrato inteiro, não uma amostra
    assert perda_linhas <= LIMIAR_PERDA_LINHAS, (perda_linhas, sem.head(10))
    assert perda_distintos <= LIMIAR_PERDA_DISTINTOS, (perda_distintos, sem.head(10))
