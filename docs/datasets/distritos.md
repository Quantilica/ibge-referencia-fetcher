---
dataset:
  id: distritos
  fonte: ibge-referencia
  titulo: "Distritos do Brasil"
  resumo: "Tabela dos distritos, cada um com o município e a hierarquia territorial do município."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "um distrito"
  granularidade: {espacial: "distrito", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [distrito_id], colunas: 18}
  dados_pessoais: nenhum
  eras:
    - {desde: "2017-01", mudanca: "Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões"}
  revisado_em: 2026-12-09
  versao_fetcher: 0.1.0
---

# Distritos do Brasil

## Resumo

Tabela dos distritos brasileiros (o nível abaixo do município), cada um com o código de 9 dígitos, o município a que pertence e toda a hierarquia territorial do município. Todo município tem pelo menos um distrito (a sede).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/distritos` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | um distrito |
| Granularidade | espacial: distrito; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `distrito_id` |
| Colunas | 18 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | 2017-01: Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/distritos?view=nivelado`, um JSON de cerca de 5,2 MB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405. A política é `remote_only`: o conteúdo decide, por sha256, e uma resposta igual à última versão não cria arquivo novo.
- No bruto, o arquivo fica em `distritos/distritos@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, objetos com as chaves de distrito, município e UF); resposta inválida é recusada.
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: um distrito.
- Cobertura real em 2026-12-09: 10.751 distritos em 5.571 municípios (todos os municípios têm ao menos um distrito).
- Um distrito (`510183705`, do município `5101837`) não tem microrregião nem mesorregião, como o município.
- Cada linha repete a hierarquia do município; não há atributo próprio do distrito além do código e do nome.

## Variáveis

As descrições seguem a documentação da API de localidades do IBGE e foram conferidas contra a resposta de 2026-12-09. Os códigos, que a fonte envia como número, viram texto no lake.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `distrito_id` | `distrito-id` | texto | Código do distrito, 9 dígitos: os 7 do município mais 2 do distrito. Chave da tabela. | 9 dígitos; texto | todo |
| `distrito_nome` | `distrito-nome` | texto | Nome do distrito (a sede leva o nome do município). | texto | todo |
| `municipio_id` | `municipio-id` | texto | Código de 7 dígitos do município do distrito; liga com `municipios.municipio_id`. | 7 dígitos; texto | todo |
| `municipio_nome` | `municipio-nome` | texto | Nome do município. | texto | todo |
| `microrregiao_id` | `microrregiao-id` | texto | Código da microrregião geográfica (divisão anterior a 2017, mantida pela API). Nulo no município criado depois dela. | 5 dígitos; texto | todo |
| `microrregiao_nome` | `microrregiao-nome` | texto | Nome da microrregião. | texto | todo |
| `mesorregiao_id` | `mesorregiao-id` | texto | Código da mesorregião geográfica (divisão anterior a 2017). Nulo onde a microrregião é nula. | 4 dígitos; texto | todo |
| `mesorregiao_nome` | `mesorregiao-nome` | texto | Nome da mesorregião. | texto | todo |
| `regiao_imediata_id` | `regiao-imediata-id` | texto | Código da região geográfica imediata (divisão regional de 2017) do município; liga com `regiao_intermediaria_id`. | 6 dígitos; texto | todo |
| `regiao_imediata_nome` | `regiao-imediata-nome` | texto | Nome da região geográfica imediata. | texto | todo |
| `regiao_intermediaria_id` | `regiao-intermediaria-id` | texto | Código da região geográfica intermediária que contém a região imediata. | 4 dígitos; texto | todo |
| `regiao_intermediaria_nome` | `regiao-intermediaria-nome` | texto | Nome da região geográfica intermediária. | texto | todo |
| `uf_id` | `UF-id` | texto | Código da Unidade da Federação; são os dois primeiros dígitos do código do município. | 2 dígitos (11 a 53); texto | todo |
| `uf_sigla` | `UF-sigla` | texto | Sigla da UF. | 27 siglas | todo |
| `uf_nome` | `UF-nome` | texto | Nome da UF. | texto | todo |
| `regiao_id` | `regiao-id` | texto | Código da Grande Região do país. | 1 a 5; texto | todo |
| `regiao_sigla` | `regiao-sigla` | texto | Sigla da Grande Região. | N, NE, SE, S, CO | todo |
| `regiao_nome` | `regiao-nome` | texto | Nome da Grande Região. | Norte, Nordeste, Sudeste, Sul, Centro-Oeste | todo |

## No lake

- Dataset `ibge-referencia/distritos`, sem partição: um Parquet (`distritos.parquet`) com a versão vigente do bruto.
- Nenhuma chave do JSON é descartada; os nomes viram `snake_case` ASCII e os códigos inteiros viram texto. Não há coluna derivada.
- Valores nulos da fonte continuam nulos.

## Cuidados de uso

- **A sede costuma ter o nome do município**: 5.570 dos 10.751 distritos têm o mesmo nome do município. A API não marca a sede; essa igualdade é só um indício, e um município não tem distrito homônimo.
- **Junte o município pelo código de 7 dígitos** (`municipio_id`), não pelo nome: há municípios homônimos em UFs diferentes.
- A tabela é uma fotografia: distrito criado ou extinto muda a próxima coleta, e o lake guarda só a versão vigente.
- Conferido em 2026-12-09: todo `municipio_id` dos distritos existe em `municipios`, com a mesma região imediata e intermediária.

## Exemplos

Municípios com mais distritos.

```python
import duckdb

duckdb.sql("""
    SELECT municipio_id, municipio_nome, uf_sigla, count(*) AS distritos
    FROM read_parquet('lake/ibge-referencia/distritos/*.parquet')
    GROUP BY ALL
    ORDER BY distritos DESC
    LIMIT 10
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
