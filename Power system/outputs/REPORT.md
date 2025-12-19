# Power System Studies Mini-Portfolio

Generated: **2025-12-19 18:53**

## What this project demonstrates
- Building a small power network model
- Running power flow (load flow)
- Running a basic N-1 line outage screening
- Running a 3-phase short-circuit study (IEC 60909 method in pandapower)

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

| error                                                         |
|---------------------------------------------------------------|
| sn_mva needs to be specified for all sgens in net.sgen.sn_mva |

## Plots
- `bus_voltage_profile.png`
- `line_loading_base.png`
