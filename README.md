# MapBiomas Carbono — Coleção 1 Beta: Biomassa Vegetal Viva de Pastagens Brasileiras (2000–2025 · 30 m)

> **Site do projeto (leitura acessível):** **[https://vieiramesquita.github.io/mapbiomas-pasture-carbon/](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/)**  
> **Documentação técnica completa (equações, sensibilidade, glossário e fontes):** **[metodologia.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html)**  
> **Apresentação executiva (10 slides · PDF 16:9):** **[apresentacao_mapbiomas_carbono_col1_beta.pdf](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/assets/apresentacao_mapbiomas_carbono_col1_beta.pdf)**

Este repositório reúne o código no **Google Earth Engine (GEE)**, os dados de validação, a apresentação técnica e a documentação do produto **MapBiomas Carbono — Coleção 1 Beta** (implementado em `gee/export_pasture_carbon_stocks_v2.js`), desenvolvido sobre o mapeamento anual do **MapBiomas Pastagens (Coleção 11)** pelo **Laboratório de Processamento de Imagens e Geoprocessamento da Universidade Federal de Goiás (LAPIG/UFG)** em colaboração com a **Empresa Brasileira de Pesquisa Agropecuária (Embrapa)** na conceituação e metodologia geral (inspirado na proposta prévia Tier 2 de conversão fluxo→estoque de José Igor Almeida Castro, Renan Milagres L. Novaes e equipe, julho de 2026; [Batista et al., 2025](https://doi.org/10.1016/j.jclepro.2025.146494)), para estimar, ano a ano e em resolução de `30 m × 30 m`, o **estoque instantâneo de carbono na biomassa vegetal viva** das pastagens brasileiras (parte aérea em pé + raízes vivas).

---

## Em poucas palavras

- **Planta viva — folhas/colmos e raízes (`c_stock_total = c_stock_aboveground + c_stock_belowground`):** quantifica o estoque médio anual de carbono armazenado na vegetação viva da pastagem em cada ano (`2000–2025`), expresso em **megagramas (toneladas) de carbono por hectare (`Mg C/ha`)**, sem somar estoques de anos consecutivos.
- **Alinhamento integral ao Documento de Base Teórica do Algoritmo (ATBD) do MapBiomas Coleção 11:** adota diretamente a equação oficial de **Produtividade Primária Líquida Aérea em Matéria Seca (`ANPP_DM`)** — `ANPP_DM = uGPP × 0,01 × 0,50 × 2,30` — a partir da **Produtividade Primária Bruta não calibrada (`uGPP`)** do ***Global Pasture Watch* (GPW)**, coerente com a produtividade observada em pastagens tropicais brasileiras.
- **Calibrado para pastagens sob pastejo e clima local:** combina tempo médio de residência da parte aérea em pé de `~91 dias` (`τ_ab = 0,25 ano`, validado contra **136 cortes reais de forragem em Goiás em 2022** — [Teles et al., 2025](https://doi.org/10.1002/ldr.70089): média `1,44` vs. `1,58 Mg C/ha`, viés `−8,7%`) com renovação radicular dependente da **Temperatura Média Anual do ar (`MAT`)** derivada da reanálise climática **ERA5-Land** (`0,1°`, do **Centro Europeu de Previsões Meteorológicas de Médio Prazo (ECMWF)**; modelo de Gill & Jackson, 2000).
- **Mediana nacional convergente com o Painel Intergovernamental sobre Mudanças Climáticas (IPCC):** `7,97 Mg C/ha` em 2025 (faixa do 2º ao 98º percentil: `4,53–11,84 Mg C/ha`), próxima à referência da Tabela 6.4 do IPCC para pastagens tropicais úmidas (`7,6 Mg C/ha`).
- **Transparência de domínio:** calibrado para pastagens cultivadas de gramíneas tropicais de metabolismo **C4** (como *Brachiaria/Urochloa* e *Panicum/Megathyrsus*) na **Amazônia, Cerrado, Mata Atlântica e Pantanal não alagável** (áreas mapeadas como **Pastagem no MapBiomas**); **Caatinga** (semiárido) e **Pampa** (campos subtropicais mistos C3/C4) ficam fora desta parametrização.

![Sensibilidade da biomassa aérea do MapBiomas Carbono — Coleção 1 Beta e estoque vivo por bioma em 2025](docs/assets/figures/fig1_biomassa_v2_sensibilidade_campo.png)

---

## Organização do Repositório

```text
├── README.md                                              # Visão geral do MapBiomas Carbono — Coleção 1 Beta
├── LICENSE                                                # Licença aberta MIT
├── gee/
│   └── export_pasture_carbon_stocks_v2.js                 # Script GEE oficial (7 bandas, inteiros 16 bits × 100)
├── validation/
│   ├── check_control_point.py                             # Série 2020–2025 na pastagem controle (Goiânia, Goiás)
│   ├── validate_biomass_v2.py                             # Validação em 136 cortes (Goiás 2022) + resumo 2025 por bioma
│   └── generate_figures_v2.py                             # Gera as 4 figuras em alta resolução (300 pontos por polegada (DPI))
├── data/
│   ├── benchmarks/
│   │   ├── lapig_goias_2022_biomass_v2_validation.csv     # Extração 30 m nos 136 cortes Goiás 2022 (Teles et al., 2025)
│   │   └── brazil_2025_biomass_v2_biome_stats.csv         # Estatísticas 2025 por bioma e Brasil (Pastagem no MapBiomas)
│   └── raw_field_campaigns/
│       └── brasil_pontos_campo_goias_2022.zip             # Shapefile oficial Goiás 2022 (Teles et al., 2025; 460 pontos / 136 cortes)
└── docs/                                                  # Site publicado no GitHub Pages
    ├── index.html                                         # Página principal (linguagem acessível + glossário)
    ├── metodologia.html                                   # Documentação técnica (equações, sensibilidade, glossário e DOIs)
    ├── styles.css                                         # Estilo visual
    └── assets/
        ├── apresentacao_mapbiomas_carbono_col1_beta.pdf   # Apresentação executiva 16:9 (10 slides)
        └── figures/                                       # Figuras em 300 DPI
```

---

## Leitura rápida dos assets exportados no Google Earth Engine

Para reduzir ~75–85% do armazenamento mantendo precisão de `0,01` (`10 kg/ha = 1 g C/m²`), o script `gee/export_pasture_carbon_stocks_v2.js` exporta as 7 bandas quantizadas em **inteiros sem sinal de 16 bits (`uint16`)** multiplicadas por `100` (`scale_factor = 0,01`). Para recuperar as unidades físicas (`Mg C/ha`, toneladas de matéria seca por hectare por ano (`t MS/ha/ano`) e `anos`), basta multiplicar por `0.01`:

```javascript
var bioCol = ee.ImageCollection('projects/mapbiomas-brazil/assets/LAND-COVER/COLLECTION-11/PASTURE/classification-carbon-stock');
var bio2025 = bioCol.filter(ee.Filter.eq('year', 2025)).first().multiply(0.01);

// Bandas físicas: c_stock_total, c_stock_aboveground, c_stock_belowground (Mg C/ha),
//                anpp_dm (t MS/ha/ano), anpp_c, bnpp_c (Mg C/ha/ano), tau_root (anos)
Map.addLayer(bio2025.select('c_stock_total'), {min: 2, max: 12, palette: ['f06b6e', 'fffb8b', '62ae56', '005a32']}, 'C Vivo 2025 (Mg C/ha)');
```

## Reprodução local dos benchmarks (Python + GEE)

Requer Python 3.10+, `earthengine-api` autenticado, `numpy`, `pandas`, `geopandas` e `matplotlib`:

```bash
python3 validation/check_control_point.py
python3 validation/validate_biomass_v2.py
python3 validation/generate_figures_v2.py
```

---

## Glossário rápido de siglas e unidades

| Sigla / Símbolo | Significado |
| :--- | :--- |
| **`ATBD`** | *Algorithm Theoretical Basis Document* — Documento de Base Teórica do Algoritmo oficial do MapBiomas. |
| **`Embrapa`** | Empresa Brasileira de Pesquisa Agropecuária — colaboração na conceituação e metodologia geral Tier 2 (José Igor Almeida Castro, Renan Milagres L. Novaes e equipe). |
| **`LAPIG / UFG`** | Laboratório de Processamento de Imagens e Geoprocessamento / Universidade Federal de Goiás. |
| **`GEE`** | *Google Earth Engine* — plataforma em nuvem de processamento geoespacial. |
| **`GPW`** | *Global Pasture Watch* — iniciativa global de mapeamento e produtividade de pastagens a 30 m. |
| **`uGPP`** | *Uncalibrated Gross Primary Productivity* — produtividade primária bruta não calibrada (antes da aplicação de `LUEmax`). |
| **`LUEmax`** | *Maximum Light Use Efficiency* — eficiência máxima de uso da luz (`0,50 g C m⁻² dia⁻¹ MJ⁻¹`). |
| **`BcF`** | *Biomass Conversion Factor* — fator de conversão de carbono em massa seca vegetal (`2,30 t MS / Mg C`, equivalente a ~43% de C). |
| **`ANPP_DM` / `ANPP_C`** | *Aboveground Net Primary Productivity* — produtividade primária líquida aérea em matéria seca (`t MS/ha/ano`) ou em carbono (`Mg C/ha/ano`). |
| **`BNPP_C`** | *Belowground Net Primary Productivity* — produtividade primária líquida subterrânea (produção anual de raízes em `Mg C/ha/ano`). |
| **`τ_ab` (`TAU_AB`)** | Tempo médio de residência da biomassa aérea em pé sob pastejo (`0,25 ano ≈ 91 dias`). |
| **`τ_root` (`tau_root`)** | Tempo médio de residência das raízes vivas antes da renovação/mortalidade (em anos), calculado em função da temperatura (`MAT`). |
| **`C_ab` / `C_bg` / `C_total`** | Estoques médios de carbono na biomassa aérea viva (`c_stock_aboveground`), nas raízes vivas (`c_stock_belowground`) e no total vivo (`c_stock_total`). |
| **`MAT`** | *Mean Annual Temperature* — temperatura média anual do ar (°C), obtida da reanálise climática **ERA5-Land** (ECMWF). |
| **`IPCC`** | *Intergovernmental Panel on Climate Change* — Painel Intergovernamental sobre Mudanças Climáticas. |
| **`C3` / `C4`** | Tipos de metabolismo fotossintético de plantas: **C4** (gramíneas tropicais de clima quente, como *Brachiaria*) e **C3** (gramíneas de clima mais frio/temperado). |
| **`Mg C/ha` / `t MS/ha`** | Megagramas (= toneladas) de carbono por hectare / toneladas de matéria seca vegetal por hectare. |
| **`p2`, `p50`, `p98` / `Q1–Q3`** | Percentis estatísticos (2º, mediana = 50º e 98º percentil) e intervalo interquartil (25% a 75% das observações). |
| **`MAE` / `RMSE`** | *Mean Absolute Error* (Erro Médio Absoluto) e *Root Mean Square Error* (Raiz do Erro Quadrático Médio). |
| **`uint16`** | Inteiro sem sinal de 16 bits (`0` a `65.535`), formato numérico compacto usado na exportação raster (`× 100`). |

O glossário completo (incluindo campos de shapefile e siglas de radiação/estatística) e todas as referências com *Digital Object Identifier* (**DOI**) estão em **[metodologia.html#glossario](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html#glossario)**.

## Como citar e Créditos

- **Coordenação (LAPIG/UFG):** Laerte Guimarães Ferreira Jr., Ana Paula Matos, Vinicius Vieira Mesquita.
- **Colaboração Metodológica — Conceituação e Metodologia Geral (Embrapa):** José Igor Almeida Castro, Renan Milagres L. Novaes.
- **Citação sugerida:** Ferreira Jr., L. G.; Matos, A. P.; Mesquita, V. V.; Castro, J. I. A.; Novaes, R. M. L. (2026). *MapBiomas Carbon — Collection 1 Beta — Algorithm Theoretical Basis Document (ATBD) — Pasture Living Plant Carbon Stock — Appendix (Version 1 Beta)*. LAPIG/UFG & Embrapa.

## Licença

Distribuído sob licença [MIT](LICENSE).
