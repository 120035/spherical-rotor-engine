# Spherical Rotor Engine — M1／M2 設計包

**一句現況（2026-12-08 HKT）**：M1 運動學已鎖定；M2 **設計封口**——corner 意圖 v2 紙面名義洩漏 ≈**19.8 L/min／腔**（過 ≤54 必須過，未到 ≤18 嘅 1% 目標），apex 冷態徑向 **0.22 mm**（熱態名義 +0.0538）。全部洩漏數字係紙面模型，**未冷拖、未實測**。**未授權 RFQ／落單**（Ching：停喺設計封口）。

問題清單（已修 vs 不可解）：[ISSUES.md](ISSUES.md)｜凍結狀態：[STATUS.md](STATUS.md)

Repo：`https://github.com/120035/spherical-rotor-engine`（private）

---

## 關鍵文件（建議閱讀次序）

| 次序 | 檔案 | 內容 |
|---|---|---|
| 1 | [STATUS.md](STATUS.md) | 凍結狀態、鎖定數字、下一步 |
| 2 | [ISSUES.md](ISSUES.md) | 已修殘影、CAD 唔一致、要實驗／授權嘅問題 |
| 3 | [theory_consolidation_m1_m2.md](theory_consolidation_m1_m2.md) | 首機理論收束（運動學、熱間隙、洩漏／FMEP 階量） |
| 4 | [m2_cold_drag_test_plan.md](m2_cold_drag_test_plan.md) | M2 冷拖試驗計劃同門檻 |
| 5 | [theory_corner_intent_v2.md](theory_corner_intent_v2.md) | Corner 意圖幾何 v2＋洩漏預算（名義 19.8） |
| 6 | [m2_prototype_machining_tol.md](m2_prototype_machining_tol.md) | 五件原型加工尺寸／公差（apex 0.22） |
| 7 | [m2_cold_rig_bom.md](m2_cold_rig_bom.md) | 冷態 rig 總裝＋BOM 30 行 |
| 8 | [cad_m1/README.md](cad_m1/README.md) | CadQuery 建模腳本同輸出說明 |

## 關鍵 STEP（CadQuery 輸出，喺 `cad_m1/`）

> **Git 註**：`*.step`／`*.stl` 體積大，**唔入本 repo**。用下面「重跑 CAD」腳本本機再生；之後可用 Git LFS 再補。截圖 `shot_*.png` 可選擇性入庫。


| 檔案 | 內容 | 版本 |
|---|---|---|
| `cad_m1/housing.step` | trochoid 殼 | 19:13 HKT，冷態 0.22 |
| `cad_m1/rotor.step` / `cad_m1/rotor_grooved.step` | 轉子／轉子＋密封槽 | 19:13–19:14 HKT，冷態 0.22 |
| `cad_m1/side_plate_*_sideport.step` | 側板（真側口剪影） | 19:14 HKT |
| `cad_m1/seals/`（`apex_seals`、`side_seals`、`corner_seals`、`seal_pack`） | 密封件，corner 意圖 v2 | 19:14 HKT |
| `cad_m1/assembly_with_seals.step` | 轉子＋密封包 | 19:14 HKT |
| `cad_m1/shaft_rig/` | 偏心軸、軸承、油封、端蓋 | 17:36 HKT |
| `cad_m1/assembly_cold_rig.step` | 冷態 rig 總裝 | **17:41 HKT 舊版**：入面轉子仍係冷態 0.15，未重併（見 ISSUES B1-1） |

已知 CAD 缺口：轉子內孔 ⌀42.1 未打入 `rotor_grooved`；corner 同 apex 實體重疊 ≈13.9 mm³。詳見 [ISSUES.md](ISSUES.md)。

## 目錄結構

```
.
├── README.md / ISSUES.md / STATUS.md      入口、問題清單、凍結狀態
├── spec_v01.md, iteration_v02.md …         早期規格／迭代（歷史）
├── m1_kinematics_seal.*                    M1 運動學、軌跡、容積（CSV）
├── theory_consolidation_m1_m2.*           M1–M2 理論收束
├── m2_cold_drag_test_plan.*               M2 冷拖試驗計劃＋門檻
├── m2_prototype_machining_tol.*           五件原型加工公差
├── m2_cold_rig_bom.*                      冷態 rig BOM
├── theory_seal/  theory_seal_spring_leakage.*    密封彈簧／洩漏模型
├── theory_corner/ theory_corner_leak_paths.*      Corner 交接漏路
├── theory_corner_intent/ theory_corner_intent_v2.* Corner 意圖 v2
└── cad_m1/                                 CadQuery 腳本、STEP／STL、截圖、公差圖
    ├── build_wankel_m1.py  build_sideport_seal.py
    ├── build_seal_bodies.py  build_cold_rig_shaft.py  build_cold_rig_assembly.py
    ├── seals/  shaft_rig/  assembly_cold_rig/  machining/
    └── .venv/                              本機虛擬環境（唔入 repo）
```

根目錄同 `cad_m1/` 入面有幾份同名報告（例如 `cad_m1_report.md`、`m2_cold_rig_bom.md`），係腳本同時寫兩處嘅副本，內容一致。

## 重跑 CAD（可選）

```bash
cd cad_m1
python3 -m venv .venv && .venv/bin/pip install cadquery numpy-stl matplotlib shapely
.venv/bin/python build_wankel_m1.py
.venv/bin/python build_sideport_seal.py
.venv/bin/python build_seal_bodies.py
.venv/bin/python build_cold_rig_shaft.py
.venv/bin/python build_cold_rig_assembly.py
```

Corner 意圖 v2 計算：`python3 theory_corner_intent/intent_calc_v2.py`

## 限制

- 冇 CFD、冇實測；洩漏／FMEP 只係階量。
- 冇詢價信、冇落單；要 Ching 授權先開 RFQ。
- M2 門檻數字唔改。
