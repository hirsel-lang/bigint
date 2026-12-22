# Notices

`hirsel.ai/bigint` is licensed under the repository's MIT License (see `LICENSE`).

## Algorithms

The package implements published algorithms from their descriptions. It
includes no third-party code.

- Long division follows Algorithm D of Donald E. Knuth, *The Art of Computer
  Programming*, Volume 2, §4.3.1, in the form that Henry S. Warren, Jr.
  presents in *Hacker's Delight* (2nd ed.), §9-2.
- Multiplication follows A. Karatsuba and Yu. Ofman, "Multiplication of
  Multidigit Numbers on Automata", *Soviet Physics Doklady* 7 (1963).
- Toom-3 products follow A. L. Toom, "The Complexity of a Scheme of Functional
  Elements Realizing the Multiplication of Integers", *Soviet Mathematics
  Doklady* 3 (1963), with the interpolation of Marco Bodrato, "Towards Optimal
  Toom-Cook Multiplication for Univariate and Multivariate Polynomials in
  Characteristic 2 and 0", *WAIFI 2007*, LNCS 4547.
- Long products follow J. M. Pollard, "The Fast Fourier Transform in a Finite
  Field", *Mathematics of Computation* 25(114) (1971), with the butterflies of
  David Harvey, "Faster arithmetic for number-theoretic transforms", *Journal of
  Symbolic Computation* 60 (2014), and the reduction of Peter L. Montgomery,
  "Modular Multiplication Without Trial Division", *Mathematics of Computation*
  44(170) (1985).
- The pidigits law and example follow Jeremy Gibbons, "Unbounded Spigot
  Algorithms for the Digits of Pi", *American Mathematical Monthly* 113(4)
  (2006).

## Test oracle

Every expected value in `laws/vectors.hirsel` was computed once with
CPython's built-in `int` (seed 20261219, generator removed after commit
67f2578) and is now a frozen transcribed corpus. No CPython source is included.
