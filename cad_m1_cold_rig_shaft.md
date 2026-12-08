# M2 冷態 rig 軸系 CAD（CadQuery）

**生成**：2026-12-08 17:36 HKT（Asia/Hong_Kong）  
**依據**：Ching「go」→ 偏心軸／主軸承／油封／端蓋＋公差熱間隙疊加  
**架構**：A 經典 2D Wankel（通用教科書軸系；**唔抄**專利）  
**狀態**：全部尺寸**假設／待校準**；**唔改** M2 試驗門檻數字。

## 一句結論

已起偏心軸（e=11.6 mm，主軸頸 ⌀20.0，偏心頸 ⌀30.0）、主軸承×2（20.0/42.0/12.0）、偏心軸承（30.0/42.0/20.0）、油封×2、端蓋×2；轉子孔由代理 ⌀24.0 **參數化升級** ⌀42.1（只改內孔，**唔動** Vs／CR9）。冷態三關鍵間隙：軸–轉子徑向 0.05 mm、apex 徑向 **0.22 mm**（修訂）、側隙／邊 0.12 mm。熱態疊加：apex 徑向名義 **+0.0538 mm**（≥0.05；原 −0.016 已收斂）；軸–轉子熱態仍鬆 ≈ 0.093 mm（Al 孔脹得快）。M2 門檻唔改。apex 冷態 0.22 數值已寫入本報告；`shaft_rig/` 軸系件（軸、軸承、油封、端蓋）同 apex 徑向間隙無關。冷態 rig 總裝 `cad_m1/assembly_cold_rig.step`（17:41 HKT）未重併，入面轉子仍係舊冷態 0.15（見 `ISSUES.md`）。

## 重跑

```bash
cd /workspace/spherical-rotor-engine/cad_m1
.venv/bin/python build_cold_rig_shaft.py
```

## 設計點（鎖定）

| 參數 | 值 |
|---|---|
| e / R / b | 11.6 / 80.9 / 61.7 mm |
| CR | 9（凹穴唔改） |
| 材料軸 | 鋼（假設） |
| 材料轉子 | 鋁（假設） |
| 熱機殼溫欄 | 105°C |
| 冷拖油／液 | 40±5 / 30±5 °C |

## 偏心軸

| 項 | 值（假設） |
|---|---|
| 偏心距 e mm | 11.6 |
| 主軸頸 ⌀ mm | 20.0 |
| 偏心頸 ⌀ mm | 30.0 |
| 曲頰 ⌀ mm | 38.0 |
| 驅動 stub z0 mm | -62.0 |
| 偏心頸 z0 mm | 19.85 |
| 偏心頸 z1 mm | 41.85 |
| 輸出 stub z0 mm | 96.7 |
| 輸出 stub z1 mm | 121.7 |
| 輸出端 | 鍵槽／法蘭待 Ching 選（暫圓柱 stub） |
| 材料 | steel_assumed |

## 主軸承

| 項 | 值（假設） |
|---|---|
| 件數 | 2 |
| 形式 | deep_groove_ball_assumed_like_6004 |
| ID / OD / 寬 mm | 20.0 / 42.0 / 12.0 |
| 座 | end_cover_bearing_bore |
| 註 | 待 Ching 選：深溝球 vs 滾針；此為假設外形 |

## 偏心軸承＋轉子孔

| 項 | 值（假設） |
|---|---|
| 形式 | needle_or_ball_assumed |
| ID / OD / 寬 mm | 30.0 / 42.0 / 20.0 |
| 舊轉子代理孔 ⌀ mm | 24.0 |
| 升級轉子孔 ⌀ mm | 42.1 |
| 冷態徑向間隙（孔–軸承外徑）mm | 0.05 |
| Vs／CR9 | **唔變**（只改內孔） |

## 油封

| 項 | 值（假設） |
|---|---|
| 件數 | 2 |
| 軸徑／座孔／寬 mm | 20.0 / 35.0 / 7.0 |
| 形式 | radial_lip_simplified_ring |

## 端蓋

| 項 | 值（假設） |
|---|---|
| 外徑 mm | 90.0 |
| 厚 mm | 14.0 |
| 軸承座 ⌀ mm | 42.0 |
| 油封座 ⌀ mm | 35.0 |
| 螺栓 PCD mm | 70.0 |
| 螺栓數 | 6 |
| 定位銷 ⌀ mm | 5.0 |
| 定位銷數 | 2 |

## 公差＋熱間隙疊加

| 項目 | 冷態 mm | 熱機假設（殼 105°C）mm | 註 |
|---|---|---|---|
| shaft_rotor_radial_gap_bearingOD_to_bore | 0.05 | 0.0928 | 偏心軸承外徑↔轉子孔；過緊→摩擦／過鬆→偏心跳動 |
| apex_radial_rotor_to_housing | **0.22** | **+0.0538** | 修訂；熱態正間隙 |
| side_clearance_rotor_face_to_plate_each | 0.12 | 0.0566 | 側隙；影響側密封突出同竄油 |
| axial_end_float_rotor_vs_shaft_retainers | 0.2 | 0.0425 | 軸向端隙總和假設 |
| main_journal_to_bearing_ID_radial | 0.01 | 0.0112 | 主軸頸配合（過渡／輕壓入待定） |

**最惡疊加 vs M2**：熱態 apex 名義 +0.0538 mm（冷態 0.22）；軸–轉子熱態仍鬆 ≈ 0.093 mm。M2 洩漏／FMEP／竄油門檻**唔改**。


## 檔案

- `eccentric_shaft`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/eccentric_shaft.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/eccentric_shaft.stl'}`
- `main_bearing_exh`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/main_bearing_exh.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/main_bearing_exh.stl'}`
- `main_bearing_int`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/main_bearing_int.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/main_bearing_int.stl'}`
- `ecc_bearing`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/ecc_bearing.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/ecc_bearing.stl'}`
- `oil_seal_exh`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/oil_seal_exh.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/oil_seal_exh.stl'}`
- `oil_seal_int`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/oil_seal_int.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/oil_seal_int.stl'}`
- `end_cover_exh`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/end_cover_exh.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/end_cover_exh.stl'}`
- `end_cover_int`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/end_cover_int.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/end_cover_int.stl'}`
- `rotor_bore_proxy`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/rotor_bore_proxy.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/rotor_bore_proxy.stl'}`
- `assembly_shaft_train`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/assembly_shaft_train.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/shaft_rig/assembly_shaft_train.stl'}`
- `assembly_shaft_train_root`: `{'step': '/workspace/spherical-rotor-engine/cad_m1/assembly_shaft_train.step', 'stl': '/workspace/spherical-rotor-engine/cad_m1/assembly_shaft_train.stl'}`
- `screenshots`: `{'section_xz': '/workspace/spherical-rotor-engine/cad_m1/shot_shaft_section_xz.png', 'plan_xy': '/workspace/spherical-rotor-engine/cad_m1/shot_shaft_plan_xy.png', 'exploded_z': '/workspace/spherical-rotor-engine/cad_m1/shot_shaft_exploded_z.png'}`

## 仲欠

- 正時齒輪／固定齒輪（stationary gear）實體
- 機油泵同軸驅／獨立泵接口
- 真實軸承型號（ISO／廠商 PN）同壽命計算
- 輸出端鍵槽或法蘭具體規格
- 扭矩傳感器／聯軸器適配段
- 感測器凸台（軸承溫、殼溫）
- 把升級轉子孔打回 rotor_grooved 實體（而家係 proxy 環）

## 待 Ching（最多 2）

- 轉子鋁牌號：**6061-T6** vs **7075-T6**（暫 6061；α 同用 23×10⁻⁶/K）
- 殼材料：**鑄鐵** vs **鋁＋鐵襯**（暫鑄鐵／鐵襯；α_CI=11）
