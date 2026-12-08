# Carbono na Biomassa Vegetal Viva de Pastagens Brasileiras (v2 · 2000–2025 · 30 m)

> **Site do projeto (leitura acessível):** **[https://vieiramesquita.github.io/mapbiomas-pasture-carbon/](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/)**  
> **Documentação técnica completa (equações, sensibilidade, fontes e DOIs):** **[metodologia.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html)**

Este repositório reúne o código no Google Earth Engine, os benchmarks de validação e a documentação da abordagem **`v2`** (`gee/export_pasture_carbon_stocks_v2.js`), desenvolvida no âmbito do **MapBiomas Pastagens (Coleção 11) / LAPIG-UFG** para estimar, ano a ano e a `30 m × 30 m`, o **estoque instantâneo de carbono na biomassa vegetal viva** das pastagens brasileiras (parte aérea em pé + raízes vivas).

---

## Em poucas palavras

- **Planta viva — folhas/colmos e raízes (`c_stock_total = c_stock_aboveground + c_stock_belowground`):** quantifica o estoque médio anual de carbono armazenado na vegetação viva da pastagem em cada ano (`2000–2025`), sem somar estoques de anos consecutivos.
- **Alinhamento integral ao ATBD MapBiomas Coleção 11:** adota diretamente a conversão oficial de produtividade aérea de forragem (`ANPP_DM = uGPP × 0,01 × 0,50 × 2,30`), evitando o empilhamento indevido de `CUE` que subestimava o campo em `−82%`.
- **Calibrado para pastagens sob pastejo e clima local:** combina tempo médio de residência aérea de `~91 dias` (`τ_ab = 0,25 ano`, validado contra **136 cortes reais de forragem do LAPIG em Goiás 2022**: média `1,44` vs. `1,58 Mg C/ha`, viés `−9%`) com renovação radicular dependente da temperatura do ar (`ERA5-Land 0,1°`, Gill & Jackson, 2000).
- **Mediana nacional convergente com o IPCC:** `7,97 Mg C/ha` em 2025 (`4,53–11,84 Mg C/ha`, p2–p98), próxima à referência do **IPCC Tabela 6.4** para pastagens tropicais úmidas (`7,6 Mg C/ha`).
- **Transparência de domínio:** calibrado para gramíneas tropicais C4 cultivadas (**Amazônia, Cerrado, Mata Atlântica e Pantanal não alagável**, classe `15`); **Caatinga** e **Pampa** ficam fora desta parametrização.

![Sensibilidade da biomassa aérea v2 e estoque vivo por bioma em 2025](docs/assets/figures/fig1_biomassa_v2_sensibilidade_campo.png)

---

## Organização do Repositório

```text
├── README.md                                              # Visão geral da abordagem v2
├── LICENSE                                                # Licença aberta MIT
├── gee/
│   └── export_pasture_carbon_stocks_v2.js                 # Script GEE oficial (7 bandas, uint16 × 100)
├── validation/
│   ├── check_control_point.py                             # Série 2020–2025 na pastagem controle (Goiânia-GO)
│   ├── validate_biomass_v2.py                             # Validação em 136 cortes GO 2022 + resumo 2025 por bioma
│   └── generate_figures_v2.py                             # Gera as 3 figuras 300 DPI em docs/assets/figures/
├── data/
│   ├── benchmarks/
│   │   ├── lapig_goias_2022_biomass_v2_validation.csv     # Extração 30 m nos 136 cortes LAPIG GO 2022
│   │   └── brazil_2025_biomass_v2_biome_stats.csv         # Estatísticas 2025 por bioma e Brasil (classe 15)
│   └── raw_field_campaigns/
│       └── brasil_pontos_campo_goias_2022.zip             # Shapefile oficial LAPIG GO 2022 (cortes mskgha)
└── docs/                                                  # Site publicado no GitHub Pages
    ├── index.html                                         # Página principal (linguagem acessível)
    ├── metodologia.html                                   # Documentação técnica (equações, sensibilidade e DOIs)
    ├── styles.css                                         # Estilo visual
    └── assets/figures/                                    # Figuras em 300 DPI
```

---

## Leitura rápida dos assets exportados no GEE

Para reduzir ~75–85% do armazenamento mantendo precisão de `0,01` (`10 kg/ha = 1 g C/m²`), o script `gee/export_pasture_carbon_stocks_v2.js` exporta as 7 bandas quantizadas em `uint16` (`× 100`, `scale_factor = 0,01`). Para recuperar as unidades físicas (`Mg C/ha`, `t MS/ha/ano`, `anos`), basta multiplicar por `0.01`:

```javascript
var bioCol = ee.ImageCollection('projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock');
var bio2025 = bioCol.filter(ee.Filter.eq('year', 2025)).first().multiply(0.01);

// Bandas físicas: c_stock_total, c_stock_aboveground, c_stock_belowground,
//                anpp_dm, anpp_c, bnpp_c, tau_root
Map.addLayer(bio2025.select('c_stock_total'), {min: 2, max: 12, palette: ['f06b6e', 'fffb8b', '62ae56', '005a32']}, 'C Vivo 2025 (Mg C/ha)');
```

## Reprodução local dos benchmarks (Python + GEE)

Requer Python 3.10+, `earthengine-api` autenticado, `numpy`, `pandas`, `geopandas` e `matplotlib`:

```bash
python3 validation/check_control_point.py
python3 validation/validate_biomass_v2.py
python3 validation/generate_figures_v2.py
```

Toda a formulação matemática, a análise de sensibilidade (`τ_ab = 0,25` vs. `0,30` vs. `0,35` vs. `CUE = 0,47` vs. partição `38%/62%`), a matriz de rastreabilidade de parâmetros (Tabela, Equação, Página e DOI) e o alinhamento ao **[ATBD de Pastagens da Coleção 11](https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Pasture-Appendix-ATBD-Collection-11-V1.pdf)** (Seções 9.1–9.2, pp. 37–38) estão detalhados em **[metodologia.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html)**.

## Licença

Distribuído sob licença [MIT](LICENSE).
