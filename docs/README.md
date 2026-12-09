# Referências territoriais e classificações do IBGE (`ibge-referencia`)

O `ibge-referencia-fetcher` coleta, da API de dados abertos do Instituto Brasileiro de Geografia e Estatística (IBGE), as tabelas de referência que as outras bases usam para se juntar: municípios (com o código de 7 e o de 6 dígitos e as regiões geográficas imediata e intermediária), distritos, estados, países, as subclasses da CNAE e as malhas municipais por UF. O conversor grava tudo no lake em Parquet, sem descartar nenhuma informação da fonte.

Todos os dados vêm de `servicodados.ibge.gov.br`: a API de localidades (v1), a de malhas (v3) e a de classificações da CONCLA (v2). **Não há população nem PIB municipal**: essas séries vêm do SIDRA (tabelas 6579 e 5938), e quem precisa delas junta pelo código de 7 dígitos de `municipios`.

## Datasets

| Dataset | O que é | Linhas em 2026-12-09 | Página |
|---|---|---|---|
| `municipios` | Municípios com código de 7 e de 6 dígitos, microrregião, mesorregião, região imediata e intermediária, UF e Grande Região | 5.571 | [municipios](datasets/municipios.md) |
| `distritos` | Distritos, cada um com o município e a hierarquia territorial dele | 10.751 | [distritos](datasets/distritos.md) |
| `estados` | As 27 Unidades da Federação com Grande Região | 27 | [estados](datasets/estados.md) |
| `paises` | Países e territórios com código M49, ISO de 2 e 3 letras e a hierarquia M49 | 193 | [paises](datasets/paises.md) |
| `cnae-subclasses` | Subclasses da CNAE com a hierarquia até a seção | 1.332 | [cnae-subclasses](datasets/cnae-subclasses.md) |
| `malhas` | Contorno de cada município (GeoJSON, qualidade mínima), uma malha por UF | 39 em três UFs conferidas (AC, AP, DF) | [malhas](datasets/malhas.md) |

## Como a fonte publica

- A API é dinâmica: não informa `ETag` nem `Last-Modified` e recusa `HEAD` com o código 405. O fetcher usa `head_or_get` no `check` e decide pelo conteúdo (sha256): uma resposta igual à última versão não cria arquivo novo, e uma diferente vira uma versão nova ao lado da antiga.
- Não há calendário. O IBGE muda a base territorial quando cria, extingue ou reclassifica localidades, e a classificação da CNAE muda com as revisões da CONCLA.
- Os dados refletem a base **vigente** no dia da coleta. O acervo bruto guarda cada versão distinta; o lake guarda a mais recente.

## Convenções que valem para todos os datasets

- **Códigos são texto.** A API envia os códigos como número; o lake os grava como texto (`municipio_id` `1100015`), para preservar o formato.
- **Nomes de coluna em `snake_case`.** `UF-sigla` na fonte vira `uf_sigla` no lake; fora isso, nenhuma chave é descartada nem alterada.
- **Colunas acrescentadas**, e só estas: `municipio_id_6` em `municipios` e, em `malhas`, a geometria em texto, o WKB e o envelope.
- **Dados pessoais:** nenhum.

## Relação com outras fontes

- **SIDRA** (`ibge-sidra`): população (tabela 6579) e PIB dos municípios (tabela 5938) usam o código de 7 dígitos de `municipios`.
- **Saúde (DATASUS e SIGTAP)** e **finanças públicas (SIOPE, SICONFI)**: usam o código de município de 6 ou de 7 dígitos; `municipios` traz os dois.
- **Cadastro de empresas da Receita Federal**: o município do estabelecimento tem a codificação da Receita, de 4 dígitos, e não é o código do IBGE; juntar com `municipios` exige uma tabela de correspondência.

## Fora do escopo desta versão

As malhas de setor censitário e a base cartográfica (arquivos geoespaciais do IBGE, fora da API) e as demais classificações da CONCLA não são coletadas.
