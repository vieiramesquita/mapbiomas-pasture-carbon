# Carbono em Pastagens Brasileiras (30 m, 2000–2025)

Modelagem espacialmente explícita em **Google Earth Engine (30 m)** dos estoques de **Biomassa Vegetal Viva (`v2`)** e da série dinâmica de **Carbono Orgânico do Solo (`0–30 cm`, `v3`)** em pastagens brasileiras (**MapBiomas Coleção 11 / LAPIG-UFG**).

> **Documentação completa (GitHub Pages):** **[https://vieiramesquita.github.io/mapbiomas-pasture-carbon/](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/)** — portal técnico completo com equações, justificativa do `CUE`, figuras em 300 DPI e benchmarks reprodutíveis.

---

## Visão Geral dos Dois Produtos

| Produto | Script GEE | Modelo / Base Científica | Bandas Exportadas (16-bit, `× 100`) |
| :--- | :--- | :--- | :--- |
| **Biomassa Vegetal Viva (`v2`)** | [`export_pasture_carbon_stocks_v2.js`](export_pasture_carbon_stocks_v2.js) | GPW `uGPP` + `LUEmax = 0,50` + `BcF = 2,30` (MapBiomas/LAPIG) + Hui & Jackson (2006) + Scurlock et al. (2002) + Gill & Jackson (2000) via ERA5-Land `0,1°` | `uint16` (`scale_factor = 0.01`): `c_stock_total`, `c_stock_aboveground`, `c_stock_belowground`, `anpp_dm`, `anpp_c`, `bnpp_c`, `tau_root` |
| **SOC Dinâmico `0–30 cm` (`v3`)** | [`export_pasture_soc_series.js`](export_pasture_soc_series.js) | **IPCC (2019 Refinement) Tier 2** 3-Pool (`Active`, `Slow`, `Passive`, Century) + MapBiomas Solo Col. 3 + Jackson et al. (1996) + Rasse et al. (2005) | `int16` (`scale_factor = 0.01`): `soc`, `delta_soc`, `delta_soc_pasture`, `soc_active`, `soc_slow`, `soc_passive`, `c_input` |

Os dois compartimentos são **acoplados pela conservação de fluxo** ($C_{\text{bg}} \cdot k_{\text{root}} = \text{BNPP}_C$) e não possuem dupla contagem. Para obter o carbono total do ecossistema em um ano $t$:

```javascript
var bio = bio2025.multiply(0.01); // uint16 -> Mg C/ha
var soc = soc2025.multiply(0.01); // int16  -> Mg C/ha (0–30 cm)
var cTotal = bio.select('c_stock_total').add(soc.select('soc'));
```

---

## Por que o `CUE` não é aplicado como fator multiplicador separado?

O produto *Global Pasture Watch* (`ugpp_m`, Isik et al., 2025; baseado em Robinson et al., 2018) fornece o GPP não calibrado (*uncalibrated GPP*, antes da multiplicação por $\text{LUE}_{\max}$). No **[ATBD de Pastagens da Coleção 11](https://brasil.mapbiomas.org/wp-content/uploads/sites/3/2026/08/Pasture-Appendix-ATBD-Collection-11-V1.pdf)** (Ferreira Jr., Matos & Mesquita, 2026, **Seções 9.1 e 9.2, pp. 37–38**), a produtividade anual de matéria seca em pastagens brasileiras é definida oficialmente por:

$$\text{ANPP}_{\text{DM}} = \text{uGPP} \times 0{,}01 \times \underbrace{0{,}50}_{\text{LUE}_{\max}\text{ (Veloso 2020)}} \times \underbrace{2{,}30}_{\text{BcF (43\% C)}} = \text{uGPP} \times 0{,}0115$$

aplicando **`LUEmax = 0,50 g C m⁻² dia⁻¹ MJ⁻¹`** (*Veloso et al., 2020*) e **`BcF = 2,30`** (*Biomass Conversion Factor*, conversão de carbono para massa seca baseada em 43% de C em *Brachiaria*, *Ma et al., 2018; Zanini et al., 2021; Sanquetta et al., 2022*). Como o resultado já é calibrado diretamente contra a **produtividade aérea observada em campo (`14–16 t MS/ha/ano`)**, `LUEmax = 0,50` atua operacionalmente como LUE líquida aérea efetiva — absorvendo implicitamente $\text{CUE} \times (1 - f_{\text{BNPP}})$ sobre um $\text{LUE}_{\max,\text{C4}}^{\text{bruto}}$ mais elevado.

Aplicar um fator adicional de `CUE` (`0,47`) e `(1 - f_root)` sobre `LUEmax = 0,50` (como ocorria na versão exploratória [`export_pasture_carbon_stocks.js`](export_pasture_carbon_stocks.js)) causa **dupla penalização (−82%)**, derrubando a produtividade aérea para `1,86–2,49 t MS/ha/ano` e o estoque aéreo para `0,21 Mg C/ha`, além de quebrar a compatibilidade com o Módulo de Biomassa do ATBD Col. 11. Veja a análise detalhada na Seção 2 de [`docs/index.html`](docs/index.html).

---

## Principais Resultados & Rastreabilidade das Amostras de Validação

Todas as fontes paramétricas (Tabela, Equação, Página e DOI) e os protocolos exatos das 4 bases de validação estão detalhados na Seção 5 e Seção 6 de **[docs/index.html](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/#parametros)**, distinguindo explicitamente amostras no GEE de coletas primárias de campo:

- **Base A — Controle agronômico de Goiânia (`-49.271476, -16.602731`) & buffer 150 m (`N = 101` pixels 30 m):** pastagem cultivada classe 15 (`2000–2025`, `14–16 t MS/ha/ano`) para diagnóstico `v1 → v2` e teste contrafactual (`−60% ANPP` pós-2005 → `−8,20 Mg C/ha`).
- **Base B — Amostragem espacial no GEE (`N = 399` pixels persistentes, `seed = 42` — *não são coletas de campo*):** sorteio estratificado em 8 caixas pecuárias nos 4 biomas-alvo C4 (`simulate_soc_series.py`): fechamento biofísico **`SS₀₀ = 41,7` vs. `SOC₀₀ = 42,7 Mg C/ha` (`−2%`)**, `ΔP = −0,12 Mg C/ha`, e gradiente emergente contra `pasture_quality_2023` (MapBiomas Col. 9, `N = 365`: `57% → 44% → 19%` perdendo C).
- **Base C — Perfis primários publicados em campo (`29` sítios em `field_benchmark_lapig_embrapa.csv`):** 10 perfis GPS exatos de *Silva (2019, Tese LAPIG/UFG, Apêndice IV)* + 9 polos Embrapa/coautores `0–30 cm` (*Jantalia 2006 BT11*, *Segnini 2019*, *Leite, Fontana et al. 2025 Catena 249:108670*, *Costa 2009*, *Bernoux 1999*, *Cardoso 2010 PAB 45:1028* com interpolação explícita `0–30*` entre `0–20` e `0–40 cm`) + 6 polos `0–20/0–40 cm` e 4 estações diagnósticas Caatinga (*Souza, Menezes et al. 2025 J. Arid Env. 229:105401*, excluídos da métrica `0–30 cm`). Em `0–30 cm`: **`r = +0,74`**, `Bias = +1,5`, `RMSE = 11,5 Mg C/ha` (`n = 18`, excl. outlier analítico `BHRV_04 = 95,8`; com todos os 19: `r = +0,60`, `Bias = −1,4`).
- **Base D — Campanhas oficiais de campo LAPIG (`N = 1.686` pontos em `Pontos_Campo_Lapig/*.zip`):** 136 cortes de forragem GO 2022 (`2,00` vs. `1,58 Mg C/ha`), 115 amostras de solo em laboratório (`SS₀₀ r = +0,50` diretamente contra `C_org % = MO% / 1,724` sem premissa de densidade vs. `r = +0,21` do MapBiomas Solo; harmonização auxiliar `0–30 cm` via *Benites et al. 2007 Geoderma 139:90–97* × `1,30`) e 943 pontos de degradação classe 15 (`74%` perdendo C em solo exposto no Cerrado, `73%` na Amazônia e `82%` em Parada 2017–2018).
- **Convergência com MapBiomas Col. 7 (`CENTURY 4.5`, 1 km — *Santos et al. 2023 Land 12:60; 2024*):** amplitude relativa de degradação **`+25,8%`** (Col. 7) vs. **`+24,9%`** (`v3 SS₀₀`) e taxas de recuperação de **`0,19–0,29 Mg C/ha/ano`**.

![Validação em campo LAPIG e Embrapa 0–30 cm](docs/assets/figuras/fig4_validacao_campo_lapig_embrapa_0_30cm.png)

---

## Estrutura do Repositório

```text
├── export_pasture_carbon_stocks_v2.js   # GEE: Estoque anual de biomassa viva (v2, uint16 x100)
├── export_pasture_soc_series.js         # GEE: Série dinâmica SOC 0–30 cm (v3, int16 x100)
├── export_pasture_carbon_stocks.js      # GEE: Versão exploratória v1 (referência de auditoria CUE)
├── check_carbon_values.py               # Diagnóstico v2 na coordenada de controle (Goiânia-GO)
├── simulate_soc_series.py               # Verificação GEE v3: série Goiânia, 399 pixels e Qualidade Col. 9
├── validate_field_benchmark.py          # Validação contra 29 sítios primários (LAPIG + Embrapa)
├── validate_lapig_field_2022.py         # Validação em massa contra campanhas LAPIG (N = 1.686 pontos)
├── generate_presentation_figures.py     # Geração reprodutível das 6 figuras 300 DPI em docs/assets/figuras/
├── field_benchmark_lapig_embrapa.csv    # Tabela consolidada do benchmark de campo (29 sítios)
├── lapig_field_2022_gee_validation.csv  # Extração GEE a 30 m nos 996 pontos das campanhas 2022
├── Pontos_Campo_Lapig/                  # Shapefiles oficiais das campanhas de campo LAPIG (.zip)
└── docs/                                # Site estático GitHub Pages (index.html, styles.css, figuras)
```

---

## Domínio Biogeográfico de Validade

- **Domínio validado (gramíneas tropicais C4 — *Urochloa* / *Megathyrsus*):** **Amazônia, Cerrado, Mata Atlântica e Pantanal** (restrito à classe `15` em áreas não inundáveis).
- **Fora do domínio principal:** **Caatinga** (semiárido/xerófitas) e **Pampa** (campos subtropicais mistos C3/C4) requerem parametrização regional própria.

---

## Como Reproduzir os Benchmarks

Pré-requisitos: Python 3.10+, `earthengine-api` autenticado (`earthengine authenticate`), `numpy`, `pandas`, `geopandas`, `matplotlib`.

```bash
python3 check_carbon_values.py
python3 simulate_soc_series.py
python3 validate_field_benchmark.py
python3 validate_lapig_field_2022.py
python3 generate_presentation_figures.py
```

## Licença

Distribuído sob a licença [MIT](LICENSE).
