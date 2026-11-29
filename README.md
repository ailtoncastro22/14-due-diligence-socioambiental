# 🔎 Due Diligence Socioambiental de Imóveis Rurais

🇧🇷 Português · [🇺🇸 English](README.en.md)

**Em linguagem simples:** antes de financiar, comprar, certificar ou comprar a produção de uma fazenda, bancos, investidores, desenvolvedores de projetos de carbono e traders precisam saber se ela tem problemas ambientais, fundiários ou sociais. Este projeto faz essa checagem de forma automática para uma carteira inteira: cruza o mapa de cada imóvel com 16 critérios oficiais e entrega um veredito com a conta explicada e os documentos a pedir.

## 🖥️ Demo interativa
**[Abrir o painel →](https://ailtoncastro22.github.io/demos/due_diligence.html)**: escolha o perfil de quem vai usar o resultado (banco, trader, projeto de carbono ou comprador de terras), veja a carteira no mapa e abra a ficha de cada imóvel, com o veredito, os pontos principais, as 16 checagens e a base legal. A ficha pode ser impressa e as bandeiras baixadas em CSV.

Para gerar localmente: `python src/painel_dd.py` cria [`outputs/painel_due_diligence.html`](outputs/painel_due_diligence.html).

![Mapa da carteira](outputs/mapa_carteira.png)

## 🎯 Desafio
Uma due diligence socioambiental exige consultar mais de uma dezena de bases públicas (cadastro ambiental, terras públicas, terras indígenas, quilombos, unidades de conservação, embargos, lista de trabalho escravo, desmatamento por satélite) e aplicar regras que mudam conforme o uso: o que impede um crédito rural não é exatamente o que impede uma exportação para a Europa ou um projeto de carbono. Feita à mão, imóvel por imóvel, ela é lenta e difícil de auditar.

## ⚙️ Como funciona
**1. Dezesseis checagens geoespaciais e cadastrais** para cada imóvel (polígono do CAR), com tolerância de borda de 10 m e área mínima de 0,1 ha para evitar falsos positivos de desenho:

| Código | Categoria | O que verifica | Nível máximo | Base legal ou referência |
|---|---|---|---|---|
| CAD-01 | Cadastro | Confere se a fazenda tem o cadastro ambiental obrigatório em dia: sem ele, o banco não pode dar crédito rural. | Impeditivo | [MCR 2-9-2 e 2-9-3 (Res. CMN 5.193/2024; texto conferido na Atualização MCR nº 756, de 15/05/2026), com as exceções do MCR 2-1-12 a 15. Lei 12.651/2012, art. 29 e art. 78-A (crédito agrícola só para imóveis inscritos no CAR).](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| CAD-02 | Cadastro | Confere se o desenho da fazenda no mapa é válido e se o tamanho bate com o que o dono declarou. | Alto | Boa prática de controle de qualidade geoespacial (limiares definidos pelo projeto) |
| FUN-01 | Fundiário | Confere se outra pessoa declarou o mesmo pedaço de terra, o que pode indicar disputa pela área. | Alto | Boa prática de due diligence fundiária (limiares do projeto) |
| FUN-02 | Fundiário | Confere se a área declarada invade terra já medida e registrada oficialmente em nome de outra pessoa. | Alto | [Lei 10.267/2001 (georreferenciamento e certificação de imóveis rurais)](https://www.planalto.gov.br/ccivil_03/leis/leis_2001/l10267.htm) |
| FUN-03 | Fundiário | Confere se a fazenda está sobre floresta que pertence ao governo e ainda não tem destinação, sinal de que a terra pode não ser do declarante. | Impeditivo | [MCR 2-9-14 (Res. CMN 5.193/2024) e 2-9-15 (Res. CMN 5.268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| FUN-04 | Fundiário | Confere se a fazenda ocupa área destinada a assentamento de reforma agrária, o que pode indicar ocupação ou compra irregular de lote. | Alto | [Boa prática fundiária: o MCR não proíbe crédito por isso. O MCR 2-9-13 e 2-9-17-A tratam de CAR coletivo de assentamento](https://www.planalto.gov.br/ccivil_03/leis/l8629.htm) |
| SOC-01 | Social | Confere se o proprietário está na lista oficial do Ministério do Trabalho de empregadores responsabilizados, com decisão final, por trabalho análogo ao de escravo. | Impeditivo | [MCR 2-9-4 (Res. CMN 5.268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| SOC-02 | Social | Confere se a fazenda invade terra indígena reconhecida pelo governo ou em processo de reconhecimento. | Impeditivo | [MCR 2-9-7 (Res. CMN 5.193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| SOC-03 | Social | Confere se a fazenda invade território de comunidade quilombola titulado ou em processo de titulação. | Impeditivo | [MCR 2-9-8 (Res. CMN 5.268/2025) e 2-9-9 (Res. CMN 5.193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-01 | Ambiental | Confere se a fazenda fica dentro de um parque ou outra área protegida, onde a produção é proibida ou restrita. | Impeditivo | [MCR 2-9-5, 5-A e 6 (Res. CMN 5.193/2024 e 5.268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-02 | Ambiental | Confere se algum órgão ambiental proibiu o uso de parte da fazenda por desmatamento ilegal. | Impeditivo | [MCR 2-9-10 a 13 (Res. CMN 5.193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-03 | Ambiental | Confere, por imagens de satélite, se houve desmatamento na fazenda desde agosto de 2019, o que a partir de 2027 vai exigir autorização para conseguir crédito rural. | Alto | [MCR 2-9-16 (Res. CMN 5.193/2024), 2-9-17 e 17-A (Res. CMN 5.303/2026) e 2-9-18 (Res. CMN 5.193/2024 e 5.303/2026; ASV conforme a Res. Conama 510/2025; UAS só se emitida antes de 15/03/2026)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-04 | Ambiental | Confere se a fazenda mantém a parte de vegetação nativa que a lei exige (Reserva Legal), de 20% a 80% conforme a região. | Alto | [Lei 12.651/2012, art. 12, I (a: 80%; b: 35%; c: 20%) e II (20%), e arts. 66, 67 e 68 (texto conferido no Planalto).](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm) |
| AMB-05 | Ambiental | Confere se há lavoura ou pasto na beira de rios e nascentes, áreas que a lei manda preservar. | Alto | [Lei 12.651/2012, art. 4º, I e IV, e art. 61-A, §§ 1º a 4º (texto conferido no Planalto)](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm) |
| CLM-01 | Clima e mercados | Confere se houve desmatamento depois de 2020, o que impede vender soja, gado, café e outros produtos para a União Europeia. | Alto | [Regulamento (UE) 2023/1115, art. 2º (produto livre de desmatamento: sem desmatamento após 31/12/2020) e art. 3º. Aplicação adiada pelo Reg. (UE) 2025/2650: 30/12/2026 para grandes e médios operadores e 30/06/2027 para a maioria dos micro e pequenos.](https://eur-lex.europa.eu/eli/reg/2023/1115/oj) |
| CLM-02 | Clima e mercados | Confere se o satélite detectou desmatamento recente na fazenda (alertas dos últimos 12 a 24 meses), sinal precoce que ainda pode não constar nos dados anuais oficiais. | Alto | [MCR 2-9-19 (Res. CMN 5.268/2025): descumprimento durante a vigência pode desclassificar a operação](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |

**2. Nota de risco em dois passos**, explicável:
- **Portão:** qualquer bandeira impeditiva leva a **Não recomendado**. Quando os dados indicam que uma exceção prevista em norma pode valer (por exemplo, imóvel matriculado em floresta pública, MCR 2-9-15, ou embargo com multa paga, recuperação protocolada e área isolada, entre outros requisitos, MCR 2-9-12), o painel mostra "exceção possível" e lista os documentos a pedir.
- **Pontos:** sem impedimento, alto = 25, médio = 10 e baixo = 2 (teto 100). **0–14 risco baixo, 15–39 médio, 40+ alto.** Uma bandeira alta já leva a médio; duas, a alto.

**3. Quatro perfis de uso** que mudam só a severidade de algumas checagens:
- **Banco:** impedimentos do Manual de Crédito Rural (seção 2-9).
- **Trader:** desmatamento após 31/12/2020 passa a ser impeditivo (regulamento europeu, EUDR).
- **Projeto de carbono:** dúvidas de titularidade (outro CAR sobre mais de 10% do imóvel, parcela certificada de terceiro, floresta pública) passam a ser impeditivas.
- **Comprador de terras:** mesmos critérios e resultados do banco; a ficha destaca primeiro as checagens fundiárias.

As exceções previstas no Manual de Crédito Rural só aparecem nos perfis banco e comprador; para exportação e carbono, o impedimento vale sem exceção.

**4. Saídas:** CSV de bandeiras com evidência (área, % do imóvel, data, base consultada e versão), CSV com o veredito de cada imóvel nos 4 perfis, mapas e o painel interativo com a ficha de cada imóvel.

## 🔍 Resultados (dados sintéticos)
- **60 imóveis**, 230,742 ha, **150 bandeiras** em 16 checagens; 2 com exceção possível documentada.
- O veredito muda conforme quem vai usar o resultado:

| Perfil | Não recomendado | Risco alto | Risco médio | Risco baixo |
|---|---|---|---|---|
| Banco (crédito rural) | 14 | 16 | 16 | 14 |
| Trader (exportação para a UE) | 28 | 2 | 16 | 14 |
| Projeto de carbono | 19 | 16 | 11 | 14 |
| Comprador de terras | 14 | 16 | 16 | 14 |

- Na visão de exportação para a UE, o número de imóveis "Não recomendado" quase dobra: desmatamento recente que ainda não impede crédito rural já impede a venda para a Europa.
- As bandeiras altas e impeditivas mais frequentes (perfil banco) foram AMB-03 (24), CLM-01 (19), CLM-02 (5), AMB-02 (5).
- **Sensibilidade dos pesos** (perfil banco): pouco sensível: com 20/8/2 nada muda; com 30/12/3, 3 imóvel(is) mudam de faixa.

| Pesos (alto/médio/baixo) | Não recomendado | Risco alto | Risco médio | Risco baixo |
|---|---|---|---|---|
| 20/8/2 | 14 | 16 | 16 | 14 |
| 25/10/2 (padrão) | 14 | 16 | 16 | 14 |
| 30/12/3 | 14 | 18 | 17 | 11 |

![Bandeiras por checagem](outputs/bandeiras_por_checagem.png)

### Validação
O gerador de dados "planta" 37 casos conhecidos (CAR cancelado, embargo do Ibama, terra indígena homologada, quilombo titulado, floresta pública com e sem matrícula, desmatamento após 2019 e após 2020, APP consolidada e nova, déficit de Reserva Legal, alerta recente etc.). O motor de checagens encontra **37 de 37**, cada um com a checagem e o nível esperados, conferidos por testes automáticos (`tests/test_casos.py`, 20 testes, incluindo a exceção do embargo e o bloqueio do EUDR no perfil trader).

## 🗂️ Dados
| Arquivo | Imita | Fonte real |
|---|---|---|
| `car_imoveis.gpkg` | Imóveis do CAR, situação e condição do cadastro | [SICAR](https://consultapublica.car.gov.br/publico/estados/downloads) |
| `sigef_parcelas.gpkg` | Parcelas certificadas | [INCRA, Acervo Fundiário](https://www.gov.br/pt-br/servicos/obter-coordenadas-e-baixar-os-arquivos-dos-imoveis-ruras-certificados) |
| `cnfp_florestas_publicas.gpkg` | Florestas públicas tipo B | [Serviço Florestal Brasileiro, CNFP](https://www.gov.br/florestal/pt-br/assuntos/cadastro-nacional-de-florestas-publicas) |
| `assentamentos.gpkg`, `quilombolas.gpkg` | Projetos de assentamento e territórios quilombolas | INCRA, Acervo Fundiário |
| `terras_indigenas.gpkg` | Terras indígenas e fase | [Funai, Geoprocessamento](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas) |
| `unidades_conservacao.gpkg` | UCs, grupo e situação fundiária | [MMA, CNUC](https://dados.mma.gov.br/dataset/unidadesdeconservacao) |
| `embargos.gpkg`, `embargos_termos.csv` | Termos de embargo (com e sem polígono) | [Ibama, Dados Abertos](https://dadosabertos.ibama.gov.br/dataset/fiscalizacao-termo-de-embargo) |
| `cadastro_empregadores_mte.csv` | Cadastro de Empregadores | [MTE, Inspeção do Trabalho](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/areas-de-atuacao/cadastro_de_empregadores.pdf) |
| `prodes.gpkg`, `alertas.gpkg` | Desmatamento anual e alertas | [INPE TerraBrasilis](https://terrabrasilis.dpi.inpe.br/downloads/) · [MapBiomas Alerta](https://alerta.mapbiomas.org/) |
| `uso_solo_2008/2019/2020/2026.tif` | Cobertura e uso do solo | [MapBiomas](https://brasil.mapbiomas.org/) |
| `hidrografia.gpkg`, `nascentes.gpkg`, `tipologia_vegetal.gpkg`, `municipios.gpkg` | Rios com largura, nascentes, floresta × cerrado na Amazônia Legal, módulo fiscal | ANA, IBGE, INCRA |
| `especificacao_checagens.json` | Regras, níveis, fontes e base legal das 16 checagens | Pesquisa da legislação vigente em 29/11/2026 |

> ⚠️ **Dados 100% sintéticos** (`src/gerar_dados.py`). Imóveis, proprietários e documentos são fictícios; os documentos usam o formato "FIC-…" para nunca coincidir com um CPF/CNPJ real.

## ⚖️ Ressalvas
- Triagem, não parecer: as bandeiras são indícios. A decisão exige documentos (matrícula, certidões, CCIR/ITR, licenças, autorização de supressão) e, às vezes, vistoria.
- O nível "impeditivo" segue a seção 2-9 do Manual de Crédito Rural, conferida na atualização nº 756 (15/05/2026), e só é obrigatório para crédito rural; nos outros perfis serve de referência de mercado. Normas mudam: reconfira antes de qualquer uso real.
- A verificação de supressão após 31/07/2019 (MCR 2-9-17) só passa a ser exigível em 04/01/2027, 01/07/2027 ou 03/01/2028, conforme o tamanho do imóvel; a ficha mostra a data.
- Limiares próprios do projeto (tolerância de 10 m, 0,1 ha, faixas de sobreposição, 1 ha para desmatamento, 0,5 ha para o EUDR, raios de 3 km e 10 km) e os pesos 25/10/2 são escolhas documentadas, com análise de sensibilidade.
- Simplificações do Código Florestal: Reserva Legal pela tipologia (80% floresta e 35% cerrado na Amazônia Legal; os 20% de campos e de fora da Amazônia Legal não ocorrem nos dados sintéticos), com o art. 67 para imóveis de até 4 módulos fiscais, sem reduções por ZEE e sem cômputo de APP na RL. APP só de rios (faixa pela largura) e nascentes; no uso consolidado, a evidência cita a faixa de recomposição pelos módulos fiscais (5/8/15/20 m), mas em nascentes a lei fixa 15 m (art. 61-A, §5º).
- Lacunas declaradas: a exceção (b) do MCR 2-9-15 (imóvel até 15 módulos fiscais com vegetação mantida na floresta pública) e o agravamento do AMB-03 para impeditivo depois da data de exigibilidade dependem de dados do crédito e da vegetação que o projeto não simula; o Cadastro de Empregadores é cruzado só com o proprietário (não com arrendatário e proponente); a condição "sem auto por descumprimento de embargo" é tratada como atendida quando o campo não existe.
- Áreas calculadas em Albers de área igual (SIRGAS 2000), não em projeções que distorcem área.

## ▶️ Como rodar
```bash
pip install -r requirements.txt
python src/gerar_dados.py
python src/diligencia.py                  # data de análise padrão: 29/11/2026
python src/painel_dd.py
python -m pytest -q                       # confere os 37 casos plantados
```

## 🛠️ Tecnologias
Python · GeoPandas · Shapely · rasterio · pandas · Matplotlib · Leaflet · Chart.js · Código Florestal · Manual de Crédito Rural · EUDR
