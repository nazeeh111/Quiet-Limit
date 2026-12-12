# Quiet Limit

How much thickness buys a manufacturing guarantee for an air-filled, rigid-backed absorber?

For the 96 mm square panel family here, the optimum costs **more than 7.685 and less than 7.687 mm** above the nominal optimum. The result holds in the stated linear model at every frequency from 500 through 1,000 Hz and for every allowed geometry. The reference pressure is the normal-incidence plane wave in air. The 42.442 mm candidate has little margin. A 43 mm option clears 81% in the same model.

**No physical specimens or measured spectra are claimed.** The interval is a mathematical optimality gap. It does not account for model discrepancy, leaks or process capability.

| Design objective | Excluded through, mm | Feasible, mm | What is certified |
|---|---:|---:|---|
| Nominal | 34.755 | 34.756 | At least 80% on 500–1,000 Hz at center dimensions |
| Widened | 37.797 | 37.798 | At least 80% on 475–1,050 Hz at center dimensions |
| Independent tolerances | 42.441 | 42.442 | At least 80% on 500–1,000 Hz over the full box |
| Extra margin | — | 43.000 | At least 81% on 500–1,000 Hz over the full box |

These are total design thicknesses including the 1 mm face and 2 mm nominal back. All three optimizations admit the same continuous cavity depths and all 6,438,740 four-position combinations in the [tool catalogue](proof/README.md). Diameter, bore length, cavity depth and wall inset may vary independently by ±10, ±25, ±200 and ±80 micrometres. These are engineering specifications awaiting qualification. Only the two tolerance designs meet the independent-error objective. For example, the widened design can reach 72.70% at 620 Hz.

The broader one-port integral gives a required compliance length of 13.9833 mm (rounded). Translating it to thickness requires a static modulus or an upper bound on compliance. The catalogue premium depends on its geometry and error set.

## Reproduce

Use Python 3.10 or later. There are no required third-party packages. From this directory run

```sh
python3 -m src.cad --detailed
python3 -m proof.cad --detailed
python3 -m proof.check
```

This generates four assemblies in `build/cad/`, reads back their geometry and proves the three thickness brackets. The full checker constructs its own directed integer enclosures. It does not load the optimizer or any response tables. [Proof guide](proof/README.md) · [Design data](data/designs.json) · [Recorded check](data/certificate.txt).

To reproduce the sampled candidate ranking at each feasible depth, run

```sh
python3 -m src.optimize --case nominal --start 31756
python3 -m src.optimize --case wide --start 34798
python3 -m src.optimize --case robust --start 39442
```

The search uses ordinary floating point, a 5 Hz scoring grid and selected corners. Use `--through` and `--step` to scan other depths in micrometres. A sampled success needs the continuous proof. A failed search cannot rule out a design.
