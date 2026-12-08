# 新世代旋轉／容積引擎 · 第一性迭代 v0.2

**狀態**：概念估算（conceptual_estimation）——非已驗證產品。  
**生成**：2026-12-08（Asia/Hong_Kong）  
**約束**：幾何**唔鎖死球體**；球形進動只係候選之一。  
**相關**：`power_check.*`、`spherical_rotor_engine_data.*`、功率對比 Page `53a8d804-9f62-4baa-9d59-57360bbb3cd9`

結構化數據：`iteration_v02.json`

---

## 0. 立場

目標係**新世代旋轉／正排量（positive-displacement）引擎**：用物理約束揀形態，唔用「必須係球」鎖死。先前球形轉子（Okabe 類 3D Wankel 演進）係起點同差異化選項，但必須同 LiquidPiston X、現代 SPARCS-Wankel、進動盤、Quasiturbine、Hüttlin／Wolfhart 球體方案等並列評分。

---

## 1. 第一性原則拆解（假設 → 可測指標）

| 軸 | 關鍵假設 | 可測指標 |
|---|---|---|
| 熱力學／壓縮比 | 功 ∝ BMEP × 排量率；長薄燃燒室不利效率 | CR、BMEP、指示熱效率、SFC |
| 密封泄漏 | 泄漏與間隙、ΔP、密封長度、滑動速度相關；移動 tip seal 係經典痛點 | blow-by、tip 負荷、每循環滑動距離、機油消耗 |
| 熱管理 | 轉子散熱係瓶頸；用進氣冷卻轉子會損容積效率／爆震裕度 | 轉子表面溫、housing 熱弧 ΔT、熱分流 |
| 摩擦與慣性 | 密封摩擦 ∝ 正壓力×μ×速度×長度；3D 進動有陀螺／軸承負荷 ∝ ω²、θ | FMEP、軸承負荷、寄生功率 |
| 平衡與輸出轉換 | 必須把容積變化變成固定軸純旋轉；進動→軸多一級損失 | 每軸轉點火次數、nc、不平衡力偶、PTO 效率 |
| 製造可行性 | 2D trochoid 遠易過球面 peritrochoid | 零件數、關鍵面數、公差、TRL |
| 排放／燃油 | 未燃 HC＋燒油係轉子老問題；重油 CI 係差異化 | HC/NOx/PM、多燃料集合（資料不足則標 open） |

**角速度比（未解決關鍵）**  
- 經典 Wankel：偏心軸∶轉子 ≈ **3∶1**  
- Okabe US4877379：ω∶ω' = **1∶(1−1/n)**；n=3 → **1∶(2/3)**（即檔內 3∶2 寫法）  
兩者唔可互換；未用 motion study 鎖定前，功率宣稱一律標「定義未定」。

---

## 2. 形態地圖（候選，非唯一）

1. **球形進動錐／角錐轉子（Okabe）** — US4877379A；TRL 1–2；差異化高、製造／PTO 難  
2. **經典 2D Wankel** — Mazda／AIE；TRL 高；冷卻／陶瓷 tip 可借  
3. **LiquidPiston X（倒置 Wankel）** — 固定燃燒室＋固定 apex seal；HEHC；XTS-210 alpha；TRL ~4–6  
4. **Nutating disk** — 文獻／NASA 脈絡；密封難  
5. **Quasiturbine** — 鉸接四邊轉子；獨立驗證有限  
6. **Hüttlin／Wolfhart 等球體方案** — 證明「球」≠一種機構  
7. **環面／軸向混合** — 僅當密封＋可造性評分勝出先深入

---

## 3. 外部研究要點（有 URL）

- Okabe 球形進動：https://patents.google.com/patent/US4877379  
- LiquidPiston 原理：https://liquidpiston.com/how-it-works  
- XTS-210 brochure（19.3 kW @6500、210 cc、21.2 kg）：https://uploads-ssl.webflow.com/5f6086e9bbbabd41a20f2984/642709b419bb7aa6e960c736_LPI%20%20Brocher%2020230303.pdf  
- LiquidPiston SEC Reg A（TRL 敘述）：https://www.sec.gov/Archives/edgar/data/1446275/000168316826000460/liquidpiston_1k.htm  
- AIE SPARCS：https://www.aieuk.com/sparcs/  
- SiC side plate：https://patents.google.com/patent/US11613995  
- CMC core side plate：https://patents.google.com/patent/US12104550  
- Czinger 密度標竿：https://www.czinger.com/specs  

---

## 4. GitHub（只研究；**未**建／推任何 repo）

公開搜尋可見（借鑑，唔 fork／改除非之後叫）：

| Repo | 星數（搜尋時） | 借鑑 |
|---|---|---|
| https://github.com/PouyanJay/mechanica | ~7 | 瀏覽器參數化 Wankel／多引擎運動學 |
| https://github.com/chris-greening/spyrograph | ~31 | epitrochoid 數學可視化 |
| https://github.com/ClaytonMain/spherical-trochoids | ~2 | 球面 trochoid 視覺化 |
| https://github.com/octronic-uk/rotary-tools | ~2 | Wankel 設計過程工具 |
| https://github.com/arpieb/Wankel-SW92 | ~2 | SW92 SolidWorks（archived） |
| https://github.com/DDeGonge/AirWankelEngine | ~10 | 實驗空氣 Wankel |

### 應唔應放上 GitHub？

**而家唔建議公開。**  
- GitHub **可以私人**（private repo），唔係「一定公開」。  
- 概念仍係 TRL 1–2；公開容易損害專利新穎性，又冇驗證硬件。  
- 若之後要版本管理：建議 **先私人**；只公開通用運動學／power_check 工具，新型密封／冷卻／CAD 留私。  
- 等 Lumi／Ching 確認先建 repo——本次**沒有**建立或推送任何倉庫。

---

## 5. 差異化（「參加」＝釐清相對先驗藝術）

| 家族 | 幾何 | 密封 | 冷卻 | 功率密度敘事 | TRL |
|---|---|---|---|---|---|
| 我哋先前球形概念 | 3D 球面 peritrochoid | 移動 tip（CMC 提案） | SPARCS 類＋TBC 提案 | 檔內 210–260 kW/L 幾何偏高；可信等效約 90–124 | 1–2 |
| RENESIS | 2D | 移動 tip | 水套等 | ~141 geom / ~70 equiv kW/L | 9 |
| AIE＋SPARCS | 2D 航空 | 陶瓷 tip | SPARCS | UAV 級 | 6–7 |
| LiquidPiston XTS-210 | 倒置 X | **固定** apex | 液冷 2-stroke SC | ~92 kW/L；19.3 kW／21.2 kg | ~6 |
| Czinger V8 | 活塞 | 環 | 液冷 | ~245 kW/L | 產品 |

我哋若要「新世代」，必須喺 **密封路徑長度或固定化、熱路徑、可造性、循環（HEHC 類）** 至少贏一項，而唔係只改球面造型。

---

## 6. 可信參數範圍（沿用 power_check）

若暫時保留雙轉子球形幾何排量 1.7–1.8 L、BMEP 1.15–1.2 MPa、10000–10500 rpm：

- **nc=1（幾何轉子慣例）**：約 **326–378 kW**  
- **nc=2（等效／四衝程慣例）**：約 **163–189 kW**  
- 檔內 **360–420 kW** 比 nc=1 仍高約 10%；**唔再作基線**  
- 等效 kW/L 約 **90–111**（公式）；同主流 2 L 渦輪同級敘事，遠低過 Czinger／AMG ONE 嘅活塞 kW/L  
- 建議近端硬件目標：**15–40 kW UAV／混合發電**，先驗證循環與密封，再按 r³ 放大

---

## 7. v0.2 優先改動（8 項）

1. **鎖定點火次數／nc／角速度定義** — 先消 2× 歧義  
2. **形態評分表，唔鎖球** — 並行草模 top-2，寫死淘汰準則  
3. **偏向固定或短路徑密封** — 學 LiquidPiston 攻擊 tip 磨損根因  
4. **冷卻：SPARCS 類封閉轉子冷卻＋TBC；避免進氣冷卻轉子**  
5. **物料：SiC／CMC 跑合面＋密封；用設計許用應力唔用宣傳峰值**  
6. **簡化 PTO** — 能用純旋轉偏心就唔優先進動轉換  
7. **燃燒：緊湊／最好固定室＋雙點火；SI UAV 或重油路徑二選一**  
8. **首機對準 15–40 kW** — 只公開 power_check 可信帶

每項詳細 why／收益／風險／下一步見 `iteration_v02.json` → `iterations`。

---

## 8. 仍然卡住

1. 球形方案每軸轉點火次數與 nc  
2. 誠實評分後球形是否仍勝倒置 X／SPARCS-Wankel  
3. 若採固定密封或 SPARCS 類冷卻，對 LiquidPiston／AIE 嘅 FTO  
4. 45–55 kg 無 BOM  
5. 排放／SFC 無可信模型  

---

**End of v0.2**
