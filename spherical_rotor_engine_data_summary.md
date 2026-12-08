# Spherical Rotor Engine (3D Wankel Evolution) - Complete Data Summary

**Purpose**: Structured summary of all geometric, performance, material, and design data from the 2D-to-3D spherical precessing rotary engine concept. Optimized for AI/agent parsing and further iteration.

## 1. Core Concept
- Evolution of classic 2D Wankel (epitrochoid) rotary engine into 3D spherical-path mechanism.
- Triangular (n=3) conical/pyramidal rotor with apex at sphere center, precessing along spherical peritrochoid locus.
- Goal: Higher volumetric efficiency, power density, and kinetic energy conversion via 3D geometry.
- Closest prior art: US4877379A (spherical precessing rotary).

## 2. Key Geometric Parameters (Baseline for Modeling)

| Parameter | Symbol | Value | Unit | Notes |
|-----------|--------|-------|------|-------|
| Number of tips | n | 3 | - | Special triangular rotor |
| Generating angle | R | 90 | ° | Spherical equivalent of 2D generating radius |
| Leaning/inclination angle | θ | 14 | ° | Optimized from 12–18° range (higher = larger Vs, higher stress) |
| Angular velocity ratio | ω : ω' | 3:2 | - | n:(n-1) for closed curve |
| Sphere radius | r | 120 | mm | Baseline size (scalable) |
| Effective working volume fraction | - | 0.60–0.65 | - | Of full sphere |
| Stroke volume ratio | Vs / V_working | ~0.20–0.26 | - | Depends on θ (18° → ~26%) |

**Parametric locus reference** (unit sphere, scale by r):
- Generating radius parameter ρ = sin(R)
- Eccentricity-like ε = sin(θ) * cos(R)
- Precession kinematics produce closed spherical peritrochoid for tip path.

## 3. Performance Estimates (Iterated with CMC + Advanced Cooling)

**Baseline (r=120 mm, θ=14°, dual-rotor configuration)**:
- Single rotor stroke volume Vs ≈ 0.86–0.90 L
- Total displacement (dual rotor) ≈ 1.7–1.8 L
- Maximum speed (CMC-enabled) ≈ 10,000–10,500 rpm
- BMEP ≈ 1.15–1.2 MPa
- Estimated power (dual) ≈ 360–420 kW
- Estimated engine mass ≈ 45–55 kg
- Power density (mass) ≈ 7–9 kW/kg
- Power density (volume) ≈ 210–260 kW/L

**Comparison targets**:
- Czinger 21C V8: ~245 kW/L (330 hp/L)
- High-end F1-derived concepts: >300 kW/L (simulation)

## 4. CMC Seal Material Data

**Recommended**: SiC/SiC or fiber-reinforced Si₃N₄ (SiC whisker / carbon fiber)

| Property | Room Temp | High Temp (1200–1400°C) | Notes |
|----------|-----------|-------------------------|-------|
| Flexural strength | 700–1000 MPa | 70–90% retention | Fiber-reinforced higher |
| Tensile strength | 200–350 MPa | 180–300 MPa | Design limit direction |
| Fracture toughness | 5.5–8.5 MPa·m¹/² | Slightly reduced | Fiber bridging |
| Compressive strength | >2500–3000 MPa | Stable | Primary loading mode for seals |
| Max use temp (air) | - | 1200–1400°C | Inert higher |
| Creep rate | - | 10⁻⁸–10⁻⁶ s⁻¹ @ 100–150 MPa | Better than Ni superalloys |

**Design allowable**: ≤200–300 MPa tensile (safety factor 2–3).  
Advantages: Low mass → less tip chatter; dimensional stability; high-temp capability.

## 5. Cooling Methods Explored

- **SPARCS** (Self-Pressurizing Air Rotor Cooling System): Airflow through rotor (proven on AIE engines).
- Enhanced fins / heat pipes on housing.
- Thermal barrier coatings (TBC, e.g., YSZ) on combustion surfaces: reduce heat loss 20–30%.
- Optimized liquid cooling jackets (additive manufacturing for complex channels).
- Hybrid: Oil-cooled rotor + air/liquid-cooled housing.
- Spherical geometry benefit: Higher surface-to-volume ratio, shorter heat paths.

## 6. Combustion Chamber Considerations

- Shape: Spherical-triangular volumes (more compact than 2D elongated chambers).
- Benefits: Shorter flame path, stronger turbulence from precession motion.
- Recommendations:
  - Dual spark plugs or jet/laser ignition, symmetrically placed.
  - Rotor-face recesses / pockets for flame guidance.
  - Compression ratio target: 8–11.
- Challenges: Wall quenching, hotspot control (mitigated by TBC + CMC).

## 7. Reference 2D Wankel Data (Mazda 13B-class)

- Generating radius R ≈ 105 mm
- Eccentricity e ≈ 15 mm (e/R ≈ 0.14)
- Rotor width b = 80 mm
- Single-chamber displacement ≈ 654 cm³
- Typical materials: Al housing + coatings, cast iron / ceramic tip seals
- Speed limit (conventional seals): ~7000–9000 rpm

## 8. Design Constraints & Optimization Notes

- Material strength (seals, housing) remains primary limit, not pure geometry.
- θ ≤ 15° recommended with current CMC to control centrifugal loads.
- Dual-rotor 180° phase offset for balance.
- Output via eccentric disc or spherical spline converting precession to pure rotation.
- Next steps for modeling: Parametric tip locus → surface generation → rotor as cone + spherical base → ports, seals, cooling channels.

## 9. File Metadata
- Generated: 2026-12-08
- Source: Iterative design discussion (2D Wankel → 3D spherical precessing rotary)
- Status: Conceptual / estimation stage; ready for CAD parametric modeling or FEA
- Scalable: All linear dimensions scale with r; volumes with r³

**End of Summary**
