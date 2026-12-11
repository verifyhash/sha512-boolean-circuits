# SHA-512 Boolean Circuits: 289,811 Gates (57,566 ANDs) and AND-Depth 685

Verified straight-line Boolean circuits strictly over the 2-input gate basis `{AND, XOR, XNOR}` (**zero `NOT` gates, zero dead gates**) implementing the **FIPS 180-4 SHA-512 compression function** for both:

1. **`SHA512-IV512+Input1024`** (1,536 inputs: 512-bit chaining IV + 1,024-bit block → 512-bit state; exact functional specification of Bristol Fashion `sha512.txt`)
2. **`SHA512-Input1024`** (1,024-bit message block with fixed FIPS 180-4 IV → 512-bit state)

## Headline Results & Literature Comparison

| Circuit / Source | Total Gates | AND | XOR | XNOR | NOT | Gate Depth | AND-Depth | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Bristol Fashion (`sha512.txt`, 1,536-in)** | **349,617** | **57,947** | 286,724 | 0 | 4,946 | — | **3,303** | Smart et al. MPC-Circuits baseline |
| **`sha512_iv512_input1024_min_gate`** *(this release)* | **289,811** | **57,566** | 205,665 | 26,580 | **0** | **10,522** | **3,303** | Smallest 1,536-in gate & AND count in this release (-59,806g, -381A, -4,946 INV vs Bristol Fashion) |
| **`sha512_iv512_input1024_strict_dom`** *(this release)* | **290,341** | **57,971** | 205,673 | 26,697 | **0** | **10,444** | **3,286** | Depth-reduced low-AND variant (-59,276g, +24A, -4,946 INV, -17 AD vs Bristol Fashion) |
| **`sha512_iv512_input1024_min_ad`** *(this release)* | **502,086** | **178,534** | 270,948 | 52,604 | **0** | **1,676** | **685** | Lowest 1,536-in depth in this release (4.82x lower AD vs Bristol Fashion) |
| **`sha512_input1024_min_gate`** *(this release)* | **283,973** | **56,697** | 201,185 | 26,091 | **0** | **10,451** | **3,301** | Smallest fixed-IV 1,024-in gate & AND count in this release |
| **`sha512_input1024_strict_dom`** *(this release)* | **285,581** | **57,714** | 201,745 | 26,122 | **0** | **10,319** | **3,242** | Fixed-IV low-AND depth-improved variant |
| **`sha512_input1024_min_ad`** *(this release)* | **494,032** | **175,949** | 266,388 | 51,695 | **0** | **1,590** | **677** | Lowest fixed-IV depth in this release |

All six circuits pass 64-vector bitsliced verification against FIPS 180-4 single-block compression and Python `hashlib.sha512`, with zero dead gates, zero `NOT` gates, and must-fail mutation controls. No claim of proven global lower-bound optimality is made; descriptions refer to trade-offs among the circuits in this release.

## Architectural & Mathematical Summary

1. **64-bit Column-DP Bit-Heap Compression:** Exact column-level dynamic programming mod $2^{64}$ combining Boyar–Peralta 1-AND full adders, half adders, 0-AND constant-1 splitting ($v+1 = (\sim v) + 2v$), 2-gate/3-gate constant-1 full adders, and automatic round-constant polarity negation ($K_t$ vs $(3 - K_t) \bmod 2^{64}$), aligned with Rosenbaum's exact multi-operand bit-heap framework (ePrint 2026/3158).
2. **Cross-Round Majority Difference Reuse:** $\mathrm{Maj}(a_t, b_t, c_t) = b_t \oplus ((a_t \oplus b_t) \land (b_t \oplus c_t))$ reuses $a_{t-1} \oplus b_{t-1}$ across rounds, eliminating `64 × 79 = 5,056` XOR gates at zero AND cost.
3. **Zero-Duplicate Polarity-Tracked Synthesis (`0 NOT`):** Pigeonhole polarity pairing in `FA`, polarity-aware `HA`/`FA1`, and $\mathrm{Ch}(\sim e, f, g) = \mathrm{Ch}(e, g, f)$ eliminate all 4,946 inverters without `(XOR, XNOR)` duplication.
4. **Structural & Fixed-IV Fusion:** Fuses `W[78..79]` into `T1[78..79]`, fuses `H[0]` and `H[4]` into round 79, and (for fixed IV) bypasses `T1[0]` and absorbs constant `d_1..d_3`.
5. **64-bit Pipelined Sklansky Prefix Adders:** Breaks the 41-bit per-round ripple chain induced by $\mathrm{ROTR}^{41}(e)$ (`80 × 41 ≈ 3,280`) down to `AD = 685` (`677` fixed IV).

## References

- **FIPS PUB 180-4** (2015), *Secure Hash Standard (SHS)*, `doi:10.6028/NIST.FIPS.180-4`.
- **N. Smart et al.**, *Bristol Fashion MPC-Circuits* (`sha512.txt`: 1,536-in, `57,947` AND, `286,724` XOR, `4,946` INV = `349,617` gates, `AD = 3,303`).
- **I. Rosenbaum** (IACR ePrint 2026/3158), *Exact multiplicative complexity of multi-operand addition and bit heaps*.
- **J. Boyar & R. Peralta** (2005–2013); **J. Sklansky** (1960); **R. P. Brent & H. T. Kung** (1982).

## Reproducibility & Verification

```bash
sha256sum -c SHA256SUMS
python3 verify_sha512_circuits.py
```

## License

MIT License. See `LICENSE`.
