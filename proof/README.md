# What the checker proves

Run `python3 -m proof.check` from the repository root with Python 3.10 or later. It uses only the standard library. It neither calls the optimizer nor consumes response tables. A nonzero exit, unresolved box or timeout means no certificate. The shorter `--feasibility-only` path omits the global thickness proof.

## Domain

All constants here are exact model choices. Adopt positive temporal phasors exp(i omega t), rho = 1.204 kg/m^3, c = 343 m/s, dynamic viscosity 0.0000182 Pa s. At normal incidence the panel has sixteen equal-area 24 mm squares in a 4 by 4 array. Four nominal tile choices form a 2 by 2 motif repeated four times. They can coincide. The tool list for each position is every n by n regular bore grid, n = 3 through 12 inclusive, crossed with diameters 300,350,...,800 micrometres. Independent positions, common continuous nominal depth H from 10 to 60 mm. Fix a 1 mm face, 2 mm nominal back and 0.8 mm wall on each side of a tile. Total design thickness is H + 3 mm. There are 6,438,740 multisets, since tile order has no effect in this local model.

In the robust test, *each hole* has independent diameter error in [-10,10] micrometres and length error in [-25,25] micrometres. Each tile independently has depth error in [-200,200] micrometres and wall error in [-80,80] micrometres. The latter is a per-side inset. Independent non-square walls satisfying the same clear area extremes are covered at the same effective area. Nominal and widened comparisons have zero error and test [500,1000] Hz and [475,1050] Hz respectively. The robust and reserve tests cover [500,1000] Hz. All intervals are closed. No probability distribution. These are proposed acceptance limits pending process qualification.

## Formula

For actual bore diameter d, length t, pitch p = 24 mm, use SI units in the following expressions. Let s = i omega, k = omega/c, a = omega rho d^2/(4 mu), z^2 = i a, sigma = pi n^2 d^2/(4 p^2). Set

    Z = (rho s t I0(z)/I2(z) + 0.85 rho s d + sqrt(mu rho s)) / (rho c sigma)
    U = average_over_holes (1/Z)
    B = cot(k h)/(1 - 2 w/p)^2
    y = 1/(1/U - i B)
    Y = average_over_tiles y
    A = 4 Re(Y)/|1+Y|^2.

I denotes the modified Bessel function and the root has positive real part. h and w are actual clear depth and inset. The n^2 in sigma is necessary with an *average*. This is a stated approximation to hardware. It models oscillatory tube viscosity and a passive edge load, a lossless adiabatic duct cavity, equal face pressure and no mutual coupling, flexure or leaks. There is no uncertainty allowance for these modelling errors.

## Arithmetic and continuous coverage

All interval endpoints are integers divided by 10^20. Products and quotients use integer floor or ceiling, square roots use integer square root. Machin's identity and consecutive alternating partial sums enclose pi. The positive series 2 atanh(2/3) bounds log 5 with a geometric tail. Sines and cosines on [0,1.4] use alternating Taylor bounds at the endpoints needed by monotone cotangent.

For q_j = I_j(z)/(z I_{j-1}(z)), use the canonical product of J_{j-1}, analytic continuation and logarithmic differentiation. With b the positive zeros of J_{j-1},

    q_j = sum_b 2/(b^2+i a) = 1/(2j + i a q_{j+1}).
    I0/I2 = 1 + 8/(i a) + 2 q_3.

Thus Re q_j is nonnegative, Im q_j nonpositive and |q_j| at most q_j(0) = 1/(2j). Start with a rectangle for q_26, then recurse to q_3. Reference identities are [NIST DLMF 10.21.15](https://dlmf.nist.gov/10.21.E15), [10.27](https://dlmf.nist.gov/10.27) and [10.29](https://dlmf.nist.gov/10.29). Rectangle inversion bounds x/(x^2+y^2) in a quadrant by the two far-side endpoints for the minimum and the clipped critical point on the near side for the maximum.

For fixed f the neck impedance is affine in t. Enclose the two t endpoints as curves in d. The zero sum implies |q_3| <= 1/6, |d q'_3| <= 2/6, |d^2 q''_3| <= 10/6 since a is proportional to d^2 and a/|b^2+i a| <= 1. After division by d^2, the corresponding three terms of the second derivative give (6+8+10)/6 = 4. Hence

    |d^2 Z''| <= [20 P + 14 k t + 2(0.85) k d + 6 E]/sigma,
    P = 32 mu t/(rho c d^2), E = sqrt(omega mu/rho)/c.

Use smallest d, largest t and upper frequency on the right after division by sigma. On each diameter subinterval add a box of radius sup|Z''| times squared subinterval length divided by 8 to both chord endpoints. The bound holds for complex functions by projection. Form the convex hull, invert, take the convex enclosure of all parallel averages and invert again. Computations factor out n^2. Add the full vertical segment for -iB and invert once more. Multiplying the final vertex coordinates by n^2 restores the normalization.

For a convex polygon in the open right half-plane every linear projection of its reciprocal is harmonic, so it suffices to enclose the boundary. On each straight subsegment [a,b] the exact interpolation error of 1/z is bounded by |a-b|^2/(4 m^3), where m is a lower bound on the modulus. The code uses the minimum distance to the parent segment rounded down and encloses endpoints outward. The maximum principle needs no interior for a point or segment, which are treated directly.

Average the four replicas of any nominal position inside its enclosing polygon. A Minkowski sum of the four polygons encloses 4Y. For any fixed threshold 0 < alpha <= 1 the set A >= alpha is a closed disk in Y, centered at 2/alpha - 1 with squared radius (2/alpha - 1)^2 - 1. Checking every polygon vertex therefore suffices. Frequency bisection retains both endpoints. A coarse enclosure can only trigger refinement or failure. Integers reported as ppm are rounded down.

## Exclusion

For alpha=0.8, 4Y has to lie within radius sqrt(20) of (6,0). At a legal frequency choose a vector (a,b). For each tool, take the maximum lower projection bound over any subset of legal tile error states. Those maximizers can be realized simultaneously because the four groups admit independent errors. Repeating errors on all replicas and holes of each group is allowed. The sum of the four integer lower projections cannot exceed floor(S (6a+sqrt(20(a^2+b^2)))) with S=10^20. Every projection used for a depth interval encloses all its points.

All six pairs of a feasible quartet must survive every pass. A pair whose sum plus the smallest remaining pair sum exceeds a cap has no completion. For each ordered first pair (i,j), intersect bit sets of possible second pairs (k,l), j <= k <= l, using the sorted sums of each cut. An early stop retains all survivors. For remaining quartets, an interval for one actual error realization entirely outside the disk rejects the entire depth slice. Failed cuts only retain designs. Surviving depth intervals are bisected into closed halves and any unresolved interval fails the proof. No monotonicity of band performance with depth is assumed.

This is a theorem for the listed catalogue. The physical sum rule has a broader domain and a much weaker numerical bound. Neither theorem certifies a particular printed object.
