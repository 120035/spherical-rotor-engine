# M2 真密封件 CAD（CadQuery）

**生成**：2026-12-08 19:14 HKT（Asia/Hong_Kong）  
**依據**：Ching「Go」確認 M2 試驗計劃後 → 開真密封件 CAD  
**架構**：A 經典 2D Wankel，轉子上移動 apex（通用教科書佈局；**唔抄** LiquidPiston／SPARCS／任何專利結構）  
**狀態**：幾何＋公差／熱間隙**假設**；彈簧力、鍍層、實測熱變形未做。

## 一句結論

**Intent v2 封口**：corner 外面 80.85、D=0.025、B=0.15×0.12（側隙膜）、徑向浮動≥0.20／軸向行程≥0.15；紙面名義洩漏 ≈19.8 L/min／腔（過 ≤54）。STEP 已重匯。

## 一句結論（密封尺寸）

已起 apex×3（1.9×5.4×60.4 mm）、側密封×6（厚 0.9／高 2.2 mm）、corner×6（銷 ⌀2.8 簡化）；冷態關鍵間隙：apex 側向 0.05 mm、apex 軸端 0.650 mm、側密封側向 0.05 mm（全部假設／待校準）。

## 重跑

```bash
cd /workspace/spherical-rotor-engine/cad_m1
.venv/bin/python build_seal_bodies.py
```

## 材料假設

| 件 | 假設材料 |
|---|---|
| 殼 | 鑄鐵或鋁殼＋鐵襯（假設） |
| 轉子 | 鋁合金（假設） |
| apex／側／corner 密封 | 鑄鐵（corner 可鋼銷）（假設） |

熱膨脹 α：Al 23、鑄鐵 11、鋼 12 ×10⁻⁶/K（假設）。

## Apex seal

| 項 | 值（假設） |
|---|---|
| 件數 | 3 |
| 截面厚（切向）mm | 1.9 |
| 徑向高 mm | 5.4 |
| 軸向長 mm | 60.4 |
| 冷態側向間隙／邊 mm | 0.05 |
| 冷態軸端間隙／邊 mm | 0.6500000000000021 |
| 彈簧腔（徑向）mm | 0.5 |
| 突出轉子尖 mm | 0.1 |
| 厚+2×間隙（應對槽闊 2.0） | 2.0 |
| 彈簧力方向 | radially_outward_toward_housing_trochoid |

## Side seal

| 項 | 值（假設） |
|---|---|
| 件數 | 6 |
| 厚 mm | 0.9 |
| 入槽高 mm | 2.2 |
| 冷態側向間隙／邊 mm | 0.05 |
| 兩端預留 corner 空隙 mm | 0.05 |
| 突出側面 mm | 0.05 |
| 厚+2×間隙（應對槽闊 1.0） | 1.0 |
| 三段中心線長 mm | [134.426, 134.426, 134.426] |
| 過側口 | 側密封掃過側口邊緣；模型只標註，無 CFD／邊緣倒角優化 |

## Corner seal（簡化）

| 項 | 值（假設） |
|---|---|
| 件數 | 6 |
| 幾何 | intent_v2_endband_plate_plus_stem |
| 外面 r mm | 80.85 |
| 徑向高／切向寬 mm | 5.7／2.8 |
| 定位銷徑／座深 mm | 2.8／3.5 |
| 冷態↔apex（D）mm | 0.025 |
| 冷態↔側密封 mm | 0.15 |
| 徑向浮動行程 min mm | 0.2 |
| 軸向彈簧行程 min mm | 0.15 |

## 公差／熱間隙表

| 項目 | 冷態（M2 拖：油 40°C／液 30°C 級） | 熱機假設（殼 ~105°C） | 同 M2 關係 |
|---|---|---|---|
| apex_tangential_gap_each_side | 0.0503 | 0.0511 | blow-by／顫振 |
| apex_axial_end_gap_each | 0.6592 | 0.6824 | blow-by（端洩） |
| side_seal_groove_gap_each_side | 0.0502 | 0.051 | blow-by＋FMEP |
| apex_radial_spring_pocket | 0.5 | 0.5 | 彈簧預留 |
| rotor_to_housing_radial_clearance | 0.22 | 0.0538 | 接觸／摩擦 |
| corner_to_apex_gap | 0.025 | 0.025 | 靜態洩漏 |
| corner_to_side_gap | 0.15 | 0.15 | 靜態洩漏 |
| corner_radial_float_travel | 0.2 | 0.2 | 規格：≥0.20 解決熱態頂硬 0.16 |
| corner_axial_spring_stroke | 0.15 | 0.15 | 規格：≥0.15；冷態突出 0.05（唔 |

## 自洽檢查

- apex：厚 1.9 + 2×0.05 = 2.0 ≈ 槽闊 2.0
- side：厚 0.9 + 2×0.05 = 1.0 ≈ 槽闊 1.0
- 凹穴干涉：密封件裝喺槽內／角位，唔切入 CR9 凹穴固體（同先前槽切除核對一致）

## 檔案

- `apex_seals_step`: `/workspace/spherical-rotor-engine/cad_m1/seals/apex_seals.step`
- `apex_seals_stl`: `/workspace/spherical-rotor-engine/cad_m1/seals/apex_seals.stl`
- `side_seals_step`: `/workspace/spherical-rotor-engine/cad_m1/seals/side_seals.step`
- `side_seals_stl`: `/workspace/spherical-rotor-engine/cad_m1/seals/side_seals.stl`
- `corner_seals_step`: `/workspace/spherical-rotor-engine/cad_m1/seals/corner_seals.step`
- `corner_seals_stl`: `/workspace/spherical-rotor-engine/cad_m1/seals/corner_seals.stl`
- `seal_pack_step`: `/workspace/spherical-rotor-engine/cad_m1/seals/seal_pack.step`
- `seal_pack_stl`: `/workspace/spherical-rotor-engine/cad_m1/seals/seal_pack.stl`
- `assembly_with_seals_step`: `/workspace/spherical-rotor-engine/cad_m1/assembly_with_seals.step`
- `assembly_with_seals_stl`: `/workspace/spherical-rotor-engine/cad_m1/assembly_with_seals.stl`
- `screenshots`: `{'apex_section': '/workspace/spherical-rotor-engine/cad_m1/shot_seal_apex_section.png', 'corner_closeup': '/workspace/spherical-rotor-engine/cad_m1/shot_seal_corner_closeup.png', 'exploded': '/workspace/spherical-rotor-engine/cad_m1/shot_seal_exploded.png'}`

## 仲欠

- 彈簧實體同彈力／預壓曲線（徑向浮動≥0.20／軸向行程≥0.15）
- 密封件鍍層／表面粗糙度
- 實測熱變形（FEA 或熱態量測）疊加公差
- 側口邊緣支撐橋優化
- 計量潤滑噴油對竄油門檻嘅扣減（M2 計劃暫未計）
- RFQ／落單（要 Ching 授權）
