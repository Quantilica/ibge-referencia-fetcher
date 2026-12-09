---
dataset:
  id: paises
  fonte: ibge-referencia
  titulo: "Países e territórios"
  resumo: "Países e territórios com código M49, ISO de 2 e de 3 letras e a hierarquia M49 (região, sub-região e região intermediária)."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "um país ou território"
  granularidade: {espacial: "país", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [pais_m49], colunas: 10}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.1.0
---

# Países e territórios

## Resumo

Tabela dos países e territórios usados pelo IBGE, com o código numérico M49 das Nações Unidas, os códigos ISO 3166-1 de 2 e de 3 letras, o nome em português e a classificação geográfica M49 (região, sub-região e região intermediária).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/paises` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | um país ou território |
| Granularidade | espacial: país; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `pais_m49` |
| Colunas | 10 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/paises?view=nivelado`, um JSON de cerca de 52 KB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, o arquivo fica em `paises/paises@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, com as chaves de código e nome do país).
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: um país ou território.
- Cobertura real em 2026-12-09: 193 linhas, em 5 regiões M49. A região intermediária só existe para 81 dos 193 (nula nos 112 restantes).

## Variáveis

Descrições conferidas contra a resposta de 2026-12-09. Os códigos M49, que a fonte envia como número, viram texto no lake, sem zeros à esquerda.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `pais_m49` | `pais-M49` | texto | Código numérico do país na classificação M49 das Nações Unidas. Chave da tabela. A fonte não completa com zeros (`4`, e não `004`). | texto, sem zeros à esquerda | todo |
| `pais_iso_alpha_2` | `pais-ISO-ALPHA-2` | texto | Código ISO 3166-1 de 2 letras. | 2 letras | todo |
| `pais_iso_alpha_3` | `pais-ISO-ALPHA-3` | texto | Código ISO 3166-1 de 3 letras. | 3 letras | todo |
| `pais_nome` | `pais-nome` | texto | Nome do país ou território em português. | texto | todo |
| `regiao_intermediaria_m49` | `regiao-intermediaria-M49` | texto | Código M49 da região intermediária do país (por exemplo, 'América Central'), quando há; nulo nos demais. | texto; nulo em 112 dos 193 | todo |
| `regiao_intermediaria_nome` | `regiao-intermediaria-nome` | texto | Nome da região intermediária M49. | texto; nulo em 112 dos 193 | todo |
| `sub_regiao_m49` | `sub-regiao-M49` | texto | Código M49 da sub-região. | texto | todo |
| `sub_regiao_nome` | `sub-regiao-nome` | texto | Nome da sub-região (por exemplo, 'América do Sul'). | texto | todo |
| `regiao_m49` | `regiao-M49` | texto | Código M49 da região (continente). | texto | todo |
| `regiao_nome` | `regiao-nome` | texto | Nome da região (África, América, Ásia, Europa, Oceania). | texto | todo |

## No lake

- Dataset `ibge-referencia/paises`, sem partição: um Parquet (`paises.parquet`) com a versão vigente do bruto.
- Nenhuma chave do JSON é descartada; os nomes viram `snake_case` ASCII (`pais-ISO-ALPHA-2` vira `pais_iso_alpha_2`) e os códigos M49 inteiros viram texto. Não há coluna derivada.
- Valores nulos da fonte continuam nulos.

## Cuidados de uso

- **O código M49 não tem zeros à esquerda** (`4` para o Afeganistão), diferente do formato de 3 dígitos das Nações Unidas (`004`). Ao juntar com tabelas que usam 3 dígitos, complete com zeros à esquerda.
- **A lista tem 193 linhas, não os 249 códigos ISO 3166-1**: não é a lista ISO completa. Confira se o país que você procura está aqui antes de assumir cobertura (conferido em 2026-12-09).
- A região intermediária é nula para a maior parte dos países (112 de 193); não a use como chave de agrupamento sem tratar os nulos.

## Exemplos

Países por região M49.

```python
import duckdb

duckdb.sql("""
    SELECT regiao_nome, count(*) AS paises
    FROM read_parquet('lake/ibge-referencia/paises/*.parquet')
    GROUP BY 1
    ORDER BY 2 DESC
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
- Classificação M49 de regiões geográficas (Divisão de Estatística das Nações Unidas).
