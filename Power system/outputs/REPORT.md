# Power System Studies Mini-Portfolio

Generated: **2025-12-19 21:49**

## What this project demonstrates
- Building a small power network model
- Running power flow (load flow)
- Running a basic N-1 line outage screening
- Running a 3-phase short-circuit study

## Scenario results

| Scenario   | Converged   |   Min V (p.u.) |   Max Line Loading (%) | Notes                   |
|------------|-------------|----------------|------------------------|-------------------------|
| Base       | True        |       0.970203 |                88.5397 |                         |
| Peak Load  | True        |       0.954776 |               115.191  | Loads scaled by x1.25   |
| High PV    | True        |       0.977046 |                75.6179 | PV set to 2.50 MW total |

## N-1 line outage screening

|   outaged_line | line_name   | converged   |   min_vm_pu |   max_loading_pct |
|----------------|-------------|-------------|-------------|-------------------|
|              0 | L1 MV0-MV1  | True        |    1.01997  |          nan      |
|              1 | L2 MV1-MV2  | True        |    1.01005  |           32.2781 |
|              2 | L3 MV2-MV3  | True        |    0.999069 |           54.5859 |
|              3 | L4 MV3-MV4  | True        |    0.985264 |           70.8809 |

## Short-circuit (3ph, max) results

|   bus |   ikss_ka |   skss_mw |    rk_ohm |   xk_ohm | bus_name        |
|-------|-----------|-----------|-----------|----------|-----------------|
|     0 |  15.7648  | 3003.6    | 0.441465  |  4.41465 | HV Bus (110kV)  |
|     1 |   9.75289 |  337.85   | 0.0730876 |  1.31435 | MV Bus 0 (20kV) |
|     2 |   5.89455 |  204.193  | 0.713088  |  2.07435 | MV Bus 1 (20kV) |
|     3 |   4.48225 |  155.27   | 1.19309   |  2.64435 | MV Bus 2 (20kV) |
|     4 |   3.30834 |  114.604  | 1.89709   |  3.48035 | MV Bus 3 (20kV) |
|     5 |   2.88242 |   99.8498 | 2.28109   |  3.93635 | MV Bus 4 (20kV) |

## Plots
- `bus_voltage_profile.png`
- `line_loading_base.png`
