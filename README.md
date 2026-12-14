# Quiet Limit

How much extra thickness buys tolerance to manufacturing errors in a passive acoustic absorber?

**Between 7.685 and 7.687 mm, or about 22.1%, for this panel family in the stated model.** The 42.442 mm drawing reaches at least 80% absorption at every frequency from 500 through 1,000 Hz for every allowed combination of dimensional errors. A second design at 43.000 mm clears 81% in the same model.

**Physical performance is open.** No independent print, calibrated spectrum or yield observation is available. A change in the acoustic model predicts two failures of the thinner panel. The 43 mm version is included to test that risk.

[Read the paper](output/pdf/absorber.pdf) · [LaTeX source](output/source/absorber-source.zip) · [Fabrication archive](output/fabrication.zip) · [Proof guide](proof/README.md) · [Bench protocol](lab/PROTOCOL.md) · [Source audit](SOURCES.md)

## Three ways to choose the thickness

| Objective | Excluded through, mm | Feasible, mm | Certified absorption floor | Conditions |
|---|---:|---:|---:|---|
| Nominal | 34.755 | 34.756 | 0.800007 | Center dimensions, 500–1,000 Hz |
| Widened | 37.797 | 37.798 | 0.800005 | Center dimensions, 475–1,050 Hz |
| Robust | 42.441 | 42.442 | 0.800002 | Full dimensional box, 500–1,000 Hz |
| Reserve | — | 43.000 | 0.810032 | Full dimensional box, 500–1,000 Hz |

All values include a 1 mm face and 2 mm nominal back. The excluded endpoints cover continuous design depth. The feasible drawings are the thinnest on a 1 µm drawing grid and within 1 µm of their continuous optima for the first three objectives. These resolutions quantify optimization uncertainty. Physical error, mounting and model uncertainty are separate.

All three optimizations have the same material, footprint and tool limits. Each of four tile positions can use a square grid of 3 to 12 bores per side and a diameter from 300 to 800 µm in steps of 50 µm. The proof excludes thinner candidates even in the enlarged list of 6,438,740 multisets. Applying the same wall clearance rule to all panels leaves 2,331,890 multisets and preserves the witnesses. The independently variable half-widths are 10 µm per bore diameter, 25 µm per bore length, 200 µm per cavity depth and 80 µm per wall inset. These are proposed acceptance specifications awaiting process qualification.

The wider band is exactly right for the ideal common shift A(f) → A(sf), 0.95 ≤ s ≤ 1.05. Under independent errors the widened design can instead reach **72.70% at 620 Hz**. The difference arises because a bore error changes damping and peak height as well as position.

## Which lower bound?

The [Yang wavelength inequality](https://doi.org/10.1039/C7MH00129K) gives a required static compliance length of approximately 13.9833 mm for the original band. A conversion to physical thickness needs a stiffness assumption. The widened nominal spectrum needs approximately 16.1211 mm. If the whole family of dilated spectra shares one compliance ceiling it must be at least 16.9271 mm. These increases of about 15.29% and 21.05% apply to different budgets.

The stronger numerical result above fixes the array geometry, the gas and the acoustic law. The paper also derives a necessary condition from the difference between two allowed spectra. For one pair in the robust design that condition requires more than 15.264360 mm mean compliance length. No single percentage is asserted for arbitrary passive structures.

## Check the downloaded files

From a clean checkout, run this before generating new drawings.

```sh
python3 -B -m scripts.verify --archives-only
```

Expect **16 archived drawings** and **13,280 positions** across the four
designs and four geometry settings. The check reads both released ZIPs
in place. It compares the three manuscript files to the paper sources,
checks all 269 drawing and reference files against the published inventory,
and runs the independent geometry checker on every archived setting.
ZIP compression and timestamps may differ. The member contents must match.

To check a separate download, add `--fabrication path/to/fabrication.zip`
or `--source path/to/absorber-source.zip`. A mismatch exits 2 before
regeneration. Keep the supplied files for comparison with the original
[release](https://github.com/nazeeh111/Quiet-Limit/tree/8f5cb0c36051b7bc9aabca3cd13d56475d0a3115/output).
The public drawings reveal the design groups. This check cannot certify
performance or provide a blinded packet.

## Reproduce from a clean checkout

Use Python 3.10 or later. The numerical checker, prediction generator, mesh tools and release checks use only the standard library. Start in the repository root.

```sh
python3 -B -m scripts.verify --extended
```

This runs regression and failure tests, reproduces the complete thickness proof, checks the controlled-air extension, regenerates and reads back every center panel, compares simulated spectra and sensitivity tables, and audits an isolated mock allocation. Generated material stays under build/ and work/. The mock allocation is never a real study key.

For individual checks run

```sh
python3 -B -m src.cad --detailed
python3 -B -m proof.cad --detailed
python3 -B -m proof.check
python3 -B -m scripts.spread
python3 -B -m scripts.air_guard
python3 -B -m lab.freeze
```

- [Independent checker](proof/check.py) uses outward integer intervals and closes every subinterval. Its optional `--feasibility-only` mode omits thickness exclusion. The full calculation requires no stored spectra or optimizer.
- [Candidate search](src/optimize.py) uses floating point with Bessel power series, selected corner conditions and a 5 Hz ranking grid. An example is `python3 -m src.optimize --case robust --start 39442`. Use `--case nominal --start 31756` and `--case wide --start 34798` for the two controls. Depth arguments are in µm. A proposed candidate needs the independent proof.
- [Recorded proof run](data/certificate.txt) and [evidence inventory](data/README.md) distinguish rigorous enclosures, simulated curves and absent measurements. Rebuild the reference fabrication archive with `make cad`.
- Run `make paper` with pdfLaTeX or Tectonic and its standard bundle. This packs the manuscript and both vector figures and compiles a new extraction. The optional `scripts/figures.py` redraw uses Matplotlib. No author identity has been assigned.

## Before a physical test

Use [the custody protocol](lab/PROTOCOL.md) and preserve [the pretest hashes](data/pretest.sha256). The public CAD archive names the groups. Only the custodian issues role-specific randomized kits to a second operator. The plan includes two independent center builds and three deliberately difficult in-tolerance targets per arm, 20 coupons in total. Count all aborted jobs and failed parts, preserve replacements and log three full remounts. Record every bore and cavity, seal checks, calibration, paired microphone channels and environmental uncertainties.

The primary theorem fixes air properties. A supplemental calculation covers a tighter geometry subset under documented air-property intervals. The measured endpoint uses simultaneous uncertainty at sampled frequencies. No between-bin or production-wide claim follows from a finite set of measurements. [Raw record status](lab/raw/README.md).
