# ibge-referencia-fetcher

[![CI](https://github.com/Quantilica/ibge-referencia-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/ibge-referencia-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive das referências territoriais e classificações do **Instituto Brasileiro de Geografia e Estatística (IBGE)** (`ibge-referencia`), parte do ecossistema [Quantilica](https://quantilica.com).

É a tabela que destrava os joins municipais: o código do município de **7 e de 6 dígitos**, a região geográfica **imediata e intermediária**, distritos, estados, países, as subclasses da **CNAE** e as **malhas** municipais por UF. Não traz população nem PIB municipal (essas séries vêm do SIDRA, pelo `ibge-sidra-fetcher`).

| Dataset | Conteúdo | Origem (API do IBGE) |
|---|---|---|
| `municipios` | 5.571 municípios com código de 7 e de 6 dígitos, micro, meso, região imediata e intermediária, UF e região | `localidades/municipios?view=nivelado` |
| `distritos` | 10.751 distritos com a hierarquia do município | `localidades/distritos?view=nivelado` |
| `estados` | 27 UFs | `localidades/estados?view=nivelado` |
| `paises` | 193 países e territórios (M49, ISO) | `localidades/paises?view=nivelado` |
| `cnae-subclasses` | 1.332 subclasses da CNAE com a hierarquia até a seção | `cnae/subclasses` |
| `malhas` | contorno dos municípios por UF (GeoJSON, qualidade mínima), partição `uf` | `malhas/estados/<UF>` |

Documentação dos dados, com o dicionário de todas as variáveis, em [`docs/`](docs/README.md).

## O lake

O Parquet é **tipado** e tem nomes descritivos em português (`municipio-id` → `codigo_municipio_ibge`; `UF-sigla` → `sigla_uf`; `UF-nome` → `nome_uf`; `municipio-nome` → `nome_municipio`). Os códigos que a API envia como número (municípios, UFs, regiões, M49) continuam **texto**, para não perder o formato; as subclasses da CNAE e os demais códigos também. Não há datas nem valores numéricos nestes datasets: todas as colunas de dados são `string`, e em `malhas` entram, fora do contrato, `geom_wkb` (binário) e `bbox_minx`, `bbox_miny`, `bbox_maxx` e `bbox_maxy` (`float64`).

### Contrato de colunas

Cada dataset tem um contrato de colunas, um arquivo `contratos/<dataset>.columns.toml` empacotado com o fetcher. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, a chave do JSON que a alimenta (`nome_na_fonte`), o tipo e a descrição de cada coluna. O conversor o lê por `ibge_referencia_fetcher.lake.contrato(dataset)` e o aplica na escrita; o rodapé do arquivo registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão.

- Uma chave do JSON que o contrato não declara **faz a conversão do arquivo falhar**, com o nome da chave na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- A hierarquia aninhada da CNAE é achatada em colunas (`codigo_classe`, `codigo_grupo`, `codigo_divisao`, `codigo_secao`...). As três listas de textos (notas e atividades) ficam como **texto JSON** (`observacoes_subclasse_json`, `atividades_subclasse_json`, `observacoes_classe_json`), porque o contrato ainda não tem tipo de lista.
- Em `malhas` o contrato cobre `codigo_municipio_ibge` e `geometria_geojson`; as colunas reservadas `geom_wkb` e `bbox_*` ficam fora dele, e o conversor aplica o contrato por conta própria antes de escrever. Por isso o rodapé dos Parquet de `malhas` ainda não leva `quantilica.contract.*` (o descritor do dataset leva `schema_version` 2).
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos dos cinco datasets de localidades e CNAE, sem `--force`.

## Instalação

### Via CLI Quantilica (recomendado)

```bash
quantilica install ibge-referencia
```

Para instalar com suporte à conversão Parquet Lake:

```bash
quantilica install ibge-referencia --extra analysis
```

### Como biblioteca Python

```bash
uv add ibge-referencia-fetcher --index https://index.quantilica.com/simple/
```

Com o extra de análise analítica:

```bash
uv add 'ibge-referencia-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

### Verificar a procedência

Os wheels e sdists das releases têm atestação de build (SLSA, assinada pelo workflow de release deste repositório). Para conferir um arquivo baixado:

```bash
gh attestation verify <arquivo>.whl --repo Quantilica/ibge-referencia-fetcher
```

## Uso via CLI

```bash
# Listar o catálogo (todos os datasets e as 27 malhas)
quantilica ibge-referencia list

# Verificar a API
quantilica ibge-referencia check

# Baixar para o diretório local bruto (um grupo, vários ou todos)
quantilica ibge-referencia sync municipios estados -o /data/ibge-referencia
quantilica ibge-referencia sync localidades cnae malhas -o /data/ibge-referencia

# Converter o acervo bruto para o Universal Hive Parquet Lake
quantilica ibge-referencia convert -i /data/ibge-referencia -o /data/lake
```

Os grupos são os datasets (`municipios`, `distritos`, `estados`, `paises`, `cnae-subclasses`, `malhas`); `localidades` abre os quatro primeiros e `padrao`, todos.

## Como a coleta decide

A API do IBGE não informa `ETag` nem `Last-Modified` e responde 405 a `HEAD`. O `check` usa `head_or_get` e manda baixar; o `sync` decide pelo conteúdo (sha256): uma resposta igual à última versão não cria arquivo novo, e uma diferente vira uma versão nova do bruto, ao lado da antiga. Antes de entrar no acervo, cada JSON é conferido (lista não vazia, chaves esperadas, `FeatureCollection` com geometria e prefixo da UF), e uma resposta de outro formato é recusada.

## Exemplo: juntar um código de 6 dígitos ao de 7

```python
import polars as pl
from quantilica.analytics.lake import scan_dataset

municipios = scan_dataset("lake/ibge-referencia/municipios").collect()

# Uma base que traz o município com 6 dígitos (por exemplo, do SUS)
base = pl.DataFrame({"codigo_municipio": ["110001", "220191"], "valor": [1, 2]})

base.join(
    municipios,
    left_on="codigo_municipio",
    right_on="codigo_municipio_ibge_6_digitos",
)
```

Junte pelo código de 6 dígitos da tabela e **não recalcule o dígito verificador** a partir dos seis primeiros: nove códigos oficiais têm dígito fora do algoritmo (veja a página de `municipios`).

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes. Os dados são do IBGE: cite a fonte.
