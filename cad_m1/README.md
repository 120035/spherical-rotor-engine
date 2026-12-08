# M1 CAD 核對（CadQuery）

Ching「咁你裝cad試試m1先」→ 喺 box 用 **CadQuery**（免費）起架構 A 設計點模型，核對 M1 幾何。

## 安裝

```bash
cd /workspace/spherical-rotor-engine/cad_m1
python3 -m venv .venv
.venv/bin/pip install cadquery numpy-stl matplotlib
```

- CadQuery **2.8.0** + cadquery-ocp **7.9.3**（venv：`cad_m1/.venv`）
- FreeCAD：apt 倉庫冇包；AppImage 可選但未下載（CadQuery 已夠 STEP/STL／截圖）

## 重跑

```bash
.venv/bin/python build_wankel_m1.py
```

## 設計點（鎖定）

| 參數 | 值 |
|---|---|
| e / R / b | 11.6 / 80.9 / 61.7 mm |
| K_t | 6.974 ≈ 7 |
| 殼壁厚（徑向） | 12 mm（假設） |
| 側板厚 | 10 mm（假設） |
| 轉子徑向間隙 | **0.22 mm**（2026-12-08 修訂；熱態 +0.0538；殼／轉子 STEP 已按 0.22 重匯 19:13 HKT） |
| 靜態 CR | 9 → 每面凹穴 20.06 cc |

## 輸出

- `housing.step` / `.stl`、`rotor.step` / `.stl`、`assembly.step` / `.stl`
- `shot_plan.png`、`shot_assembly.png`、`shot_rotor.png`
- 報告：`cad_m1_report.md` / `.json`（同目錄；json 亦複製到上層）

## 同 M1 Python 對照

- Vs ≈ 300.87 cc（一致）
- apex 每軸轉弧長 161.91 mm（一致）
- 側口係代理開孔，唔係真側口剪影

## 加深：真側口剪影＋密封槽

```bash
.venv/bin/pip install shapely
.venv/bin/python build_sideport_seal.py
```

- 側板：按轉子側面輪廓＋RENESIS-like 軸角時序剪出排氣／進氣側口（取代 ⌀10 代理孔帶）
- 轉子：簡化 apex 槽（2.0 × 6.0 mm）＋側密封槽（1.0 × 2.5 mm，內縮 4 mm），尺寸係假設
- 輸出：`rotor_grooved.*`、`side_plate_exhaust_sideport.*`、`side_plate_intake_sideport.*`、`assembly_sideport_seal.*`、`shot_sideport_*.png`、`shot_rotor_grooves.png`
- 報告：`cad_m1_sideport_seal.md` / `.json`

## M2：真密封件本體（apex／側／corner）

```bash
.venv/bin/python build_seal_bodies.py
```

- 引用 `build_wankel_m1.py`＋`build_sideport_seal.py` 槽尺寸；**唔改壞**舊腳本行為
- 輸出目錄：`cad_m1/seals/`（`apex_seals`／`side_seals`／`corner_seals`／`seal_pack` STEP+STL）
- 可選裝配：`cad_m1/assembly_with_seals.step/.stl`（`rotor_grooved`＋密封包）
- 截圖：`shot_seal_apex_section.png`、`shot_seal_corner_closeup.png`、`shot_seal_exploded.png`
- 報告：`cad_m1_seal_bodies.md`／`.json`（同目錄；亦複製到上層）
- 全部密封尺寸同間隙係**假設／待校準**；材料暫定鑄鐵密封＋鋁轉子

## M2：冷態 rig 軸系（偏心軸／軸承／油封／端蓋）

```bash
.venv/bin/python build_cold_rig_shaft.py
```

- 偏心軸 e=設計點；主軸承×2、偏心軸承、油封×2、端蓋×2（尺寸全假設）
- 轉子孔參數化升級以配合偏心軸承（**唔改** Vs／CR9）
- 輸出目錄：`cad_m1/shaft_rig/`；截圖 `shot_shaft_*.png`
- 報告：`cad_m1_cold_rig_shaft.md`／`.json`（同目錄＋上層）
- **唔改** M2 試驗門檻數字

## M2：冷態 rig 總裝配＋落料／BOM（油／水道簡化）

```bash
.venv/bin/python build_cold_rig_assembly.py
```

- 合併現有殼／側板／轉子／密封／軸系；油道＋水道以**示意實體**輸出（唔抄專利）
- 輸出：`assembly_cold_rig/`（`assembly_cold_rig.step/.stl`、油／水道示意）、`shot_cold_rig_*.png`
- 落料：`m2_cold_rig_bom.md`／`.json`／`.csv`（本目錄＋上層）
- 輸出鍵槽已按鎖定補上（尺寸假設）；**唔改** M2 試驗門檻


## M2：原型加工圖／公差包

- 報告：`m2_prototype_machining_tol.md`／`.json`（本目錄＋上層）
- 冷態 apex 徑向 **0.22 mm**（原 0.15）；熱態名義 **+0.0538 mm**
- 五件 CNC 詢價尺寸／公差；**未授權落單**
- `CLEARANCE_RADIAL_MM = 0.22`；housing／rotor／rotor_grooved／密封 STEP **已重匯**（19:13–19:14 HKT）。冷態 rig 總裝 `assembly_cold_rig.step` 未重併（轉子仍 0.15），見上層 `ISSUES.md`。
