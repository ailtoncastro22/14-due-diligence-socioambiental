# 🔎 Social and Environmental Due Diligence of Rural Properties

[🇧🇷 Português](README.md) · 🇺🇸 English

**In plain words:** before financing, buying, certifying or buying the produce of a farm, banks, investors, carbon project developers and commodity traders need to know whether it has environmental, land-tenure or social problems. This project runs that check automatically for an entire portfolio: it crosses each property's map with 16 official criteria and returns a verdict with the reasoning explained and the documents to request.

## 🖥️ Interactive demo
**[Open the dashboard →](https://ailtoncastro22.github.io/demos/due_diligence.html?lang=en)** (in English, with a PT/EN switch): choose who will use the result (bank, trader, carbon project or land buyer), see the portfolio on the map and open each property's record, with the verdict, key points, the 16 checks and the legal basis. The record can be printed and the flags downloaded as CSV.

To build it locally: `python src/painel_dd.py` creates [`outputs/painel_due_diligence.html`](outputs/painel_due_diligence.html).

![Portfolio map](outputs/mapa_carteira.png)

## 🎯 Challenge
A social and environmental due diligence requires querying more than a dozen public datasets (environmental registry, public lands, Indigenous lands, quilombola territories, protected areas, embargoes, the forced-labor employer list, satellite deforestation) and applying rules that change with the purpose: what blocks rural credit is not exactly what blocks exports to Europe or a carbon project. Done by hand, property by property, it is slow and hard to audit.

## ⚙️ How it works
**1. Sixteen geospatial and registry checks** for each property (CAR polygon), with a 10 m edge tolerance and a 0.1 ha minimum area to avoid false positives from drawing errors:

| Code | Category | What it checks | Maximum level | Legal basis or reference |
|---|---|---|---|---|
| CAD-01 | Registry | Whether the farm's mandatory environmental registry (CAR) is up to date: without it, banks cannot grant rural credit. | Blocking | [Rural Credit Manual (MCR) 2-9-2 and 2-9-3 (CMN Res. 5,193/2024; text checked in MCR Update no. 756, 15/05/2026), with the exceptions in MCR 2-1-12 to 15. Law 12,651/2012, arts. 29 and 78-A.](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| CAD-02 | Registry | Whether the farm's geometry is valid and its size matches what the owner declared. | High | Geospatial quality-control good practice (thresholds set by the project) |
| FUN-01 | Land tenure | Whether someone else declared the same piece of land, which may indicate a dispute. | High | Land due diligence good practice (project thresholds) |
| FUN-02 | Land tenure | Whether the declared area overlaps land already surveyed and certified in someone else's name. | High | [Law 10,267/2001 (georeferencing and certification of rural properties)](https://www.planalto.gov.br/ccivil_03/leis/leis_2001/l10267.htm) |
| FUN-03 | Land tenure | Whether the farm sits on undesignated public forest, a sign the land may not belong to the declarant. | Blocking | [MCR 2-9-14 (CMN Res. 5,193/2024) and 2-9-15 (CMN Res. 5,268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| FUN-04 | Land tenure | Whether the farm occupies a land reform settlement, which may indicate irregular occupation or purchase of a plot. | High | [Land tenure good practice: the MCR does not ban credit for this. MCR 2-9-13 and 2-9-17-A cover collective settlement CARs](https://www.planalto.gov.br/ccivil_03/leis/l8629.htm) |
| SOC-01 | Social | Whether the owner is on the Ministry of Labor's official list of employers held liable, with a final decision, for slave-like labor. | Blocking | [MCR 2-9-4 (CMN Res. 5,268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| SOC-02 | Social | Whether the farm overlaps an Indigenous land that is recognized or under recognition. | Blocking | [MCR 2-9-7 (CMN Res. 5,193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| SOC-03 | Social | Whether the farm overlaps a quilombola community territory that is titled or being titled. | Blocking | [MCR 2-9-8 (CMN Res. 5,268/2025) and 2-9-9 (CMN Res. 5,193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-01 | Environmental | Whether the farm lies inside a park or other protected area, where production is banned or restricted. | Blocking | [MCR 2-9-5, 5-A and 6 (CMN Res. 5,193/2024 and 5,268/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-02 | Environmental | Whether an environmental agency has embargoed part of the farm for illegal deforestation. | Blocking | [MCR 2-9-10 to 13 (CMN Res. 5,193/2024)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-03 | Environmental | Whether satellite imagery shows deforestation on the farm since August 2019, which from 2027 will require an authorization to obtain rural credit. | High | [MCR 2-9-16 (CMN Res. 5,193/2024), 2-9-17 and 17-A (CMN Res. 5,303/2026) and 2-9-18 (CMN Res. 5,193/2024 and 5,303/2026; clearing authorization per Conama Res. 510/2025)](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |
| AMB-04 | Environmental | Whether the farm keeps the share of native vegetation required by law (Legal Reserve), from 20% to 80% depending on the region. | High | [Law 12,651/2012, art. 12, I (a: 80%; b: 35%; c: 20%) and II (20%), and arts. 66, 67 and 68.](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm) |
| AMB-05 | Environmental | Whether there is cropland or pasture along rivers and springs, areas the law requires to be preserved (APP). | High | [Law 12,651/2012, art. 4, I and IV, and art. 61-A, §§ 1 to 4](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12651.htm) |
| CLM-01 | Climate and markets | Whether there was deforestation after 2020, which blocks selling soy, cattle, coffee and other commodities to the European Union. | High | [Regulation (EU) 2023/1115, art. 2 (deforestation-free: no deforestation after 31/12/2020) and art. 3. Application postponed by Reg. (EU) 2025/2650: 30/12/2026 for large and medium operators and 30/06/2027 for most micro and small ones.](https://eur-lex.europa.eu/eli/reg/2023/1115/oj) |
| CLM-02 | Climate and markets | Whether satellites detected recent deforestation on the farm (alerts from the last 12 to 24 months), an early sign that may not yet be in the official annual data. | High | [MCR 2-9-19 (CMN Res. 5,268/2025): non-compliance during the loan term may disqualify the operation](https://www.gov.br/gestao/pt-br/assuntos/meu-imovel-rural/arquivos/manual-de-credito-rural_impedimentos-sociais-ambientais-e-climatico) |

**2. An explainable two-step risk score:**
- **Gate:** any blocking flag leads to **Not recommended**. When the data suggest an exception provided in the rules may apply (for example, a property with a land title on public forest, MCR 2-9-15, or an embargo with the fine paid, recovery filed and the area isolated, among other requirements, MCR 2-9-12), the dashboard shows "possible exception" and lists the documents to request.
- **Points:** with no blocker, high = 25, medium = 10 and low = 2 (capped at 100). **0–14 low risk, 15–39 medium, 40+ high.** One high flag already means medium; two mean high.

**3. Four user profiles** that change only the severity of some checks:
- **Bank:** blockers from the Rural Credit Manual (section 2-9).
- **Trader:** deforestation after 31/12/2020 becomes blocking (EU deforestation regulation, EUDR).
- **Carbon project:** ownership doubts (another CAR over more than 10% of the property, a third party's certified parcel, public forest) become blocking.
- **Land buyer:** same criteria and results as the bank; the record shows the land-tenure checks first.

The exceptions in the Rural Credit Manual only appear in the bank and buyer profiles; for exports and carbon, the blocker applies with no exception.

**4. Outputs:** a CSV of flags with evidence (area, % of the property, date, dataset and version), a CSV with each property's verdict in the 4 profiles, maps and the interactive dashboard with a record per property.

## 🔍 Results (synthetic data)
- **60 properties**, 230,742 ha, **150 flags** across 16 checks; 2 with a documented possible exception.
- The verdict changes depending on who will use the result:

| Profile | Not recommended | High risk | Medium risk | Low risk |
|---|---|---|---|---|
| Bank (rural credit) | 14 | 16 | 16 | 14 |
| Trader (exports to the EU) | 28 | 2 | 16 | 14 |
| Carbon project | 19 | 16 | 11 | 14 |
| Land buyer | 14 | 16 | 16 | 14 |

- In the EU export view, the number of "Not recommended" properties almost doubles: recent deforestation that does not yet block rural credit already blocks sales to Europe.
- The most frequent high and blocking flags (bank profile) were AMB-03 (24), CLM-01 (19), CLM-02 (5), AMB-02 (5).
- **Weight sensitivity** (bank profile): low sensitivity; with 20/8/2 nothing changes; with 30/12/3, 3 properties change band.

| Weights (high/medium/low) | Not recommended | High risk | Medium risk | Low risk |
|---|---|---|---|---|
| 20/8/2 | 14 | 16 | 16 | 14 |
| 25/10/2 (default) | 14 | 16 | 16 | 14 |
| 30/12/3 | 14 | 18 | 17 | 11 |

![Flags by check](outputs/bandeiras_por_checagem.png)

### Validation
The data generator "plants" 37 known cases (cancelled CAR, IBAMA embargo, ratified Indigenous land, titled quilombola territory, public forest with and without a land title, deforestation after 2019 and after 2020, consolidated and new APP, Legal Reserve deficit, recent alert, etc.). The check engine finds **37 out of 37**, each with the expected check and level, verified by automated tests (`tests/test_casos.py`, 20 tests, including the embargo exception and the EUDR block in the trader profile).

## 🗂️ Data
| File | Mimics | Real source |
|---|---|---|
| `car_imoveis.gpkg` | CAR properties, status and registry condition | [SICAR](https://consultapublica.car.gov.br/publico/estados/downloads) |
| `sigef_parcelas.gpkg` | Certified parcels | [INCRA, Land Records](https://www.gov.br/pt-br/servicos/obter-coordenadas-e-baixar-os-arquivos-dos-imoveis-ruras-certificados) |
| `cnfp_florestas_publicas.gpkg` | Type B (undesignated) public forests | [Brazilian Forest Service, CNFP](https://www.gov.br/florestal/pt-br/assuntos/cadastro-nacional-de-florestas-publicas) |
| `assentamentos.gpkg`, `quilombolas.gpkg` | Settlement projects and quilombola territories | INCRA, Land Records |
| `terras_indigenas.gpkg` | Indigenous lands and their stage | [Funai, Geoprocessing](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas) |
| `unidades_conservacao.gpkg` | Protected areas, group and land status | [MMA, CNUC](https://dados.mma.gov.br/dataset/unidadesdeconservacao) |
| `embargos.gpkg`, `embargos_termos.csv` | Embargo notices (with and without polygon) | [IBAMA, Open Data](https://dadosabertos.ibama.gov.br/dataset/fiscalizacao-termo-de-embargo) |
| `cadastro_empregadores_mte.csv` | Employer list (forced labor) | [Ministry of Labor, Labor Inspection](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/areas-de-atuacao/cadastro_de_empregadores.pdf) |
| `prodes.gpkg`, `alertas.gpkg` | Annual deforestation and alerts | [INPE TerraBrasilis](https://terrabrasilis.dpi.inpe.br/downloads/) · [MapBiomas Alerta](https://alerta.mapbiomas.org/) |
| `uso_solo_2008/2019/2020/2026.tif` | Land cover and use | [MapBiomas](https://brasil.mapbiomas.org/) |
| `hidrografia.gpkg`, `nascentes.gpkg`, `tipologia_vegetal.gpkg`, `municipios.gpkg` | Rivers with width, springs, forest × cerrado in the Legal Amazon, fiscal module | ANA, IBGE, INCRA |
| `especificacao_checagens.json` | Rules, levels, sources and legal basis of the 16 checks | Review of the legislation in force on 29/11/2026 |

> ⚠️ **100% synthetic data** (`src/gerar_dados.py`). Properties, owners and documents are fictitious; documents use the "FIC-…" format so they never match a real Brazilian tax ID (CPF/CNPJ).

## ⚖️ Caveats
- Screening, not an opinion: flags are indications. The decision requires documents (land title, certificates, CCIR/ITR, licenses, clearing authorization) and sometimes a site visit.
- The "blocking" level follows section 2-9 of the Rural Credit Manual, checked in update no. 756 (15/05/2026), and is only mandatory for rural credit; in the other profiles it serves as a market reference. Rules change: check them again before any real use.
- The check for clearing after 31/07/2019 (MCR 2-9-17) only becomes enforceable on 04/01/2027, 01/07/2027 or 03/01/2028, depending on property size; the record shows the date.
- The project's own thresholds (10 m tolerance, 0.1 ha, overlap bands, 1 ha for deforestation, 0.5 ha for the EUDR, 3 km and 10 km radii) and the 25/10/2 weights are documented choices, with a sensitivity analysis.
- Forest Code simplifications: Legal Reserve by vegetation type (80% forest and 35% cerrado in the Legal Amazon; the 20% cases do not occur in the synthetic data), with art. 67 for properties of up to 4 fiscal modules, no reductions by ecological-economic zoning and no APP counted in the Legal Reserve. APP only for rivers (strip by width) and springs; for consolidated use, the evidence cites the recovery strip by fiscal modules (5/8/15/20 m), but for springs the law sets 15 m (art. 61-A, §5).
- Declared gaps: exception (b) of MCR 2-9-15 and escalating AMB-03 to blocking after the enforcement date depend on credit and vegetation data the project does not simulate; the employer list is crossed only with the owner (not with tenants or applicants); the condition "no notice for breaching the embargo" is treated as met when the field does not exist.
- Areas computed in Albers equal-area (SIRGAS 2000), not in projections that distort area.

## ▶️ How to run
```bash
pip install -r requirements.txt
python src/gerar_dados.py
python src/diligencia.py                  # default analysis date: 29/11/2026
python src/painel_dd.py
python -m pytest -q                       # checks the 37 planted cases
```

## 🛠️ Technologies
Python · GeoPandas · Shapely · rasterio · pandas · Matplotlib · Leaflet · Chart.js · Brazilian Forest Code · Rural Credit Manual · EUDR

> The code and the static charts and maps are in Portuguese, the language of the original audience; the interactive demo can be switched to English, and this page summarizes the project in English.
