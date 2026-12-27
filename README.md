# Hirsel bigint

`hirsel.ai/bigint@1.1.1` adds arbitrary-precision integers to Hirsel:
`BigUint` for unsigned values and `BigInt` for signed ones. It depends only on
toolchain `std@1` and has no authority: no files, network, clock or
environment.

A dependent that names this package `bigint` calls the `bigint` module
(`BigInt`, `Error`, `MAX_BITS`) directly and the `biguint` module through it:

```hirsel
fn factorial(n: u32) -> String {
    let mut f = bigint.biguint.one()
    for k in 2u32 .. n + 1 {
        bigint.biguint.mul_u32_assign(mut f, k)
    }
    bigint.biguint.to_decimal(f)
}

fn floor_mod(a: String, m: String) -> Result[String, bigint.Error] {
    let r = bigint.mod_floor(bigint.from_decimal(a)?, bigint.from_decimal(m)?)?
    Ok(bigint.to_decimal(r))
}
```

## Representation

A `BigUint` holds little-endian 64-bit words with no zero top word, so zero has
no words. A `BigInt` holds a sign and a `BigUint` magnitude, and zero is
never negative. Both types are opaque, so every value is canonical and `==`
compares numbers. Use the built-in `clone(x)` to copy one.

`from_limbs`, `to_limbs` and `limb_count` speak little-endian base-2^32 limbs
and convert to and from the words.

Running time depends on the values, not only on their sizes, so do not use the
package on secrets such as private keys.

## API

### `biguint` (unsigned)

- Construction: `zero()`, `one()`, `from_u32`, `from_u64`,
  `from_limbs(List[u32])` and `to_limbs`, `limb_count`. `to_u64` refuses
  values above 2^64 - 1 with `Overflow`.
- Predicates and order: `is_zero`, `is_one`, `is_even`, `cmp` (an `Order`),
  `cmp_u64`, `min`, `max`.
- Arithmetic: `add`, `sub` (refuses with `Underflow`), `abs_diff`, `mul`,
  `square`, `div_rem`, `div` and `rem` (refuse a zero divisor with
  `DivisionByZero`). Products whose two factors both have at least 46 words use
  Karatsuba (92 for a square), a chunk at a time when one is longer, and the
  schoolbook method handles the rest. Factors of nearly equal length use Toom-3
  from 220 words (280 for a square). Number-theoretic transforms modulo two
  primes, in exact integer arithmetic, take over from about 1100 words. Next to
  a much longer factor they do from about 160 to 200 words, a chunk at a time
  with the shorter factor transformed once. `square`, `pow` and `mod_pow` form
  each product of two different words of a square once. Division by fewer than
  24 words, or for a quotient that short, is Knuth's Algorithm D with a
  precomputed reciprocal. Longer ones divide recursively by Burnikel and
  Ziegler's method.
- In place: `add_assign`, `sub_assign` (leaves `a` unchanged on `Underflow`)
  and `mul_assign`.
- Into a value you keep: `add_to`, `sub_to` (leaves `out` unchanged on
  `Underflow`), `mul_to` and `square_to` write their result over `out` and
  allocate for it only when it has no room.
- Word operands, each one pass over the limbs and each with an `_assign`
  form that works in place: `add_u32`, `add_u64`, `sub_u64`, `mul_u32`,
  `mul_u64`, `mul_add_u32` and `mul_add_u64` (`a * m + c`), `div_rem_u32` and
  `div_rem_u64` (the `_assign` forms leave the quotient in `a` and return the
  remainder), and `rem_u32`, which builds no quotient.
- Fused multiply-accumulate on two numbers, as GMP's `addmul_1` and
  `submul_1`: `add_mul_u32_assign(mut a, b, m)` sets `a += b * m`, and
  `sub_mul_u32_assign(mut a, b, m)` sets `a -= b * m` or refuses with
  `Underflow` and leaves `a` unchanged. `mul_add_mul_u32_assign(mut a, m, b,
  c)` sets `a = a * m + b * c`.
- In-place division: `div_rem_assign(mut a, b)` leaves `a % b` in `a` and
  returns `a / b`; a quotient below 2^32 takes one fused pass over `a`.
  `quotient_u32(a, b)` returns floor(a / b) as a word, usually from the top
  limbs alone, or refuses with `Overflow` when it is 2^32 or more.
  `cmp_sum_mul_u32(a, b, c, m)` orders `a + b` against `c * m` without
  forming either side, so `cmp_sum_mul_u32(a, zero(), c, q + 1)` confirms a
  quotient estimate.
- Exact division by a word, as GMP's `divexact_ui`: one pass of multiplies by
  the divisor's inverse modulo 2^64 with no hardware divide.
  `div_exact_u32_assign(mut a, d)`, `mul_div_exact_u32_assign(mut a, m, d)`
  (`a * m / d`) and `mul_add_mul_div_exact_u32_assign(mut a, m, b, c, d)`
  (`(a * m + b * c) / d`). `mat2_mul_div_exact_u32_assign(mut a, mut b, m00,
  m01, m10, m11, d)` applies a 2x2 word matrix to the pair and divides both
  sums by `d` in one pass, the step of Gibbons and Gosper spigots. Each
  refuses with `DivisionByZero`, or with `Invalid` when `d` does not divide
  the result, and then leaves its operands unchanged. These are the inner
  steps of pidigits.
- Bits: `bit_len`, `bit(a, i)`, `trailing_zeros` (`None` for zero),
  `count_ones`, `shl`, `shr`, `bitand`, `bitor` and `bitxor`.
- Number theory: `pow(a, e)` by square-and-multiply, where `0^0` is 1.
  `mod_pow(base, exp, m)` refuses `m == 0` with `DivisionByZero` and returns 0
  for `m == 1`. `gcd` uses Euclid's algorithm and finishes in machine words
  once both operands fit. `gcd(0, 0)` is 0, and `lcm` is 0 when either
  operand is 0. `isqrt` returns floor(sqrt(a)) by Newton's iteration.
- Text: `from_str_radix(s, radix)` and `to_str_radix(a, radix)` for radixes 2
  to 36, plus `from_decimal`, `to_decimal`, `from_hex` and `to_hex`. Parsing
  takes one or more digits, and letters may be either case. It refuses signs,
  prefixes, separators and whitespace with `Invalid`, and a radix outside 2
  to 36 with `InvalidRadix`. Output is lowercase with no leading zeros.
  Power-of-two radixes convert bits directly in linear time. Other radixes
  work in chunks of 19 decimal digits per word, or the equivalent for the
  radix, and long numbers split in halves by powers of the radix.
- Bytes: `from_be_bytes`, `from_le_bytes`, `to_be_bytes` and `to_le_bytes`
  use the fewest bytes, and zero has none. `to_be_bytes_padded(a, len)` and
  `to_le_bytes_padded(a, len)` write exactly `len` bytes, or refuse with
  `Overflow` when `a` does not fit.

### `bigint` (signed)

- `BigInt`, `Error = Underflow | DivisionByZero | Overflow | Invalid |
  InvalidRadix | TooLarge` and `Sign = Negative | Zero | Positive`.
- Construction: `zero`, `one`, `from_i64`, `from_u64`, `from_biguint`,
  `to_biguint` (refuses a negative value with `Underflow`), `magnitude`,
  `to_i64` and `to_u64` (refuse with `Overflow`).
- `is_zero`, `is_negative`, `is_positive`, `sign`, `cmp`, `neg`, `abs`, `add`,
  `sub`, `mul` and `bit_len` (of the magnitude).
- Truncating division, as in C, Rust and Java: `div_rem`, `div` and `rem`. The
  quotient rounds toward zero and the remainder takes the dividend's sign.
- Floor division, as Python's `//` and `%`: `div_rem_floor`, `div_floor` and
  `mod_floor`. The remainder takes the divisor's sign. `rem_euclid` is always
  in `[0, |b|)`.
- `pow(x, e)`; `mod_pow(base, exp, m)` takes a signed base and returns a value
  in `[0, m)`. `gcd` and `lcm` return a `BigUint`.
- Infinite two's complement, as Python: `shl`, `shr` (an arithmetic shift that
  rounds toward negative infinity), `bitand`, `bitor` and `bitxor`.
- Text: the same functions as `biguint`. Parsing also accepts one leading `+`
  or `-`, and `-0` is zero. Output starts with `-` when the value is negative.
- Two's complement bytes: `to_signed_be_bytes` and `to_signed_le_bytes` write
  the fewest bytes that keep the sign, and at least one. `from_signed_be_bytes`
  and `from_signed_le_bytes` sign-extend the top byte, and no bytes is zero.

## Limits

The memory and time of most operations are bounded by the size of their
operands. A small argument can still ask for a huge result. `shl(a, n)` and
`pow(a, e)` refuse with `TooLarge`, before allocating, any result above
`bigint.MAX_BITS` (2^30 bits, or 128 MiB). A charged allocation beyond the
caller's byte limit stops the task, as every Hirsel allocation does.

Multiplication takes O(n log n) word operations for long operands, and up to 13
times the memory of its longer factor beside the operands and the result.
Division and conversion to and from radixes that are not powers of two take
O(n log^2 n), and `gcd` O(n^2). Bound the length
of untrusted digit strings before parsing them.

## Tests

`laws/vectors.hirsel` is a frozen corpus whose expected values were computed
by CPython's built-in `int`, an oracle independent of this library. The
generator was retired after commit 67f2578; extend the corpus by appending lines
checked against another independent implementation. Its 2,816 cases cover:

- 0, 1 and the limb and word boundaries 2^32 - 1, 2^32, 2^64 - 1 and 2^64,
  each with both signs.
- Every operation on 496 operand pairs, including truncating and floor
  division, bitwise operations, gcd and lcm.
- Operands from 39 to 260 limbs, balanced and unbalanced, around the Karatsuba
  crossover.
- 24 divisions found by simulating Algorithm D that take its rare add-back
  step, and 8 with operands from 48 to 144 words that divide recursively.
- `pow`, `mod_pow` up to 2^521 - 1 and 2^512 - 569, `isqrt` on exact squares and their
  neighbours, the word and fused operations, shifts by 0 to 1000 bits, radix
  2 to 36 round trips up to 2,470 digits, and unsigned and two's complement bytes.
- Exact word division of single numbers and matrix pairs whose sums are
  divisible though neither input is, with refusals; word quotients of
  multi-limb divisors around 2^29 and 2^32 with loose top limbs; and
  `a + b` against `c * m` within a few units of equality.
- The first 1000 digits of pi from Gibbons's spigot, as pidigits computes
  them.

The laws recompute each line and compare the whole line.
`laws/edge_laws.hirsel` pins the refusals, canonical zero and the growth
limits. It also checks products, quotients and long texts by algebraic
identities at the sizes where one algorithm hands over to another, with
quotient digits that need correction and divisors next to powers of two.

```sh
hirsel fmt --check . && hirsel check . --locked
hirsel test . --all --frozen -j 2
```

## License

MIT. See `LICENSE` and `NOTICES.md`.
