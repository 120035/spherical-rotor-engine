# SFC／排放簡化模型

**狀態**：文獻級數量級（**非 CFD**）  
**置信度**：低至中

## 方法

η_b = η_i × η_m，η_m ≈ BMEP/(BMEP+FMEP)  
BSFC[g/kWh] = 3.6×10⁶ / (η_b × LHV)

## 情景結果

見 `sfc_emissions_model.json` → `scenarios`。

## 公開對照

| 來源 | BSFC | URL |
|---|---|---|
| RENESIS 實測最佳 | 257.4 g/kWh（33.9%） | https://doi.org/10.4271/2021-01-0638 |
| XTS-210 成熟目標 | <350 g/kWh | https://liquidpiston.com/xts-210-engine-liquidpiston |
| 現代 2.0T GDI 級 | ~230 g/kWh | Honda Technical Review PDF |
| X4 宣傳成熟（二次） | ~185 g/kWh CI-HEHC | docslib brochure mirror |

## 首機概念帶

**約 280–420 g/kWh**（SI 樂觀→密封差）；難望一開始低過 RENESIS 地圖最佳，除非固定密封＋高 CR／CI 路徑。

排放：HC／機油相關風險定性標高；無數值假 CFD。
