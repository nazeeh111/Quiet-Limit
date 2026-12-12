# Evidence inventory

All CSV files in this directory are simulations. No rows come from a physical experiment. Use the separate [raw-data intake](../lab/raw/README.md) for that status.

- designs.json specifies the four center drawings. Each [n,d] entry is a square n by n grid of holes of diameter d micrometres. Repeat the two by two pattern four times.
- variants.json specifies the four issued geometry choices per design. Center has two intended copies. A sign code perturbs all holes of one tile alike for a challenge. The proof allows individual holes to differ.
- predictions.csv gives computed normalized surface impedance, complex pressure reflection and absorption for every 1 Hz bin and issued target. The last reported decimal is rounded. No smoothing or random errors.
- shape.csv uses a single isolated tile as the sample, before and after a simulated uniform 10 micrometre undersize of its bores. It reports a 1 Hz search over 100–2600 Hz with 56 golden-section iterations and 45 bisections of each half-height crossing. These are approximate peak and width estimates.
- integrals.csv gives only the 500–1000 Hz contribution to the logarithmic wavelength integral divided by 4 pi squared, in mm. These are composite trapezoid estimates. Step refinement is a diagnostic and supplies no rigorous quadrature remainder.
- sensitivity.csv changes the face-edge term, sidewall model or incident-field approximation. It uses a 5 Hz grid and finite cosine expansions. The modes columns are separate truncations. modes32_layers combines side layers and order 32. None of these columns beyond the base model are certified.
- certificate.txt is the deterministic stdout of the full checker. Its integer endpoints are proof outputs. The manufactured stress tests on the nominal and wide controls use nonzero errors outside their respective zero-error specifications.
- pretest.sha256 pins the final pre-fabrication predictions and analysis for later blind allocation. An independently retained copy or signed commit is needed to detect deliberate rewriting.

Regenerate without changing the frozen files using `python3 -m src.predict` and `python3 -m src.stress`. Compare build/prediction with these tables. Decimal rounding at the final digit can vary by math library.

Additional rigorous calculations are in spread.txt and air.txt. The former bounds the logarithmic distance of two spectra using interval enclosures on frequency slabs. The latter proves the two edge extensions for the controlled-air subset in the paper. Reproduce them with `python3 -m scripts.spread` and `python3 -m scripts.air_guard`. The reported extension frequencies are reference-equivalent. Neither file contains environmental measurements.
