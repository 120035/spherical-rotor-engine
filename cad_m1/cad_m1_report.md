# M1 CAD 核對報告

**生成**：2026-12-08（Asia/Hong_Kong）  
**依據**：Ching「咁你裝cad試試m1先」（pt393u）  
**工具**：CadQuery 2.8.0 + OCP 7.9.3（venv `/workspace/spherical-rotor-engine/cad_m1/.venv`）  
**FreeCAD**：apt 無包；未下 AppImage（CadQuery 已可 headless 出 STEP/STL／PNG）  
**約束**：未建 GitHub、未發 X、未改 Notion；未裝 AutoCAD／SolidWorks

---

## 1. 安裝

```text
python3 -m venv /workspace/spherical-rotor-engine/cad_m1/.venv
.venv/bin/pip install cadquery numpy-stl matplotlib
# → cadquery 2.8.0, cadquery-ocp 7.9.3.1.1
```

驗證：`.venv/bin/python -c "import cadquery as cq; print(cq.__version__)"` → `2.8.0`

重跑模型：`cad_m1/.venv/bin/python cad_m1/build_wankel_m1.py`

---

## 2. 假設（明確寫死）

| 假設 | 值 | 說明 |
|---|---|---|
| 殼壁徑向厚度 | 12 mm | trochoid 外法向偏移；非結構優化 |
| 側板厚度 | 10 mm | 兩塊，分居 z=−10 同 z=b |
| 轉子相對包絡徑向間隙 | **0.22 mm**（2026-12-08 修訂，原 0.15） | seal gap 代理；同 json `rotor_clearance_radial_mm` |
| apex 額外削平 | 最多 1.2 mm | tip 附近角度窗 ±2.5° |
| 凹穴形狀 | 每面矩形袋 | 長 70 × 軸向 53.7 × 深 5.34 mm → **20.06 cc**（對齊 M1 CR9） |
| 偏心軸孔 | 轉子 ⌀24、側板 ⌀28 | 純開孔代理 |
| 側口 | 側板上 ⌀10 孔帶 | 排氣極角 220–320°；進氣 330–360°＋0–80°；徑向帶 48–78 mm |

---

## 3. 同 M1 Python 核對

| 量 | CAD／本腳本 | M1 | 差 |
|---|---|---|---|
| Vs（公式 3√3 e R b） | 300.866 cc | 300.866 cc | 0 |
| Vs（包絡面積） | 300.866 cc | 300.866 cc | ≈ −9e−5 cc |
| 理論 Vmin（包絡） | 17.63 cc | 17.55 cc | +0.08 cc（包絡格點較疏） |
| 理論 CR | 18.07 | 18.14 | −0.07 |
| apex 每軸轉弧長 | **161.913 mm** | **161.913 mm** | **0** |
| CR9 凹穴／面 | 20.055 cc | 20.055 cc | 0 |

**一致**：排量、真弧長、凹穴體積目標。  
**小差**：包絡格點（CAD 腳本 3600 bin／1080 shaft）令 Vmin／理論 CR 有約 0.4% 級差異——唔影響 M1 結論。

---

## 4. 側口代理位置

沿用 M1 假設（RENESIS 側進／側排時序 → 殼極角帶）：

| 口 | 側板極角帶（假設） | 徑向帶 | 開孔 |
|---|---|---|---|
| 排氣 | 220°–320° | 48–78 mm | ⌀10 一串 |
| 進氣 | 330°–360° 同 0°–80° | 48–78 mm | ⌀10 一串 |

**唔係**真「轉子側面揭口」剪影；只係 M2 佈局前嘅座標代理。真 motion study／側口 CAD 仍要做。

---

## 5. 匯出檔

目錄：`/workspace/spherical-rotor-engine/cad_m1/`

- STEP：`housing.step`、`rotor.step`、`assembly.step`
- STL：`housing.stl`、`rotor.stl`、`assembly.stl`
- 截圖：`shot_plan.png`、`shot_assembly.png`、`shot_rotor.png`
- 腳本：`build_wankel_m1.py`（可重跑）

---

## 6. 仍然要真 motion study／之後 CAD 嘅位

- apex 密封槽、彈簧、傾斜／跳動
- 側口由轉子側面覆蓋範圍決定嘅真實開孔外形
- 熱變形、公差疊加
- 轉子平行偏移 a（非理想內包絡）
- 凹穴燃燒優化外形（而家係矩形袋代理）

---

## 7. 對 M2

CAD 核對確認設計點幾何同 M1 紙面一致，**可以繼續準備 M2 冷態拖動計劃**；側口仍要用呢個 STEP 做真剪影定版。
