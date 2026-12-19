---
dataset:
  id: estados
  fonte: ibge-referencia
  titulo: "Unidades da Federação"
  resumo: "As 27 Unidades da Federação com código, sigla, nome e Grande Região."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "uma Unidade da Federação"
  granularidade: {espacial: "UF", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [codigo_uf], colunas: 6}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-19
  versao_fetcher: 0.2.0
---

# Unidades da Federação

## Resumo

As 27 Unidades da Federação (26 estados e o Distrito Federal) com o código de 2 dígitos, a sigla, o nome e a Grande Região. É a menor tabela do pacote e a dimensão de UF para juntar com as demais.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/estados` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | uma Unidade da Federação |
| Granularidade | espacial: UF; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_uf` |
| Colunas | 6 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-19 |
| Versão do fetcher | 0.2.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/estados?view=nivelado`, um JSON de cerca de 3 KB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, o arquivo fica em `estados/estados@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, com as chaves de UF e região).
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: uma UF.
- Cobertura real em 2026-12-09: 27 UFs, nas 5 Grandes Regiões. O código de cada UF é o prefixo de 2 dígitos dos códigos de município, de região imediata e de região intermediária.

## Variáveis

Descrições conferidas contra a resposta de 2026-12-09. As colunas do lake têm nomes descritivos em português, definidos no contrato de colunas do fetcher; a coluna `Na fonte` traz a chave do JSON. Os códigos, que a fonte envia como número, viram texto.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_uf` | `UF-id` | texto | Código IBGE da Unidade da Federação, com dois dígitos (11 a 53). Chave da tabela. | — | — |
| `sigla_uf` | `UF-sigla` | texto | Sigla da Unidade da Federação, com duas letras maiúsculas. | — | — |
| `nome_uf` | `UF-nome` | texto | Nome da Unidade da Federação. | — | — |
| `codigo_regiao` | `regiao-id` | texto | Código da Grande Região do país, de 1 a 5. | — | — |
| `sigla_regiao` | `regiao-sigla` | texto | Sigla da Grande Região: N, NE, SE, S ou CO. | — | — |
| `nome_regiao` | `regiao-nome` | texto | Nome da Grande Região: Norte, Nordeste, Sudeste, Sul ou Centro-Oeste. | — | — |

## No lake

- Dataset `ibge-referencia/estados`, sem partição: um Parquet (`estados.parquet`) com a versão vigente do bruto.
- Nenhuma chave do JSON é descartada. Não há coluna derivada.
- O Parquet é tipado (`quantilica.schema_version` 2): os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/<dataset>.columns.toml`), que também guarda a chave do JSON de cada coluna. Os códigos que a fonte envia como número viram texto, sem zeros acrescentados. Uma chave nova no JSON que o contrato não declara faz a conversão do arquivo falhar, com o nome da chave na mensagem.
- Nomes das colunas na versão anterior do lake (as da fonte em `snake_case` ASCII, como `uf_sigla`), para quem tem consumidor a migrar: `uf_id` → `codigo_uf`; `uf_sigla` → `sigla_uf`; `uf_nome` → `nome_uf`; `regiao_id` → `codigo_regiao`; `regiao_sigla` → `sigla_regiao`; `regiao_nome` → `nome_regiao`. A mudança de nomes e tipos exige reconstruir o lake da fonte a partir do bruto; `convert --force` por cima de um lake antigo misturaria colunas antigas e novas.

## Cuidados de uso

- A ordem das linhas é a da API (por código), sem significado.
- O código de UF é texto de 2 dígitos; ao juntar com bases que o guardam como número, compare como texto ou converta os dois lados.
- O catálogo do fetcher traz as 27 siglas e os códigos fixos para pedir as malhas por UF; um teste confere que coincidem com esta tabela (resposta gravada em 2026-12-09).

## Exemplos

UFs de cada Grande Região.

```python
import duckdb

duckdb.sql("""
    SELECT nome_regiao, list(sigla_uf ORDER BY sigla_uf) AS ufs
    FROM read_parquet('lake/ibge-referencia/estados/*.parquet')
    GROUP BY 1
    ORDER BY 1
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
