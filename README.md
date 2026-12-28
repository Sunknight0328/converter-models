# Converter Models

Two small, dimensionless Python examples explore how a controller responds to a disturbance and how a transformer reset interval constrains a switching cycle. They run offline with the Python standard library.

## Background and scope

The original projects included a 22 kW, 150 kHz dual-active-bridge (DAB) simulation in PLECS with cascaded PI control and load and parameter steps to investigate startup instability. A separate project involved assembling and debugging a two-switch forward converter.

This repository contains **new AI-assisted teaching examples**. All parameters and outputs below are synthetic. The examples contain no original PLECS files, assignments, measured data or hardware settings. They do not reproduce the original startup behavior or validate a physical converter.

## Run both examples

Use Python 3.10 or later. No dependencies are required.

```sh
python converters.py
python -m unittest -v
python converters.py --csv trace.csv
```

The optional last command writes 9,001 DAB samples to a new file. It refuses to overwrite an existing file.

## 1. Averaged DAB response

The [simulation](converters.py) uses a normalized phase variable `d` and the single-phase-shift transfer shape `F(d) = 4d(1 − |d|)`. With input voltage fixed, the model uses this shape to set an average current target. A synthetic first-order lag captures delayed current response.

```text
di/dt = (k F(d) − i) / 0.08
dv/dt = i − g v
```

The outer PI loop compares voltage with a unit reference and requests a current. The inner PI loop adjusts phase to follow that request. Both controllers limit their outputs and pause integration when error would push the command further into saturation. The state carries through both disturbances.

| Time interval | Change at start | Minimum voltage | Maximum voltage | Final voltage |
| --- | --- | ---: | ---: | ---: |
| 0–6 | Start from zero | 0.00000 | 1.00614 | 1.00053 |
| 6–12 | Load conductance g rises from 0.30 to 0.55 | 0.92976 | 1.00053 | 0.99939 |
| 12–18 | Transfer gain k falls from 1.00 to 0.80 | 0.99363 | 1.00109 | 1.00002 |

At the load step, current cannot change instantly, so the voltage initially falls. After the gain step, the phase command rises from about 0.165 to 0.220 to supply nearly the same current. Explicit Euler integration uses 500 steps per unit of normalized time. Doubling the resolution changed voltage by at most 0.000183 at matching samples in this run. This numerical check says nothing about switching ripple, soft switching or hardware stability.

## 2. Two-switch forward balance

Assume unit input voltage, ideal devices, continuous inductor current and equal-magnitude forward and reset voltages on the primary. In a unit period, duty `D` leaves a reset fraction `D` and an idle fraction `1 − 2D`. The model rejects a negative idle fraction. With secondary-to-primary turns ratio `n`, inductor volt-second balance gives

```text
D (n − v) + (1 − D) (−v) = 0
v = D n
```

For synthetic values `D = 0.35` and `n = 0.60`, normalized output is **0.21**. Reset occupies 0.35 of the period and 0.30 remains idle. Both volt-second sums are zero within floating-point precision.

[Tests](test_converters.py) check transfer symmetry, saturation, step timing, recovery, time-step refinement, volt-second balance and invalid inputs. The model omits switching transients, losses and magnetizing-current dynamics.
