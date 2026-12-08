# 問題清單：M1／M2 覆盤（紙面可修 vs 不可解）

更新：2026-12-08 19:39 HKT（Asia/Hong_Kong）  
授權：pt417u（Ching：「你認為可以解決嘅問題解決 解決唔到嘅問題標註 最後整體擺上github」）  
狀態：**設計封口**；全部洩漏數字係**紙面模型**（非 CFD、非實測）；**未授權 RFQ／落單**（Ching：停喺設計封口）

M2 門檻（唔改）：靜態洩漏／腔 ≤ **54 L/min** 必須過（≤18＝1% 目標）；冷態 FMEP @6k ≤ **0.25 MPa** 必須過；冷態竄油 ≤ **44 g/h** 必須過。來源：`m2_cold_drag_test_plan.md`。

---

## A. 已修／可紙面閉環

| # | 問題 | 處理 | 檔案 |
|---|---|---|---|
| A1 | 公差包正文仲寫「實體 STEP 待重匯」 | 改為「殼／轉子／密封 STEP 已按冷態 0.22＋corner 意圖 v2 重匯（19:13–19:14 HKT）」，並註明冷態 rig 總裝未重併 | `m2_prototype_machining_tol.md`、`cad_m1/m2_prototype_machining_tol.md` |
| A2 | 收束包 §8「唔喺呢步重匯 STEP…外形待 Ching 叫先匯」 | 加註：本文件當時範圍；其後 intent v2 已重匯 | `theory_consolidation_m1_m2.md`、`theory_consolidation_m1_m2.json`（加 `explicitly_not_done_note_zh`） |
| A3 | 冷態 rig 軸系報告尾「STEP 待重匯」 | 改為：0.22 已寫入報告；軸系件同 apex 徑向間隙無關；總裝 STEP 未重併 | `cad_m1_cold_rig_shaft.md`、`cad_m1/cad_m1_cold_rig_shaft.md` |
| A4 | `cad_m1/README.md` 兩處「STEP 待重匯」 | 改為已重匯，並連去本檔 | `cad_m1/README.md` |
| A5 | `build_cold_rig_shaft.py` 註解 `CLEARANCE_RADIAL = … # 0.15`、`reuse M1 0.15 cold` | 改為 0.22（修訂，原 0.15）；只改註解，數值本身一直跟 `m1.CLEARANCE_RADIAL_MM = 0.22` | `cad_m1/build_cold_rig_shaft.py` |
| A6 | M1 CAD 報告假設表寫轉子間隙 0.15，json 已係 0.22 | md 改為 **0.22**（原 0.15） | `cad_m1_report.md`、`cad_m1/cad_m1_report.md` |
| A7 | 公差圖底「STEP rebuild pending」；舊 PNG 文字互相疊住 | SVG 改為「已重匯…冷態 rig 總裝未重併」；PNG 由 SVG 重新渲染 | `cad_m1/machining/tol_sheet.svg`、`tol_sheet.png` |
| A8 | 冇總入口、冇統一問題清單 | 新增 `README.md`、`ISSUES.md`、`STATUS.md`；加根目錄 `.gitignore`（排除 1.8 GB `.venv`） | 根目錄 |

---

## B. 不可解（要實驗／選型／授權／CAD 重做）

### B1. 今輪先核實到嘅 CAD 唔一致（本輪冇改 STEP）

| # | 問題 | 現況（核實方法） | 點解而家解決唔到 |
|---|---|---|---|
| B1-1 | **冷態 rig 總裝 STEP 係舊版** | `cad_m1/assembly_cold_rig.step`（同 `assembly_cold_rig/` 內副本）匯出於 17:41 HKT；入面轉子 apex 對包絡冷態間隙實測 **≈0.15 mm**，而 `rotor.step`／`rotor_grooved.step`（19:13–19:14）係 **0.22 mm**（STEP 頂點對包絡量度） | 要重跑 `build_cold_rig_assembly.py` 重新合併；本輪只准改紙面／文件。**參考尺寸以 `housing.step`、`rotor_grooved.step`、`seals/` 為準** |
| B1-2 | **轉子內孔 ⌀42.1 未打入轉子實體** | `rotor_grooved.step` 軸向圓柱面只有 ⌀24.0（代理孔）同 ⌀2.86（corner 座）；⌀42.1 只存在 `shaft_rig/rotor_bore_proxy.step` 代理環 | CAD 修改；BOM／公差包已標「孔仍待打回實體」 |
| B1-3 | **Corner 同 apex 實體重疊** | intent v2 密封：每個 corner 同 apex 重疊 **≈13.9 mm³**（重疊區 z 0.65–3.5，即 apex 密封軸向範圍內），corner↔側密封另有 ≈0.02 mm³；前序 `theory_corner_leak_paths.md` 報 22.2 mm³。Corner 座（⌀2.86）已入轉子 | 要改 corner 板／柱幾何再匯 STEP；本輪唔改 CAD。紙面洩漏預算按意圖間隙計，唔受呢個 CAD 重疊影響，但**造機前要消除** |

### B2. 要實驗／選型／授權

| # | 問題 | 現況 | 點解而家解決唔到 |
|---|---|---|---|
| B2-1 | 洩漏 CFD／實測 | 紙面名義 ≈**19.8 L/min／腔**（過 ≤54，未到 ≤18）；樂觀 ≈11.2、保守 ≈21.6；無徑向浮動 ≈46 | 係窄縫／噴嘴階量模型，冇 CFD、冇靜態洩漏台；要造機或 CFD 先驗證 |
| B2-2 | 彈簧實體＋0.5 mm 彈簧腔包裝 | apex 彈簧腔 0.50 mm 徑向（側／corner 軸向 0.25）；預壓假設 20–40 N；彈簧未有實體、冇力曲線 | 0.5 mm 高內做到 20–40 N 預壓而剛度細，要彈簧廠曲線確認；corner 徑向浮動 ≥0.20／軸向行程 ≥0.15 亦靠彈簧 |
| B2-3 | 熱場 T_h／T_r | 假設殼 105 °C／轉子 150 °C → 熱態 apex 名義 +0.0538 mm | 冇 FEA、冇熱態量測；點火後先有數據（冷拖可先量溫度） |
| B2-4 | 冷拖 FMEP／竄油 | 紙面階量 apex 摩擦 ~0.01 MPa；竄油門檻用燃油當量，計量潤滑未定 | 要冷拖 rig 實測分解（空轉軸承／裝密封／有無油） |
| B2-5 | 側口時序優化 | 時序借 RENESIS 側進／側排（假設） | 要性能／流動數據；屬 M3 點火後範圍 |
| B2-6 | 凹穴形狀 | 只定 CR9 體積 ≈20.06 cc／面；CAD 用矩形袋代理 | 形狀影響燃燒，要燃燒模擬／熱機數據 |
| B2-7 | 材料終選 | 轉子暫 6061-T6（vs 7075-T6）；殼暫鑄鐵（vs 鋁＋鐵襯）；密封暫鑄鐵 | 要 Ching 揀；材料改會改熱間隙（0.22 → 熱態 +0.054） |
| B2-8 | 平行偏移 a | 轉子側面用理想內包絡，冇 a | 要定 a 值同參數掃描，再實驗驗證對有效 CR／洩漏影響 |
| B2-9 | 側口邊緣耐久 | 側口外緣離殼膛 ≈0.73 mm；未做接觸應力 | 耐久要拆檢／實驗 |
| B2-10 | RFQ／落單 | 五件原型＋密封包可詢價；**Ching 暫停，停喺設計封口** | 要 Ching 授權先草詢價／落單 |
| B2-11 | 接觸縫 μm 階、粗糙度、油膜 | 達 ≤54 要接觸縫 μm 階；粗糙度／波紋／油膜未鎖 | 要加工樣件＋實測 |

---

## 一句

紙面能清嘅文件殘影已清；**真 M2 未閉環**：靜態洩漏、FMEP、竄油、拆檢全部要造機，而造機前要先處理 B1 三項 CAD 唔一致。
