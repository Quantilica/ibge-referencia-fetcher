---
dataset:
  id: malhas
  fonte: ibge-referencia
  titulo: "Malhas municipais por UF"
  resumo: "O contorno de cada município, uma malha GeoJSON por UF, em qualidade mínima."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/malhas?versao=3
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "um município (a feição de uma malha)"
  granularidade: {espacial: "município", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "GeoJSON (`application/vnd.geo+json`), um `FeatureCollection` por UF, uma feição por município, só com a propriedade `codarea`"
  lake: {estado: convertido, particoes: [uf], chave: [codigo_municipio_ibge], colunas: 7}
  unidades_de_medida:
    bbox_minx: "graus decimais (longitude)"
    bbox_miny: "graus decimais (latitude)"
    bbox_maxx: "graus decimais (longitude)"
    bbox_maxy: "graus decimais (latitude)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-19
  versao_fetcher: 0.2.0
---

# Malhas municipais por UF

## Resumo

O contorno dos municípios de cada UF, na malha da API de malhas do IBGE (versão 3), com `intrarregiao=municipio` e `qualidade=minima`. Cada linha é um município, com a geometria em GeoJSON, em WKB e o envelope. As malhas de setor censitário e a base cartográfica ficam fora deste dataset.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/malhas` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/malhas?versao=3 |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | um município (a feição de uma malha) |
| Granularidade | espacial: município; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | GeoJSON (`application/vnd.geo+json`), um `FeatureCollection` por UF, uma feição por município, só com a propriedade `codarea` |
| Estado no lake | convertido |
| Partições | `uf` |
| Chave | `codigo_municipio_ibge` |
| Colunas | 7 |
| Unidades de medida | `bbox_minx`: graus decimais (longitude); `bbox_miny`: graus decimais (latitude); `bbox_maxx`: graus decimais (longitude); `bbox_maxy`: graus decimais (latitude) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-19 |
| Versão do fetcher | 0.2.0 |

## Origem e coleta

- O fetcher baixa uma malha por UF: `https://servicodados.ibge.gov.br/api/v3/malhas/estados/<UF>?formato=application/vnd.geo%2Bjson&intrarregiao=municipio&qualidade=minima`, de poucos KB (DF) a algumas centenas (SP).
- O `+` de `vnd.geo+json` vai codificado (`%2B`). Com o `+` cru a API lê um espaço e devolve SVG, não GeoJSON; o conteúdo recebido é conferido e um SVG não entra no acervo.
- A API não informa `ETag` nem `Last-Modified`. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, cada UF fica em `malhas/malhas_<uf>@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido: `FeatureCollection` não vazio, cada feição com `codarea` de 7 dígitos que começa pelo código da UF do arquivo, e com geometria.
- Conferido em 2026-12-09 em três UFs (AC, AP e DF) e em 2026-12-17 nas 27 UFs, todas convertidas sem erro.

## Conteúdo

- Unidade de análise: um município (uma feição).
- Cobertura real conferida em 2026-12-17: 5.570 municípios nas 27 UFs (por exemplo AC 22, AP 16, com `Polygon` e `MultiPolygon`, DF 1, SP 645). Todo `codarea` existe em `municipios`. **Falta um município**: `5101837` (Boa Esperança do Norte, MT), o único dos 5.571 sem feição na malha, e também o único sem microrregião e mesorregião em `municipios`. Nas outras UFs a malha traz todos os municípios da UF.
- O fetcher pede a malha vigente na data da coleta, sem ano de referência.

## Variáveis

Descrições conferidas contra as respostas de 2026-12-09 e 2026-12-17. A fonte só traz `codarea` e a geometria; as demais colunas (`geom_wkb` e o envelope `bbox_*`) são acrescentadas pelo conversor a partir da geometria, são nomes reservados do lake para geometrias e **não fazem parte do contrato de colunas**, por isso não estão na tabela abaixo: `geom_wkb` é binário (WKB) e `bbox_minx`, `bbox_miny`, `bbox_maxx` e `bbox_maxy` são `float64`, em graus. A coluna `uf` é a partição (veja "No lake").

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_municipio_ibge` | `codarea` | texto | Código IBGE do município da feição, com sete dígitos; junta com o dataset de municípios. | — | — |
| `geometria_geojson` | `geometry` | texto | Geometria do município (Polygon ou MultiPolygon) como GeoJSON em texto, sem espaços, em graus decimais (SIRGAS 2000, longitude e latitude), qualidade mínima da API. É a geometria da fonte; a mesma geometria em WKB está em `geom_wkb`. | — | — |

## No lake

- Dataset `ibge-referencia/malhas`, particionado por `uf` (sigla, texto): um Parquet por UF, `uf=AC/malhas_ac.parquet`. A coluna `uf` está no caminho, não dentro do arquivo.
- O Parquet é tipado: o contrato de colunas do fetcher (`contratos/malhas.columns.toml`) dá o nome e o tipo de `codigo_municipio_ibge` (a propriedade `codarea`, preservada como texto) e de `geometria_geojson` (a geometria da fonte, GeoJSON em texto). Uma propriedade nova nas feições que o contrato não declara faz a conversão da UF falhar, com o nome na mensagem.
- Colunas acrescentadas, por pedido da norma do lake para geometrias e fora do contrato: `geom_wkb` e o envelope `bbox_minx`, `bbox_miny`, `bbox_maxx` e `bbox_maxy`, calculados da geometria da fonte, sem reprojetar (a malha vem em SIRGAS 2000, em longitude e latitude).
- Nomes das colunas na versão anterior do lake, para quem tem consumidor a migrar: `codarea` → `codigo_municipio_ibge`; `geometry` → `geometria_geojson`; `geom_wkb` e `bbox_*` não mudam. A mudança exige reconstruir o lake da fonte a partir do bruto; `convert --force` por cima de um lake antigo misturaria colunas antigas e novas.
- O conversor recusa uma malha cujos `codarea` não comecem pelo código da UF do nome do arquivo.

## Cuidados de uso

- **A malha é de qualidade mínima**: o contorno é simplificado para ocupar poucos KB (o DF tem 954 bytes). Serve para mapas e para localizar municípios; **não** serve para medir área ou perímetro, nem para decidir a que município pertence um ponto perto da divisa.
- **O `+` do formato precisa ir como `%2B`** na URL; sem isso a API devolve SVG. O fetcher faz isso e recusa o SVG.
- **A geometria vem duas vezes** (`geometria_geojson` em GeoJSON e `geom_wkb`), com o mesmo conteúdo; use a que o seu motor lê melhor.
- **O envelope** (`bbox_*`) permite filtrar por área pelas estatísticas do Parquet sem extensão geoespacial.
- A malha não traz nome nem UF por feição; junte com `municipios` pelo `codigo_municipio_ibge`.

## Exemplos

Municípios do Amapá com o envelope, juntados à tabela de municípios.

```python
import duckdb

duckdb.sql("""
    SELECT m.nome_municipio, g.bbox_minx, g.bbox_maxx
    FROM read_parquet('lake/ibge-referencia/malhas/**/*.parquet', hive_partitioning = true) g
    JOIN read_parquet('lake/ibge-referencia/municipios/*.parquet') m
      ON g.codigo_municipio_ibge = m.codigo_municipio_ibge
    WHERE g.uf = 'AP'
    ORDER BY m.nome_municipio
""").show()
```

## Referências

- API de malhas do IBGE (v3): https://servicodados.ibge.gov.br/api/docs/malhas?versao=3
- Malhas territoriais do IBGE (geociências).
