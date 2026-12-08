# 運動學／nc 結論（Okabe vs Wankel）

**狀態**：分析＋假想 motion study（非 CAD）  
**生成**：2026-12-08（Asia/Hong_Kong）  
**腳本**：`kinematics_nc.py` → `kinematics_nc.json`

---

## 結論（一句）

Okabe US4877379、n=3 時，若 principal（輸出）軸以行星角速度 ω 轉動、且每面每轉一轉完成一次 Otto，則**每輸出軸轉約 2 次點火／每轉子**（置信度：**中**）。暫時功率宣稱仍用經典 Wankel 幾何慣例（每軸轉 1 次／轉子，`/60`）作**保守下限**，直至 port CAD 確認。

---

## 對照

| | 經典 2D Wankel | Okabe 球形進動（n=3） |
|---|---|---|
| 速比 | 偏心軸∶轉子 = **3∶1** | ω∶ω' = **1∶(2/3)** → 行星∶自旋 = **3∶2** |
| 工作腔 | 3 | 3（專利 advantages） |
| 假設 Otto／轉子（自旋）轉 | 3 | 3 |
| **點火／輸出軸轉／轉子** | **1** | **2** |
| 雙轉子 180° | 2／軸轉 | **4／軸轉** |

來源：Wankel 慣例見 Wikipedia Wankel engine；Okabe 速比見 [US4877379 claim 1](https://patents.google.com/patent/US4877379)。

---

## 數學

Okabe claim：ω∶ω' = 1∶(1−1/n)。n=3 → ω' = (2/3)ω。

若每自旋轉有 n 次點火：  
`firings_per_principal_rev = n / (ω/ω') = 3 / (3/2) = 2`。

離散 volume proxy（`1−cos(spin)`，spin = (2/3)ωt + 2πk/3）在一轉 principal 內合計 **2** 個腔體積極小值 → 與解析一致。

經典 Wankel proxy：3 轉偏心（=1 轉轉子）合計約 3 個極小值 → 每偏心轉 1 次，對齊文獻。

---

## 功率公式含義

沿用 `power_check`：

- 幾何慣例（Wankel 1 fire／軸轉／轉子）：`P[kW] = BMEP[MPa]·Vd[L]·rpm/60`
- 若 Okabe 2 fire 確認：`P = BMEP·Vd·rpm/30`（等效 nc=0.5）

例：BMEP 1.15 MPa、單腔 0.88 L、10000 rpm → 約 169 kW（1 fire）vs 約 337 kW（2 fire）。  
雙轉子幾何 1.75 L → 約 336 vs 672 kW（概念、未扣密封／熱）。

**建議**：未確認 porting 前，**唔好**把 2× 寫入基線；保留 `power_check` 326–378 kW（nc1）／163–189 kW（nc2）。

---

## GitHub（只讀）

- [DDeGonge/AirWankelEngine](https://github.com/DDeGonge/AirWankelEngine) — 空氣 Wankel 實驗；確認密封難，無 Okabe 時序。
- [ClaytonMain/spherical-trochoids](https://github.com/ClaytonMain/spherical-trochoids) — 球面 trochoid 視覺化；非腔體積／port。
- [PouyanJay/mechanica](https://github.com/PouyanJay/mechanica) — 平面 Wankel 參數運動學。

---

## 剩餘風險

1. 專利未給 shaft-angle 時序表；port 稀疏可令點火／轉降到 1。  
2. 邊個係「輸出」（principal vs 經齒輪改速）要喺實機構鎖定。  
3. Volume proxy ≠ CAD 實體相交體積。  
4. 雙轉子相位未做平衡分析。

**下一步**：CAD motion study（port 開／關 vs ωt）→ 鎖定 firings／rev → 先更新 power_check。
