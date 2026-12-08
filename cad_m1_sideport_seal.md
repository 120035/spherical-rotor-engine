# M1 CAD 加深：真側口剪影＋簡化密封槽（CadQuery）

Ching 喺 M1 CAD 完成後問「下一步」（pt395u）→ 側板上按轉子側面輪廓＋軸角時序剪出進／排側口，轉子加簡化 apex 槽同側密封槽。  
設計點不變：e 11.6 / R 80.9 / b 61.7 mm，K_t ≈ 7，靜態 CR 9（凹穴 20.06 cc）。

## 重跑

```bash
cd /workspace/spherical-rotor-engine/cad_m1
.venv/bin/pip install shapely   # 多邊形布林運算（已裝 2.2）
.venv/bin/python build_sideport_seal.py
```

約 1–2 分鐘。舊 M1 檔（housing／rotor／assembly）冇被覆蓋，新檔另起名。

## 1. 側口（取代 ⌀10 代理孔帶）

**做法**：側口係由轉子**側面**（flank）喺側板上揭開／遮返，唔係 apex 掃殼面。  
對 chamber 0，側口＝側板上**最大**嘅區域，滿足：
- 喺佢嘅時序窗口內，最少有一刻被 chamber 0 揭開；
- 喺窗口外，從來冇被 chamber 0 揭開。

用 shapely 對 chamber-0 多邊形做聯集同差集（軸角步長 1°）。

**時序假設**（沿用 M1，借 RENESIS 13B-MSP 標準輸出側進／側排，未優化；chamber-0 燃燒 TDC＝軸角 90°）：

| 事件 | 絕對軸角 |
|---|---|
| 排氣開 EO | 320° |
| 排氣關 EC | 627° |
| 進氣開 IO | 633° |
| 進氣關 IC | 960° |

**結果**：

| 口 | 位置 | 面積 | 離殼膛最近 | 同另一口重疊 | 同油封掃過帶（轉子半徑 30±1 mm 假設）重疊 |
|---|---|---|---|---|---|
| 排氣 | 底側板（z −10～0） | **1187 mm²** | 0.73 mm | 0 | 0 |
| 進氣 | 頂側板（z b～b+10） | **1588 mm²** | 0.73 mm | 0 | 0 |

**時序核對**（開口面積 > 0.5 mm²，步長 2°）：

| 口 | chamber 0 | chamber 1 | chamber 2 |
|---|---|---|---|
| 排氣 | 320–626° | −40–266°（＝320–360 至 627–360） | 680–986°（＝+360） |
| 進氣 | 634–960° | 274–600°（＝−360） | −86–240°（＝−720） |

- 同目標比：排氣關早約 1°、進氣開遲約 1°（步長 2°＋網格誤差內）。
- 三個 chamber 相隔 360° 軸角經過同一個口，所以**一個排氣口、一個進氣口服務晒三個 chamber**，各自喺自己嘅排氣／進氣衝程用。

**簡化／限制**：
- 用理想內包絡 flank：冇 0.15 mm 轉子間隙、冇 apex 尖端修圓、冇平行偏移 a。
- 口係「時序容許嘅最大區域」，冇圓角、冇 corner seal 支撐橋、冇流量優化。
- 排氣口只喺一塊側板、進氣口只喺另一塊（唔係雙側）。
- 冇歧管／喉管幾何。
- 側密封（內縮 4 mm）掃過排氣口 1112/1187 mm²、進氣口 1497/1588 mm²：側密封滑過側口係正常現象，但過口邊緣嘅交角要喺 M2 檢查。
- 口外緣離殼膛只 0.73 mm → corner seal 支撐要再睇。

## 2. 轉子密封槽（簡化，通用教科書佈局，冇抄任何專利結構）

| 槽 | 數量 | 尺寸（**全部係假設**） | 切除體積 |
|---|---|---|---|
| apex 密封槽 | 3（轉子三角） | 闊 2.0 mm × 深 6.0 mm，沿軸向貫穿成個 b | 1.68 cc |
| 側密封槽 | 兩側面 × 3 段 | 闊 1.0 mm × 深 2.5 mm；中心線＝理想 flank 內縮 4.0 mm；每段兩端離 apex 留 4.0 mm 弧長（corner-seal 位，corner seal 未建模） | 1.94 cc |

轉子實體體積：739.36 → 735.74 cc。

## 3. 同 M1 數字核對

| 量 | 本腳本 | M1 | 差 |
|---|---|---|---|
| Vs（包絡） | 300.8661 cc | 300.8662 cc | −0.00009 cc |
| apex 每軸轉弧長 | 161.913 mm | 161.913 mm | 0 |
| CR9 凹穴／面 | 20.055 cc | 20.055 cc | 0 |

**凹穴有冇被槽切到**：冇。槽切除嘅材料落入三個凹穴方盒嘅體積＝0 mm³。原因：凹穴軸向每邊留 4 mm 邊，側密封槽深 2.5 mm → 軸向仲有 1.5 mm 間隔；apex 槽喺轉子角，唔喺 flank 中間嘅凹穴。

## 4. 檔案

- 腳本：`cad_m1/build_sideport_seal.py`（可重跑；引用 `build_wankel_m1.py`，冇改佢）
- 模型：`cad_m1/rotor_grooved.step/.stl`、`cad_m1/side_plate_exhaust_sideport.step/.stl`、`cad_m1/side_plate_intake_sideport.step/.stl`、`cad_m1/assembly_sideport_seal.step/.stl`
- 截圖：`cad_m1/shot_sideport_plan.png`（側口平面＋事件 flank）、`cad_m1/shot_sideport_opening.png`（開口面積 vs 軸角）、`cad_m1/shot_rotor_grooves.png`（轉子頂面槽＋y=0 剖面）、`cad_m1/shot_sideport_assembly.png`（三個剖面：排氣側板／中面／進氣側板）
- 數據：`cad_m1_sideport_seal.json`（同目錄；另有一份喺 `cad_m1/`），內含側口輪廓座標

## 5. 幾時夠真 M2 CAD（仍欠）

- 真 apex／側／corner 密封件（厚度、彈簧、corner-seal 座）同公差
- 轉子平行偏移 a；凹穴由矩形袋改燃燒優化外形
- 側口邊緣圓角／corner-seal 支撐橋；側密封過口邊緣交角
- 油封、水道／油道、螺栓、軸承、偏心軸、齒輪
- 冷態→熱態熱變形同間隙疊加
- 側口流量／流量係數（CFD 或流量台）

有齊密封件幾何＋公差＋熱間隙，先算真 M2 冷態 rig CAD。
