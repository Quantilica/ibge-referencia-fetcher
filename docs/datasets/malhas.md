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
  lake: {estado: convertido, particoes: [uf], chave: [codarea], colunas: 7}
  unidades_de_medida:
    bbox_minx: "graus decimais (longitude)"
    bbox_miny: "graus decimais (latitude)"
    bbox_maxx: "graus decimais (longitude)"
    bbox_maxy: "graus decimais (latitude)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.1.0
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
| Chave | `codarea` |
| Colunas | 7 |
| Unidades de medida | `bbox_minx`: graus decimais (longitude); `bbox_miny`: graus decimais (latitude); `bbox_maxx`: graus decimais (longitude); `bbox_maxy`: graus decimais (latitude) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- O fetcher baixa uma malha por UF: `https://servicodados.ibge.gov.br/api/v3/malhas/estados/<UF>?formato=application/vnd.geo%2Bjson&intrarregiao=municipio&qualidade=minima`, de poucos KB (DF) a algumas centenas (SP).
- O `+` de `vnd.geo+json` vai codificado (`%2B`). Com o `+` cru a API lê um espaço e devolve SVG, não GeoJSON; o conteúdo recebido é conferido e um SVG não entra no acervo.
- A API não informa `ETag` nem `Last-Modified`. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, cada UF fica em `malhas/malha-municipios-<uf>@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido: `FeatureCollection` não vazio, cada feição com `codarea` de 7 dígitos que começa pelo código da UF do arquivo, e com geometria.
- Conferido em 2026-12-09 em três UFs (AC, AP e DF). As outras 24 não foram baixadas nesta revisão; passam pela mesma conferência a cada coleta.

## Conteúdo

- Unidade de análise: um município (uma feição).
- Cobertura real conferida em 2026-12-09: AC (22 municípios), AP (16, com `Polygon` e `MultiPolygon`) e DF (1). A malha de cada UF traz todos os municípios da UF, e os `codarea` conferem com `municipios` (conferido nas três UFs).
- O fetcher pede a malha vigente na data da coleta, sem ano de referência.

## Variáveis

Descrições conferidas contra as respostas de 2026-12-09. A fonte só traz `codarea` e a geometria; as demais colunas são acrescentadas pelo conversor a partir da geometria. A coluna `uf` é a partição (veja "No lake").

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codarea` | `properties.codarea` | texto | Código de 7 dígitos do município da feição; liga com `municipios.municipio_id`. Chave da tabela. | 7 dígitos; texto | todo |
| `geometry` | `geometry` | texto (JSON) | Geometria da feição em GeoJSON (`Polygon` ou `MultiPolygon`), serializada sem espaços, como a fonte a entrega. Acrescentada como texto pelo conversor. | GeoJSON; texto | todo |
| `geom_wkb` | — (derivada de `geometry`) | binário | A mesma geometria em WKB (Well-Known Binary), no padrão do lake para geometrias. | WKB; SIRGAS 2000 (EPSG:4674), lon/lat | todo |
| `bbox_minx` | — (derivada) | decimal | Menor longitude do envelope da geometria. | graus decimais | todo |
| `bbox_miny` | — (derivada) | decimal | Menor latitude do envelope da geometria. | graus decimais | todo |
| `bbox_maxx` | — (derivada) | decimal | Maior longitude do envelope da geometria. | graus decimais | todo |
| `bbox_maxy` | — (derivada) | decimal | Maior latitude do envelope da geometria. | graus decimais | todo |

## No lake

- Dataset `ibge-referencia/malhas`, particionado por `uf` (sigla, texto): um Parquet por UF, `uf=AC/malha-municipios-ac.parquet`. A coluna `uf` está no caminho, não dentro do arquivo.
- A propriedade `codarea` é preservada como texto.
- Colunas acrescentadas, por pedido da norma do lake para geometrias: `geom_wkb` e o envelope `bbox_minx`, `bbox_miny`, `bbox_maxx` e `bbox_maxy`, calculados da geometria da fonte, sem reprojetar (a malha vem em SIRGAS 2000, em longitude e latitude). A coluna `geometry` guarda o GeoJSON da fonte como texto.
- O conversor recusa uma malha cujos `codarea` não comecem pelo código da UF do nome do arquivo.

## Cuidados de uso

- **A malha é de qualidade mínima**: o contorno é simplificado para ocupar poucos KB (o DF tem 954 bytes). Serve para mapas e para localizar municípios; **não** serve para medir área ou perímetro, nem para decidir a que município pertence um ponto perto da divisa.
- **O `+` do formato precisa ir como `%2B`** na URL; sem isso a API devolve SVG. O fetcher faz isso e recusa o SVG.
- **A geometria vem duas vezes** (`geometry` em GeoJSON e `geom_wkb`), com o mesmo conteúdo; use a que o seu motor lê melhor.
- **O envelope** (`bbox_*`) permite filtrar por área pelas estatísticas do Parquet sem extensão geoespacial.
- A malha não traz nome nem UF por feição; junte com `municipios` pelo `codarea`.

## Exemplos

Municípios do Amapá com o envelope, juntados à tabela de municípios.

```python
import duckdb

duckdb.sql("""
    SELECT m.municipio_nome, g.bbox_minx, g.bbox_maxx
    FROM read_parquet('lake/ibge-referencia/malhas/**/*.parquet', hive_partitioning = true) g
    JOIN read_parquet('lake/ibge-referencia/municipios/*.parquet') m
      ON g.codarea = m.municipio_id
    WHERE g.uf = 'AP'
    ORDER BY m.municipio_nome
""").show()
```

## Referências

- API de malhas do IBGE (v3): https://servicodados.ibge.gov.br/api/docs/malhas?versao=3
- Malhas territoriais do IBGE (geociências).
