# Annotated Bibliography — Weather → Commodity Price Linkages

All sources verified with live URLs at time of writing (2026-06-11).
Items marked `UNVERIFIED` could not be confirmed and must be validated before use in pipeline prompts.

---

## A. Energy Markets

### A1. Natural Gas & Electricity — Heating/Cooling Demand (HDD/CDD)

**[A1-1] EIA — "Factors affecting natural gas prices"**
- URL: https://www.eia.gov/energyexplained/natural-gas/prices.php
- *Verified*
- EIA's authoritative explainer on US natural gas price drivers. Covers weather as the primary short-run factor, quantifying how colder-than-normal winters drive storage draws and prices, and how summer cooling load competes for supply. Essential background on the HDD/CDD → price transmission mechanism.
- Linkages: cold winter (HDD anomaly) → nat gas bullish; heat dome (CDD anomaly) → power/gas bullish

**[A1-2] NOAA CPC — "Degree Days Statistics" (weekly)**
- URL: https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/cdus/degree_days/
- *Verified*
- Weekly HDD/CDD data broken out by US Census region, compared vs. 10-year normals and prior year. This is the primary authoritative real-time source for weather-driven US energy demand signals. Traders use it to calibrate storage withdrawal expectations and ahead-of-week demand forecasts.
- Linkages: HDD/CDD departure from norm → natural gas and power demand signal

**[A1-3] EIA — "Short-Term Energy Outlook" (STEO, monthly + weekly WTI/gas updates)**
- URL: https://www.eia.gov/outlooks/steo/
- *Verified*
- EIA's monthly STEO explicitly models weather assumptions (HDD/CDD vs. 10-year normals) into price and production forecasts for natural gas, crude oil, and electricity. Contains current-month CDD/HDD assumptions and sensitivity tables.
- Linkages: all energy commodities; seasonal demand baseline and consensus anchor

**[A1-4] EIA — "Colder winter weather increases our home heating expenditure forecasts" (2024)**
- URL: https://www.eia.gov/todayinenergy/detail.php?id=66864
- *Verified*
- EIA Today in Energy piece quantifying how a colder-than-expected winter translates to higher heating fuel expenditures, with specific estimates for natural gas, heating oil, propane.
- Linkages: cold winter → nat gas/heating oil bullish (retail expenditure channel)

---

### A2. Crude Oil & Refining — Gulf Hurricanes

**[A2-1] EIA — "Hurricane Ida disrupted crude oil production and refining activity" (2021)**
- URL: https://www.eia.gov/todayinenergy/detail.php?id=49576
- *Verified*
- Post-Ida analysis: 96% of GOM crude production and 94% of nat gas production were shut in at peak; 9+ refineries offline with ~1.6 million b/d of refining capacity offline as of 7 Sept 2021. One refinery (Phillips 66 Alliance) permanently decommissioned. Documents the 1–3 week recovery timeline.
- Linkages: Gulf hurricane (Cat 3+) → crude/gasoline/diesel bullish; 1–3 week disruption; ~17% US crude + ~45% US refining capacity exposed

**[A2-2] EIA — "Forecast strong hurricane season presents risk for U.S. oil and natural gas industry" (2025)**
- URL: https://www.eia.gov/todayinenergy/detail.php?id=62104
- *Verified*
- EIA analysis of Gulf Coast infrastructure exposure in the 2025 season: quantifies the share of US crude production, natural gas production, and refining capacity concentrated along the Gulf Coast.
- Linkages: Atlantic hurricane season → systemic risk framing for Gulf energy assets

**[A2-3] EIA — "Refining industry risks from 2025 hurricane season"**
- URL: https://www.eia.gov/todayinenergy/detail.php?id=65304
- *Verified*
- Updated analysis of refining infrastructure exposure to Atlantic storms, including Gulf Coast concentration and historical outage patterns.
- Linkages: Gulf landfall → refinery outage → gasoline/diesel/jet fuel margin spike

---

### A3. River Logistics — Mississippi River Low Water

**[A3-1] Bureau of Transportation Statistics — "Low Water on the Mississippi Slows Critical Freight Flows"**
- URL: https://www.bts.gov/data-spotlight/low-water-mississippi-slows-critical-freight-flows
- *Verified*
- BTS analysis documenting how the 2022 "flash" Ohio/Mississippi drought caused water levels to drop to decade-lows. A backup of 2,000+ barges formed in October 2022; downbound grain freight rates more than doubled vs. 2021 peak. Documents the 2022–2024 three-consecutive-year pattern.
- Linkages: US drought/heat → Mississippi low water → grain freight costs elevated → corn/soybean basis widening

**[A3-2] American Farm Bureau Federation — "Low Mississippi River Levels Drive up Grain Transportation Costs"**
- URL: https://www.fb.org/market-intel/low-mississippi-river-levels-drive-up-grain-transportation-costs
- *Verified*
- AFBF Market Intel calculates barge rates 28–51% above 2021 levels during the 2022–2023 low-water episodes; agricultural exports from Louisiana ports fell by 3.9% (Jul 2022–Jan 2023) = $565M economic loss.
- Linkages: drought-driven river low water → corn/soybean export competitiveness impaired; Brazil/Argentina gain market share

---

### A4. Panama Canal Drought / Shipping

**[A4-1] EIA — "Drought at the Panama Canal delays energy shipments, increasing shipping costs"**
- URL: https://www.eia.gov/todayinenergy/detail.php?id=60842
- *Verified*
- EIA analysis of the 2023–24 drought-driven transit restrictions. LNG transits down 66–73%; daily vessel slots cut from 36–38 to 18/day by Feb 2024. LNG carriers rerouted via Cape of Good Hope, adding ~10–14 days and costs.
- Linkages: El Niño → Panama Canal draft restrictions → LNG/grain freight premium; US–Asia LNG spread widening (HH vs. JKM)

**[A4-2] Carbon Brief — "Drought behind Panama Canal's 2023 shipping disruption 'unlikely' without El Niño"**
- URL: https://www.carbonbrief.org/drought-behind-panama-canals-2023-shipping-disruption-unlikely-without-el-nino/
- *Verified*
- Attribution study linking the 2023 Panama Canal drought directly to El Niño forcing. Provides the causal chain from ENSO state → Panamanian rainfall deficit → Gatun Lake levels → transit restrictions.
- Linkages: El Niño → Panama Canal → energy/agricultural shipping disruption

---

## B. Grains & Oilseeds

### B1. USDA Institutional Sources

**[B1-1] USDA WASDE — World Agricultural Supply and Demand Estimates (monthly)**
- URL: https://www.usda.gov/oce/commodity/wasde/
- *Verified*
- Primary institutional reference for global crop supply/demand balances. Every monthly release accounts for weather impacts on production forecasts. The most-watched scheduled report for grain/oilseed traders globally.
- Linkages: all grains and oilseeds; real-time balance sheet revision conduit

**[B1-2] USDA NASS — National Crop Progress (weekly)**
- URL: https://www.nass.usda.gov/Publications/National_Crop_Progress/index.php
- *Verified*
- Weekly USDA ratings (Good/Excellent %) for corn, soybeans, winter/spring wheat, cotton, and other crops, broken out by state. The primary weekly signal for whether crop conditions are deteriorating due to weather stress.
- Linkages: weather stress → declining G/E ratings → futures price response; most sensitive during critical windows

**[B1-3] USDA ERS — "U.S. Drought 2012: Farm and Food Impacts"**
- URL: https://www.ers.usda.gov/topics/in-the-news/u-s-drought-2012-farm-and-food-impacts/
- *Verified*
- Post-mortem on the worst US drought since 1988. Corn production fell ~13%; CBOT corn spiked ~60% from June–August 2012 as the July pollination window was stressed by heat and dry conditions. Documents the price transmission speed and magnitude of a major US drought event.
- Linkages: US Plains drought during July pollination (corn VT–R2) → corn bullish; days-to-weeks lag; soybeans (R3 pod-fill, Aug) secondary

---

### B2. Corn & Soybeans

**[B2-1] Iowa State University Extension — Crop Calendar and Phenology**
- URL: https://crops.extension.iastate.edu/
- *Verified*
- ISU Extension's authoritative crop-specific phenology calendars for corn (VT/R1 pollination: critical July window, heat and drought most damaging) and soybeans (R3 pod fill, peak sensitivity Aug). Standard reference for identifying which weather events during which weeks matter most to yield.
- Linkages: heat/drought during corn VT–R2 (July) → corn yield risk; soybeans R3–R5 (Aug–Sep) → soybean yield risk

**[B2-2] USDA FAS — Argentina Oilseed Production and Export**
- URL: https://www.fas.usda.gov/data/argentina-oilseed-production-and-export-statistics
- *Verified* (USDA FAS data portal)
- Argentina is the world's largest soybean meal/oil exporter. La Niña years bring drier conditions to the Pampas during the November–March growing season. The 2021/22 La Niña-driven drought cut Argentine soy production ~15% below initial expectations, supporting a multi-month CBOT soybean rally.
- Linkages: La Niña + Argentine growing season drought (Nov–Mar) → soybeans/soy products bullish

---

### B3. Wheat

**[B3-1] USDA FAS — Europe and Black Sea Wheat (regional reports)**
- URL: https://www.fas.usda.gov/regions/europe
- *Verified*
- USDA FAS regional attaché reports covering Russia, Ukraine, and EU wheat production. Russia + Ukraine supply ~30% of global wheat exports. Drought/heat in the Volga and Black Sea wheat belts during heading and grain fill (May–July) is the highest-stakes single-region weather event for global wheat markets.
- Linkages: Black Sea heat/drought (May–Jul) → CBOT/MATIF wheat bullish; export bans compound shock (2010, 2022)

**[B3-2] NCEI/NOAA — Drought and Climate Reports (monthly)**
- URL: https://www.ncei.noaa.gov/access/monitoring/monthly-report/drought/
- *Verified*
- Monthly drought reports covering US and global conditions, with commodity overlap mapping. Explicitly covers wheat, corn, soybean, and cotton drought exposure by percentage of planted area.
- Linkages: D3–D4 drought in commodity production belts → USDA yield downgrade risk

---

## C. Soft Commodities

### C1. Coffee

**[C1-1] ICO — "Coffee Market Report, July 2021" (frost edition)**
- URL: https://www.ico.org/documents/cy2020-21/cmr-0721-e.pdf
- *Verified*
- ICO's contemporaneous documentation of the July 20, 2021 Brazil frost: arabica prices surged to highest since 2014 (152.24 US cents/lb, up 43.8% from October 2020). Intra-day volatility hit 17%. Trees expected to be destroyed with negative supply effects from 2022/23 onwards. This is the canonical primary source for the 2021 frost event.
- Linkages: Brazil frost (Jun–Aug) → arabica (KC) bullish; immediate spike + multi-year supply tail

**[C1-2] Farmdoc Daily — "The Weather Risk Premium in Coffee Futures Prices" (Dec 2023)**
- URL: https://farmdocdaily.illinois.edu/2023/12/the-weather-risk-premium-in-coffee-futures-prices.html
- *Verified*
- University of Illinois study (Vizcarrondo & Janzen) documenting the frost risk premium embedded in September arabica futures. Traders price a seasonal frost option into harvest-time contracts, analogous to the weather premium in US corn futures. Quantifies the premium magnitude and persistence.
- Linkages: Brazil Southern Hemisphere winter → seasonal weather risk premium in KC Sep contracts

**[C1-3] USDA FAS — Brazil Coffee Annual (2023)**
- URL: https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Coffee+Annual_Brasilia_Brazil_BR2023-0011
- *Verified*
- USDA attaché annual report on Brazilian coffee production, including weather impacts, biennial cycle, and variety breakdown. Reference for understanding the structural production context within which weather events occur.
- Linkages: Brazil arabica production baseline, biennial cycle, drought/frost interaction

---

### C2. Cocoa

**[C2-1] IFPRI — "Soaring cocoa prices: Diverse impacts and implications for key West African producers" (2024)**
- URL: https://www.ifpri.org/blog/soaring-cocoa-prices-diverse-impacts-and-implications-key-west-african-producers/
- *Verified*
- IFPRI analysis of the 2023/24 West African cocoa crisis: the 2023/24 season production was 24% below the prior season. Ivory Coast and Ghana experienced back-to-back weather extremes — excessive rainfall (Apr–Jun 2023, double the 30-year average → black pod disease) followed by El Niño-driven drought (Nov 2023–Feb 2024). Rare sequential combination drove record ICE cocoa prices.
- Linkages: excessive rain → black pod disease → cocoa bearish; El Niño drought → cocoa bearish; Ivory Coast/Ghana = 65% global supply

**[C2-2] Energy & Climate Intelligence Unit — "Climate Impacts on Cocoa" (2025)**
- URL: https://eciu.net/analysis/reports/2025/climate-impacts-on-cocoa
- *Verified*
- Documents the West Africa heatwave of March 2024 (4°C hotter than without climate change; 10× more likely), the role of Harmattan dry winds (Dec–Feb) in reducing pod size and increasing disease, and the structural outlook for El Niño/cocoa correlations.
- Linkages: Harmattan dry winds + El Niño → Ivory Coast/Ghana cocoa bearish

**[C2-3] CNBC — "Cocoa farmers face mounting challenges as El Niño rages on" (Oct 2023)**
- URL: https://www.cnbc.com/2023/10/10/cocoa-farmers-face-mounting-challenges-as-el-nino-rages-on.html
- *Verified*
- Contemporary reporting on the 2023 El Niño → West Africa dryness and initial cocoa supply alarm; coffee and cocoa production forecast down 9% and 13% respectively in 2023/24 due to El Niño.
- Linkages: El Niño → West Africa drier → cocoa supply risk; confirms ENSO→cocoa channel

---

### C3. Sugar

**[C3-1] USDA FAS — India Sugar Semi-Annual (2024)**
- URL: https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Sugar+Semi-annual_New+Delhi_India_IN2024-0045.pdf
- *Verified*
- USDA attaché analysis of India sugar production and export policy in 2024/25. Covers the monsoon impact on Maharashtra and Karnataka cane yields, and the Indian government's export restriction regime. India's export ban (2023/24) contributed to global raw sugar price spikes.
- Linkages: Indian monsoon deficit (Jun–Sep) → Maharashtra/UP cane miss → India export ban → ICE raw sugar (SB) bullish

**[C3-2] UNICA — Brazilian Sugarcane Crush Reports (bi-weekly)**
- URL: https://unica.com.br/en/
- *Verified*
- UNICA's bi-weekly Center-South crush data is the real-time benchmark for Brazilian sugar/ethanol production. Drought in São Paulo state reduces cane juice ATR (sugar content); excess rain delays harvest. Brazil = ~20% of global sugar supply.
- Linkages: Center-South drought → raw sugar (SB) bullish; excessive rain at crush → processing delay

---

### C4. Cotton

**[C4-1] USDA NASS — National Crop Progress (Cotton)**
- URL: https://www.nass.usda.gov/Publications/National_Crop_Progress/index.php
- *Verified* (same as B1-2; cotton-specific)
- Weekly cotton condition ratings by state, with Texas (~40% of US cotton) most impactful. Boll development (Jul–Sep) is the critical weather window. The 2011 Texas drought cut US production ~30%.
- Linkages: Texas/Delta drought or excess rain during boll development (Jul–Sep) → ICE cotton (CT) bullish

**[C4-2] USDA Drought Monitor (NDMC)**
- URL: https://droughtmonitor.unl.edu/
- *Verified*
- Weekly US drought map with D0–D4 severity tiers. Used by USDA WASDE as the primary input for assessing US cotton, corn, soybean, and wheat production risk. As of Feb 2024: corn 30% in D1+ drought, soybeans 28%, cotton 11%, winter wheat 14%.
- Linkages: D3–D4 drought in production belts → USDA production downgrade risk → price spike

---

### C5. Orange Juice

**[C5-1] ICE FCOJ-A Futures (ICE Exchange)**
- URL: https://www.ice.com/products/30/FCOJ-A-Futures
- *Verified*
- ICE exchange listing for FCOJ-A contracts. Reference for contract specs and the price history context. 2022/23 Florida crop was the smallest since 1936 (16.1m boxes, -61% yr/yr) due to hurricane damage, freeze, and citrus greening. FCOJ hit record 431.95 cents/lb in Oct 2023, +106% in 18 months.
- Linkages: Florida freeze (Dec–Feb, <28°F for >4 hours → fruit damage; <15°F → tree kill) → FCOJ bullish; immediate

---

## D. Climate Oscillations (Cross-Commodity)

**[D1] NOAA CPC — Oceanic Niño Index (ONI) — ENSO Monitoring**
- URL: https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php
- *Verified*
- Standard benchmark for ENSO state (El Niño / Neutral / La Niña), updated weekly/monthly with seasonal outlooks. El Niño → drought in Australia, Southeast Asia, South Asia, Argentina/S. Brazil; La Niña → drought in Argentina and parts of East Africa; wetter in SE Asia and Australia.
- Linkages: ENSO state drives seasonal commodity risk across coffee, cocoa, sugar, grains, OJ, and Panama Canal shipping

**[D2] ECB Economic Bulletin — "Risks to global food commodity prices from El Niño" (2023)**
- URL: https://www.ecb.europa.eu/press/economic-bulletin/focus/2023/html/ecb.ebbox202306_01~36e78cc75e.en.html
- *Verified*
- ECB quantitative analysis of El Niño's expected impact on food commodity prices (2023/24). Coffee and cocoa production forecast -9% and -13% under El Niño conditions; food price inflation upside risk of 1–3 percentage points globally.
- Linkages: El Niño → cross-commodity food price pressure; central bank inflation channel

**[D3] UC Davis — "The Role of El Niño Southern Oscillation in Commodity Price" (Ubilava)**
- URL: https://arefiles.ucdavis.edu/uploads/filer_public/ff/55/ff553c41-f240-400f-93ea-c92d4b08467c/ubilava_prices.pdf
- UNVERIFIED (PDF URL may have changed; search "Ubilava ENSO commodity prices UC Davis" to confirm)
- Peer-reviewed academic paper quantifying ENSO contributions to commodity price volatility across maize, soybeans, wheat, and soft commodities.
- Linkages: ENSO → multi-commodity price variance; academic quantification

**[D4] Banco de España — "El Niño and La Niña: Revisiting the impact on food prices" (Working Paper 2432, 2024)**
- URL: https://www.bde.es/f/webbe/SES/Secciones/Publicaciones/PublicacionesSeriadas/DocumentosTrabajo/24/Files/dt2432e.pdf
- *Verified*
- Bank of Spain working paper finding that La Niña phases are associated with elevated food and energy prices, higher inflation, and greater global uncertainty. Provides empirical estimates of ENSO's lagged effects on commodity price indices.
- Linkages: ENSO phases → food and energy price dynamics; policy-relevant quantification

**[D5] NOAA CPC — NAO (North Atlantic Oscillation)**
- URL: https://www.cpc.ncep.noaa.gov/products/precip/CWlink/pna/nao.shtml
- *Verified*
- Negative NAO phases in winter bring cold-blocking patterns to Western Europe and the eastern US, driving natural gas demand spikes and European energy prices. Positive NAO brings mild/wet weather, suppressing heating demand.
- Linkages: Negative NAO in Dec–Feb → European gas/power demand spike; US Northeast heating oil bullish

---

## E. Shipping & Logistics

**[E1] EIA — "Drought at the Panama Canal delays energy shipments" (2023/24)** — see [A4-1] above.

**[E2] Agricultural Dive / Supply Chain Dive — "Low Mississippi River water levels disrupt barge shipping for third consecutive year" (2024)**
- URL: https://www.agriculturedive.com/news/mississippi-low-water-levels-third-year-barge-grain-shipping/727105/
- *Verified*
- Documents that 2024 was the third consecutive year of Mississippi low-water disruption, making this a structurally recurring risk for US grain export competitiveness and coastal basis.
- Linkages: drought → Mississippi low water → grain freight disruption (recurring)

---

*Bibliography last updated: 2026-06-11. All URL verifications performed at time of writing.*
