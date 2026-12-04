# Carbono nas Pastagens Brasileiras (2000–2025 · 30 m)

> **Site do projeto (leitura acessível):** **[https://vieiramesquita.github.io/mapbiomas-pasture-carbon/](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/)**  
> **Documentação técnica completa (equações, fontes e benchmarks):** **[metodologia.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html)**

Este repositório reúne os mapas, códigos e validações desenvolvidos no âmbito do **MapBiomas Pastagens (Coleção 11) / LAPIG-UFG** para estimar, ano a ano e no detalhe de `30 m × 30 m`, quanto carbono está armazenado nas pastagens brasileiras — separando o que está na **planta viva** do que se acumula ou se perde no **solo (`0–30 cm`)**.

---

## Em poucas palavras

- **Mais de 80% do carbono está no solo:** o capim vivo cresce e se renova ao longo do ano, enquanto a camada de `0–30 cm` do solo funciona como o reservatório de longo prazo onde o carbono realmente se acumula (sob bom manejo) ou se perde (sob degradação).
- **Detalhe de talhão (30 metros, 2000–2025):** permite enxergar diferenças entre áreas vigorosas e manchas com solo exposto dentro da mesma fazenda.
- **Testado contra dados reais de campo:** validado com **1.686 pontos das expedições oficiais do LAPIG**, **29 estudos primários da Embrapa e universidades** e comparado à Coleção 7 do MapBiomas.
- **Transparência de limites:** validado para pastagens tropicais cultivadas na **Amazônia, Cerrado, Mata Atlântica e Pantanal (áreas não alagáveis)**; **Caatinga, Pampa e áreas alagáveis do Pantanal** ficam fora desta calibração e requerem parâmetros próprios.

![Validação em campo LAPIG e Embrapa 0–30 cm](docs/assets/figures/fig4_validacao_campo_lapig_embrapa_0_30cm.png)

---

## Organização do Repositório

```text
├── README.md                                 # Visão geral do projeto
├── LICENSE                                   # Licença aberta MIT
├── gee/                                      # Scripts Google Earth Engine (JavaScript)
│   ├── export_pasture_carbon_stocks_v2.js    # Mapas de carbono na planta viva (v2)
│   ├── export_pasture_soc_series.js          # Série dinâmica de carbono no solo 0–30 cm (v3)
│   └── legacy/
│       └── export_pasture_carbon_stocks_v1.js # Versão exploratória inicial (referência)
├── validation/                               # Scripts Python de validação e gráficos
│   ├── check_control_point.py                # Checagem rápida na pastagem controle (Goiânia-GO)
│   ├── simulate_soc_series.py                # Testes multi-bioma (399 pixels) e qualidade Col. 9
│   ├── validate_field_benchmark.py           # Validação contra 29 estudos (LAPIG + Embrapa)
│   ├── validate_lapig_campaigns.py           # Validação em massa (1.686 pontos LAPIG)
│   └── generate_figures.py                   # Gera as 6 figuras em alta resolução
├── data/                                     # Dados e tabelas de validação
│   ├── benchmarks/                           # CSVs reprodutíveis dos testes no GEE
│   └── raw_field_campaigns/                  # Shapefiles oficiais das campanhas LAPIG (.zip)
└── docs/                                     # Site publicado no GitHub Pages
    ├── index.html                            # Página principal (linguagem acessível)
    ├── metodologia.html                      # Documentação técnica (equações, fontes e DOIs)
    ├── styles.css                            # Estilo visual
    └── assets/figures/                       # Figuras em 300 DPI
```

---

## Para Pesquisadores e Equipes Técnicas

Toda a formulação matemática, a análise de sensibilidade da biomassa aérea sob pastejo (`τ_ab = 0,25 ano` / ~91 dias, comparada a `0,35 ano`, `CUE = 0,47` e partição `38%/62%` frente a 136 cortes LAPIG em Goiás), a matriz de rastreabilidade de parâmetros (Tabela, Equação, Página e DOI), a tabela auditável dos 29 perfis de campo e o alinhamento ao **[ATBD de Pastagens da Coleção 11](https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Pasture-Appendix-ATBD-Collection-11-V1.pdf)** (Seções 9.1–9.2, pp. 37–38: `LUEmax = 0,50` de *Veloso et al., 2020* e `BcF = 2,30` de *Ma et al., 2018; Zanini et al., 2021; Sanquetta et al., 2022*) estão detalhados em **[metodologia.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/metodologia.html)**.

### Leitura rápida dos assets exportados no GEE
Os assets são exportados em 16 bits quantizados (`× 100`, `scale_factor = 0,01`) para reduzir ~75–85% do espaço em nuvem (`uint16` na biomassa viva `v2`; `int16` no solo `v3`, mantendo a simulação 2000–2025 em `float32`). Para recuperar as unidades físicas (`Mg C/ha`, `t MS/ha/ano`, `anos`), basta multiplicar por `0.01`:

```javascript
var bio2025 = bioCol.filter(ee.Filter.eq('year', 2025)).first().multiply(0.01);
var soc2025 = socCol.filter(ee.Filter.eq('year', 2025)).first().multiply(0.01);
var cTotal  = bio2025.select('c_stock_total').add(soc2025.select('soc'));
```

### Reprodução local dos benchmarks (Python + GEE)
Requer Python 3.10+, `earthengine-api` autenticado, `numpy`, `pandas`, `geopandas` e `matplotlib`:

```bash
python3 validation/check_control_point.py
python3 validation/simulate_soc_series.py
python3 validation/validate_field_benchmark.py
python3 validation/validate_lapig_campaigns.py
python3 validation/generate_figures.py
```

## Licença

Distribuído sob licença [MIT](LICENSE).
