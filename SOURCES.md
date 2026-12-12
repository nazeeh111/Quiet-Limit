# Literature and assumptions

This audit distinguishes what each source can establish from what must be checked for this panel. The bibliography in the manuscript contains the publication details. The numerical calculations use the equations stated in the manuscript and input files. No published curve has been silently substituted for a new measurement.

## Compliance, analyticity and thermal behavior

| Source and evidence | Consequence for this study |
|---|---|
| [Yang, Chen, Fu and Sheng, 2017](https://doi.org/10.1039/C7MH00129K) and the [authors’ manuscript](https://arxiv.org/pdf/1609.09561) | The acoustic inequality uses the log of power reflectance, wavelength in air and a static modulus. The 2017 journal abstract reports a 10.86 cm sample and a 10.36 cm inferred minimum. The earlier manuscript describes a different 12 cm and 11.5 cm comparison. They cannot be mixed. The paper here gives a new proof in the half-plane, a solvable oscillator check and the requested band calculation. No original full-resolution spectrum for re-integrating the historical 10.36 cm example was found. |
| [Norris, 2018](https://doi.org/10.1121/1.5058681) | Rigid-backed slab loss is part of a wider family of integral identities. The one-port proof retains the inequality when zeros or delay consume part of the budget. Causality alone supplies no numerical static stiffness. |
| [Ge, Wang, Wang and Li, 2025](https://pubmed.ncbi.nlm.nih.gov/40577768/) | Temperature and velocity gradients at interfaces affect the relation between depth and compressibility. An adiabatic air-filled estimate cannot be imposed on every thermally equilibrated specimen. A static limit and a finite-frequency loss law answer different questions. |
| [Zhang et al., 2026](https://www.nature.com/articles/s44384-026-00053-w) | The relevant budget is compliance of the entire system. The claimed isothermal gain corresponds to a changed constitutive response. In particular, a rigid backing does not exclude internal compliant elements. |
| [Qu et al., 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12663319/) | A generalized treatment discusses duality, effective compressibility and density, including two-port systems. A one-port target cannot use transmission as dissipation or borrow an extra incident channel. |

## Model choice and risk of transfer

| Source and evidence | Design implication |
|---|---|
| [Cobo, 2021, equations 8–14](https://doi.org/10.3390/acoustics3040042) | Use the circular aperture law, isolated-hole mass correction and a comparison with a real edge resistance. The certified model adds the matching imaginary part of a positive-real square-root load. This is an explicit model choice. It materially changes the simulated robust-low result. |
| [Brandão and Schnitzer, 2020](https://doi.org/10.1016/j.wavemoti.2020.102583) | Small-neck asymptotics show why dissipation and cavity geometry require careful treatment. A first-order sidewall sensitivity is only a diagnostic. No bound on three-dimensional thermoviscous or radiation error follows. |
| [Červenka and Bednařík, 2025](https://doi.org/10.1016/j.wavemoti.2025.103509) | Evanescent coupling can matter for a finite array in a duct. The separate projected cosine calculation holds velocity constant per tile and repeats the calculation at three truncations. Its shifts compete with the robust margin. This does not validate the original circuit experimentally. |
| [Sakagami et al., 2020](https://doi.org/10.3390/acoustics2030032) | Their printed specimens show size, thickness and shape departures. The simulated 10 µm shortfall here is a chosen perturbation at fixed hole count. It is not their measured tolerance distribution. The test kit requires through-bore metrology. |
| [NIST DLMF, Bessel products](https://dlmf.nist.gov/10.21.E15), [continuation](https://dlmf.nist.gov/10.27) and [recurrences](https://dlmf.nist.gov/10.29) | The integer checker encloses a continued fraction using the product expansion. The floating predictor instead uses a direct complex Bessel series. |

## Uncertainty, optimization and measurement

| Source and evidence | Quantifier or endpoint |
|---|---|
| [Zhang and Zhao, 2025](https://doi.org/10.1016/j.ijmecsci.2025.109929) | The published work describes random factors for a slit and coiled-cavity system with a porous component. A modified moment method is checked against Monte Carlo and experiments. Predicting response statistics does not exclude a narrow worst-case dip. No distribution or yield is inferred for these cups. |
| [Zhang and Zhao, article 113633](https://doi.org/10.1016/j.ast.2026.113633) | The publisher lists the correction study for January 2027. Prediction accuracy for moments or standard deviations is distinct from a deterministic minimum over a continuum. No result here depends on its performance figures. |
| [Zhen et al., 2022](https://zdxb.nuaa.edu.cn/zdgcxb/article/abstract/202201025?st=article_issue) | The English abstract describes random thickness, interval speed and kinematic viscosity, and genetic optimization of bandwidth under a quality constraint. In this study frequency endpoints are fixed. A point failure at any admissible error is decisive. |
| [He et al., 2025](https://doi.org/10.1016/j.apacoust.2025.110951) | Their robust design and experiment concern underwater media and a band mean. A band mean permits excursions below the threshold. The geometry and impedance differ from the air problem. |
| [Caiazzo et al., 2026](https://doi.org/10.1016/j.jsv.2026.120003) and [ISO 10534-2:2023](https://www.iso.org/standard/81294.html) | Variability of specimen preparation motivates independent remounts and explicit edge records. Use a qualified two-microphone apparatus. The blind assignment, uncertainty targets and QC thresholds in this package are study choices. No conformity assessment has been performed. |

Publication metadata, available publisher text, author manuscripts and abstracts support these scope comparisons. Some publisher pages exposed only abstracts or previews. This audit does not claim replication of the other studies' experiments or optimizers.
