# Carbono em Pastagens Brasileiras (30 m, 2000–2025)

Modelagem espacialmente explícita em **Google Earth Engine (30 m)** dos estoques de **Biomassa Vegetal Viva (`v2`)** e da série dinâmica de **Carbono Orgânico do Solo (`0–30 cm`, `v3`)** em pastagens brasileiras (**MapBiomas Coleção 11 / LAPIG-UFG**).

> **Documentação completa (GitHub Pages):** **[https://vieiramesquita.github.io/mapbiomas-pasture-carbon/](https://vieiramesquita.github.io/mapbiomas-pasture-carbon/)** — portal técnico completo com equações, justificativa do `CUE`, figuras em 300 DPI e benchmarks reprodutíveis.

---

## Visão Geral dos Dois Produtos

| Produto | Script GEE | Modelo / Base Científica | Bandas Exportadas (16-bit, `× 100`) |
| :--- | :--- | :--- | :--- |
| **Biomassa Vegetal Viva (`v2`)** | [`export_pasture_carbon_stocks_v2.js`](export_pasture_carbon_stocks_v2.js) | GPW `uGPP` + calibração ATBD MapBiomas/LAPIG + Hui & Jackson (2006) + Scurlock et al. (2002) + Gill & Jackson (2000) via ERA5-Land `0,1°` | `uint16` (`scale_factor = 0.01`): `c_stock_total`, `c_stock_aboveground`, `c_stock_belowground`, `anpp_dm`, `anpp_c`, `bnpp_c`, `tau_root` |
| **SOC Dinâmico `0–30 cm` (`v3`)** | [`export_pasture_soc_series.js`](export_pasture_soc_series.js) | **IPCC (2019 Refinement) Tier 2** 3-Pool (`Active`, `Slow`, `Passive`, Century) + MapBiomas Solo Col. 3 + Jackson et al. (1996) + Rasse et al. (2005) | `int16` (`scale_factor = 0.01`): `soc`, `delta_soc`, `delta_soc_pasture`, `soc_active`, `soc_slow`, `soc_passive`, `c_input` |

Os dois compartimentos são **acoplados pela conservação de fluxo** ($C_{\text{bg}} \cdot k_{\text{root}} = \text{BNPP}_C$) e não possuem dupla contagem. Para obter o carbono total do ecossistema em um ano $t$:

```javascript
var bio = bio2025.multiply(0.01); // uint16 -> Mg C/ha
var soc = soc2025.multiply(0.01); // int16  -> Mg C/ha (0–30 cm)
var cTotal = bio.select('c_stock_total').add(soc.select('soc'));
```

---

## Por que o `CUE` não é aplicado como fator multiplicador separado?

O produto *Global Pasture Watch* (`ugpp_m`, Isik et al., 2025) fornece o GPP não calibrado (*uncalibrated GPP*, antes da multiplicação por $\text{LUE}_{\max}$). Na formulação adotada pelo ATBD MapBiomas/LAPIG para gramíneas tropicais C4 (*Urochloa* / *Megathyrsus*):

$$\text{ANPP}_{\text{DM}} = \text{uGPP} \times 0{,}01 \times 0{,}50 \times 2{,}30$$

o fator empírico **`0,50 × 2,30`** já foi calibrado diretamente contra a **produtividade aérea observada em campo (`14–16 t MS/ha/ano`)**, absorvendo implicitamente o termo composto $\text{LUE}_{\max,\text{C4}}^{\text{efetivo}} \times \text{CUE} \times (1 - f_{\text{BNPP}}) / f_C$.

Aplicar um fator adicional de `CUE` (`0,47`) e `(1 - f_root)` sobre essa calibração (como ocorria na versão exploratória [`export_pasture_carbon_stocks.js`](export_pasture_carbon_stocks.js)) causa **dupla penalização (−82%)**, derrubando a produtividade aérea para `1,86–2,49 t MS/ha/ano` e o estoque aéreo para `0,21 Mg C/ha`. Veja a análise detalhada na Seção 2 de [`docs/index.html`](docs/index.html).

---

## Principais Resultados de Validação (Reprodutíveis no GEE)

- **Perfis primários em campo (`0–30 cm`, LAPIG BHRV-GO + Embrapa, `n = 18`):** `v3` atinge **`r = +0,74`**, `Bias = +1,5`, `MAE = 9,6`, `RMSE = 11,5 Mg C/ha` (superando o MapBiomas Solo Col. 3: `r = +0,73`, `RMSE = 11,6`), com partição de pools (`Ativo ~1,1%`, `Lento ~12,1%`, `Passivo ~86,8%`) coincidente com fracionamento em laboratório (*Ferreira & Pinto, 2016*; *Leite & Alves, 2025*).
- **Laboratório de solo LAPIG GO 2022 (`115` amostras reais, 100% classe 15):** o equilíbrio biofísico puro `SS₀₀` (sem ancoragem em mapas de solo) atinge **`r = +0,50`** diretamente contra `C_org %` de laboratório (vs. `r = +0,21` do MapBiomas Solo Col. 3), reduzindo o `MAE` em `−25%`.
- **Degradação em campo (`943` pontos classe 15 em 2022 + `690` pontos Parada 2017–2018):** gradiente monotônico de perda em solo exposto (**`74%`** perdendo C no Cerrado, **`73%`** na Amazônia e **`82%`** em Parada 2017–2018), separando naturalmente degradação biológica (solo exposto) de agrícola (invasoras).
- **Validação multi-bioma (`N = 399` pixels persistentes nos 4 biomas-alvo C4):** `SS₀₀ = 41,7` vs. `SOC₀₀ = 42,7 Mg C/ha` (**`−2%`**), drift global do pool Passivo virtualmente nulo (`ΔP = −0,12 Mg C/ha`), e gradiente emergente contra MapBiomas Col. 9 Qualidade da Pastagem (`57% → 44% → 19%` perdendo C).
- **Convergência com MapBiomas Col. 7 (`CENTURY 4.5`, 1 km):** amplitude relativa de degradação **`+25,8%`** (Col. 7) vs. **`+24,9%`** (`v3 SS₀₀`) e taxas de recuperação de **`0,19–0,29 Mg C/ha/ano`**.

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
