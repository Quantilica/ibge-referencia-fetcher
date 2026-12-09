# ibge-referencia-fetcher

[![CI](https://github.com/Quantilica/ibge-referencia-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/ibge-referencia-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive para dados abertos de **Referências territoriais e classificações do IBGE** (`ibge-referencia`), parte do ecossistema [Quantilica](https://quantilica.com).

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

## Uso via CLI

```bash
# Listar conjuntos disponíveis
quantilica ibge-referencia list

# Verificar novos arquivos e frescor
quantilica ibge-referencia check

# Sincronizar arquivos para o diretório local bruto
quantilica ibge-referencia sync -o /data/ibge-referencia

# Converter acervo bruto para o Universal Hive Parquet Lake
quantilica ibge-referencia convert /data/ibge-referencia /data/lake
```

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes.
