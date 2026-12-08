# M2 冷態 rig 總裝配與落料（BOM）

**生成**：2026-12-08 17:41 HKT（Asia/Hong_Kong）
**依據**：Ching「go」→ 總裝配＋油／水道簡化＋落料
**鎖定**：0.30 L；主軸承深溝球；輸出鍵槽；鋁轉子＋鑄鐵密封；**唔改** M2 試驗門檻
**成本**：無可靠報價 → 一律「待詢價」；只分原型機加工 vs 外購

## 一句結論

冷態 rig 總裝有 STEP；油／水道示意已輸出；BOM 30 行；鍵槽=keyed_output_stub_cut；模式=full_compound。

## 裝配狀態

- 總裝 STEP：`/workspace/spherical-rotor-engine/cad_m1/assembly_cold_rig.step`
- 總裝 STL：`/workspace/spherical-rotor-engine/cad_m1/assembly_cold_rig.stl`
- 合併模式：full_compound
- 未併入：（無）

## 油／水道假設

- **油**：獨立電動泵（M2）；示意進油→軸向孔→偏心噴油 stub→轉子內環道→回油。泵排量假設 ~4.0 cc/rev；待校：冷拖軸承+轉子噴油；暫 4–8 L/min 級。Mazda 式油冷轉子＝轉子內部走油帶走熱（通用描述）；本模型只示意環道＋噴油 stub，唔抄任何專利內部結構。
- **水／液冷**：殼周向 jacket 帶＋進出水接口＋8 個鑽孔代理。殼周向簡化冷卻腔／鑽孔帶示意；非 CFD 優化水道。
- 檔：`/workspace/spherical-rotor-engine/cad_m1/assembly_cold_rig/oil_galleries.step`、`/workspace/spherical-rotor-engine/cad_m1/assembly_cold_rig/coolant_jacket.step`

## BOM 表

| 件號 | 名稱 | 數量 | 材料假設 | 製程 | 來源／狀態 | 成本類 | 港幣 | 備註 |
|---|---|---:|---|---|---|---|---|---|
| CR-HSG-001 | 轉子殼（trochoid housing） | 1 | 鋁合金殼＋鐵襯（假設）或鑄鐵 | CNC／鑄造後精加工 | housing.step／已有 STEP | 原型機加工 | 待詢價 | 含周向冷卻腔示意；真水道待鑽／鑄 |
| CR-SP-EXH-001 | 側板（排氣側＋真側口） | 1 | 鋁合金或鋼板（假設） | CNC | side_plate_exhaust_sideport.step／已有 STEP | 原型機加工 | 待詢價 | 側口剪影已對齊 M1 |
| CR-SP-INT-001 | 側板（進氣側＋真側口） | 1 | 鋁合金或鋼板（假設） | CNC | side_plate_intake_sideport.step／已有 STEP | 原型機加工 | 待詢價 |  |
| CR-ROT-001 | 轉子（含密封槽＋升級內孔⌀42.1） | 1 | 鋁合金（鎖定） | CNC | rotor_grooved.step + bore upgrade note／已有 STEP（孔仍待打回實體） | 原型機加工 | 待詢價 | Vs／CR9 不變；內孔由 proxy→⌀42.1 待合體 |
| CR-APX-001 | Apex 密封 | 3 | 鑄鐵（鎖定） | 磨／線割 | seals/apex_seals.step／已有 STEP | 原型機加工 | 待詢價 | 1.9×5.4×60.4 mm 假設 |
| CR-SSD-001 | 側密封 | 6 | 鑄鐵（鎖定） | 磨／線割 | seals/side_seals.step／已有 STEP | 原型機加工 | 待詢價 |  |
| CR-CNR-001 | Corner 密封（簡化銷） | 6 | 鑄鐵／鋼銷（假設） | 車／磨 | seals/corner_seals.step／已有 STEP | 原型機加工 | 待詢價 | 簡化幾何 |
| CR-SPR-001 | 密封彈簧／波形簧（估計） | 15 | 彈簧鋼 | 外購 | —／僅規格 | 外購 | 待詢價 | 力曲線未定；apex×3＋側×6＋corner 估計 |
| CR-SHA-001 | 偏心軸（含輸出鍵槽） | 1 | 鋼（假設） | 車／銑／磨 | shaft_rig/eccentric_shaft.step＋鍵槽／已有 STEP（鍵槽本輪補） | 原型機加工 | 待詢價 | e=11.6；輸出鍵槽 5×2.5×18 假設 |
| CR-BRG-M-001 | 主軸承（深溝球 like 6004） | 2 | 軸承鋼 | 外購 | shaft_rig/main_bearing_*.step／已有 STEP（外形） | 外購 | 待詢價 | 20×42×12；真型號待選 |
| CR-BRG-E-001 | 偏心軸承 | 1 | 軸承鋼 | 外購 | shaft_rig/ecc_bearing.step／已有 STEP（外形） | 外購 | 待詢價 | 30×42×20 假設 |
| CR-OSL-001 | 軸向油封（徑向唇） | 2 | NBR／FKM（假設） | 外購 | shaft_rig/oil_seal_*.step／已有 STEP（外形） | 外購 | 待詢價 | ⌀20/⌀35/7 |
| CR-ECV-EXH-001 | 端蓋（排氣側） | 1 | 鋁合金（假設） | CNC | shaft_rig/end_cover_exh.step／已有 STEP | 原型機加工 | 待詢價 | 含軸承座／油封座／進油口示意 |
| CR-ECV-INT-001 | 端蓋（進氣側） | 1 | 鋁合金（假設） | CNC | shaft_rig/end_cover_int.step／已有 STEP | 原型機加工 | 待詢價 |  |
| CR-GEAR-001 | 正時齒輪／固定齒輪 | 1 | 鋼 | 外購／滾齒 | —／僅規格 | 外購 | 待詢價 | 冷拖可暫用代理固定比；點火前要實體 |
| CR-OIL-PMP-001 | 獨立電動機油泵 | 1 | 總成 | 外購 | —／僅規格 | 外購 | 待詢價 | 對齊 M2：唔靠軸驅；排量假設 ~4 cc/rev，流量 4–8 L/min 待校 |
| CR-OIL-SEP-001 | 油氣分離器／回油收集 | 1 | 鋁／鋼 | 外購／改裝 | —／僅規格 | 外購 | 待詢價 | 竄油計量用 |
| CR-OIL-TNK-001 | 油箱＋稱重台接口 | 1 | 鋼／鋁 | 外購／焊接 | —／僅規格 | 外購 | 待詢價 |  |
| CR-OIL-GAL-001 | 油道示意件（進／軸向／噴／轉子環／回） | 1 | 示意／後鑽入實件 | 示意 CAD＋實件鑽孔 | assembly_cold_rig/oil_galleries.*／已有 STEP（示意） | 原型機加工 | 待詢價 | 非專利內部結構 |
| CR-CLT-JK-001 | 殼冷卻套／周向鑽孔帶示意 | 1 | 與殼一體或外夾套 | 鑄造／CNC 鑽 | assembly_cold_rig/coolant_jacket.*／已有 STEP（示意） | 原型機加工 | 待詢價 |  |
| CR-CLT-FIT-001 | 冷卻液進出接口（軟管接頭） | 2 | 黃銅／鋁 | 外購 | —／僅規格 | 外購 | 待詢價 | ⌀12 級假設 |
| CR-CLT-PMP-001 | 冷卻液循環泵＋恆溫 | 1 | 總成 | 外購／rig | —／僅規格 | 外購 | 待詢價 | M2：液 30±5°C |
| CR-FST-001 | 端蓋螺栓 M6（估計） | 12 | 8.8 級鋼 | 外購 | —／僅規格 | 外購 | 待詢價 | 每蓋 6；PCD 70 |
| CR-FST-002 | 定位銷 ⌀5（估計） | 4 | 鋼 | 外購 | —／僅規格 | 外購 | 待詢價 | 每蓋 2 |
| CR-FST-003 | 殼／側板緊固件包（估計） | 1 | 鋼 | 外購 | —／僅規格 | 外購 | 待詢價 | 數量待裝配圖 |
| CR-KEY-001 | 輸出鍵 | 1 | 鋼 | 外購／銑 | —／僅規格 | 外購 | 待詢價 | 配 5×2.5 鍵槽 |
| CR-SNS-TQ-001 | 扭矩／轉速傳感器安裝座 | 1 | 鋁 | CNC／外購適配 | —／僅規格（可選） | 外購 | 待詢價 | M2 必須量扭矩 |
| CR-SNS-T-001 | 溫度傳感器座（殼／側板／軸承） | 6 | 不鏽鋼套筒 | 外購／鑽孔攻牙 | —／僅規格（可選） | 外購 | 待詢價 |  |
| CR-SNS-P-001 | 室內測壓孔／火花塞孔適配 | 1 | 鋼適配 | 改裝 | —／僅規格 | 外購 | 待詢價 | 冷拖可裝壓電傳感器 |
| CR-MNT-001 | 機腳／防護罩／聯軸器 | 1 | 鋼／鋁 | 焊接／外購 | —／僅規格 | 外購 | 待詢價 | rig 安全件 |

**BOM 行數**：30


## 詢價用關鍵公差（2026-12-08 補）

五件 CNC 詳見 `m2_prototype_machining_tol.md`。摘要：

| 件 | 關鍵公差（假設） |
|---|---|
| 殼 trochoid | 輪廓 ±0.02；bore 半徑 +0.02/0；對齊冷態 apex **0.22** |
| 側板 | 厚 ±0.05；平面度 0.02；軸孔 ⌀28 H8 |
| 轉子 tip／槽／孔 | tip 0/−0.02；apex 槽寬 +0.02/0；孔 ⌀42.1 H7 |
| 偏心軸 | e±0.01；⌀20／⌀30 g6；軸頸 Ra 0.4 |
| 端蓋 | 軸承座 ⌀42 H7；油封 ⌀35 H8 |

熱態 apex：冷 0.22 → 熱 +0.0538 mm。**未授權落單**。

## 仲欠

- 真實軸承型號（ISO／廠商 PN）同壽命
- 密封彈簧力／預壓曲線
- 加工公差圖（GD&T）
- 轉子內孔 ⌀42.1 打回 `rotor_grooved` 實體
- 正時齒輪實體
- 油泵排量／揚程最終選型

## 待 Ching（≤2）

1. 轉子鋁：**6061-T6** vs **7075-T6**（暫 6061）
2. 殼：**鑄鐵** vs **鋁＋鐵襯**（暫鑄鐵／鐵襯）

## Intent v2 封口（2026-12-08 HKT）

- Corner／密封 STEP 已按意圖重匯；紙面名義洩漏 ≈**19.8 L/min／腔**（過 ≤54，未到 18）。
- **下一步要 Ching 授權先做：RFQ／落單**（五件機加＋密封包）。本輪無詢價信、無落單。
