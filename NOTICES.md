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
- The pidigits law and example follow Jeremy Gibbons, "Unbounded Spigot
  Algorithms for the Digits of Pi", *American Mathematical Monthly* 113(4)
  (2006).

## Test oracle

Every expected value in `laws/vectors.hirsel` was computed once with
CPython's built-in `int` (seed 20261219, generator removed after commit
67f2578) and is now a frozen transcribed corpus. No CPython source is included.
