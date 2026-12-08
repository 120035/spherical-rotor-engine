# 卡住點破解 v0.3

**生成**：2026-12-08（Asia/Hong_Kong）  
**前序**：iteration v0.2「仍然卡住」五項  
**約束**：未建／推 GitHub；敏感設計私留；非正式法律意見

---

## 狀態總表

| # | 題目 | 狀態 | 一句 |
|---|---|---|---|
| 1 | nc／每軸轉點火 | **部分** | Okabe n=3 → ~2 次／軸轉／轉子（置信中）；功率暫用 Wankel `/60` 下限 |
| 2 | 誠實 L2 評分 | **已解決** | 球形 17 ≪ X／SPARCS 25；球體唔做首機主線 |
| 3 | FTO | **部分** | Okabe 失效；LP／SPARCS 勿抄；要律師 |
| 4 | BOM 質量 | **已解決** | 15 kW≈18.4 kg；40 kW≈36.7 kg；45–55@360+ kW 否決 |
| 5 | SFC／排放 | **部分** | BSFC 帶 ~280–420 g/kWh；非 CFD；排放定性 |

---

## 1. nc／點火

詳見 `kinematics_nc.md`。  
解析：ω∶ω'=1∶(2/3) → 行星∶自旋=3∶2；若每面每自旋轉一次 Otto → **2 firings／principal 軸轉／轉子**。  
Motion proxy 合計極小值 = 2，一致。  
**剩餘**：port CAD。

## 2. L2 評分（誠實）

| 形態 | 總分／35 |
|---|---|
| LiquidPiston X | 25 |
| SPARCS-Wankel | 25 |
| 球形進動 Okabe 類 | 17 |
| Nutating／Quasiturbine | 16 |

**推薦**：首機走高 TRL 可轉子路線（Wankel+可 FTO 冷卻，或授權／設計圍繞 X 原則）；球形留研究軌。

## 3. FTO

見 `fto_sketch.md`。**非正式法律意見。**

## 4. BOM

見 `bom_mass_estimate.*`。

## 5. SFC

見 `sfc_emissions_model.*`。錨點：RENESIS 257.4 g/kWh；XTS-210 目標 <350。

---

## 若日後公開 GitHub

只建議放：`power_check.*`、`kinematics_nc.*` 工具。  
**私留**：新型密封、冷卻回路細節、CAD、性能目標、本 v0.3 內敏感設計選擇。

**End of v0.3**
