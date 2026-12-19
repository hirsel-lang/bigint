#!/usr/bin/env python3
"""Writes laws/vectors.hirsel: differential cases whose expected values come
from Python's built-in arbitrary-precision int.

Every line is `op field ...`. Integers are lowercase hex with a leading `-`
when negative; byte strings are lowercase hex and `_` stands for no bytes.
The laws recompute each line from its inputs and compare the whole line.
Run from the repository root: python3 tools/generate_vectors.py
"""

import math
import random
from pathlib import Path

B = 1 << 32
rng = random.Random(20261219)


def h(x: int) -> str:
    return format(x, "x")


def hb(b: bytes) -> str:
    return b.hex() if b else "_"


def limbs(n: int, alphabet=None) -> int:
    x = 0
    for i in range(n):
        limb = rng.choice(alphabet) if alphabet else rng.getrandbits(32)
        x |= limb << (32 * i)
    return x


SPECIAL = [0, 1, 0x7FFFFFFF, 0x80000000, 0x80000001, 0xFFFFFFFE, 0xFFFFFFFF]


def boundaries() -> list[int]:
    out = {0, 1, 2, 3, 10}
    for k in (31, 32, 33, 63, 64, 65, 95, 96, 127, 128, 129, 255, 256, 1024):
        for d in (-1, 0, 1):
            out.add((1 << k) + d)
    for n in (1, 2, 3, 4, 8):
        out.add(B**n - 1)
        out.add(B**n // 2)
    return sorted(out)


def operands() -> list[tuple[int, int]]:
    pairs = []
    edges = boundaries()
    for a in edges:
        for b in rng.sample(edges, 6):
            pairs.append((a, b))
    for _ in range(120):
        pairs.append((limbs(rng.randint(1, 6)), limbs(rng.randint(1, 6))))
    for _ in range(40):
        pairs.append((limbs(rng.randint(1, 8), SPECIAL), limbs(rng.randint(1, 5), SPECIAL)))
    # Around and beyond the Karatsuba crossover (40 limbs), balanced and not.
    for n, m in [(39, 39), (40, 40), (41, 40), (64, 64), (80, 79), (81, 81),
                 (100, 60), (130, 41), (160, 160), (170, 85), (200, 199), (260, 40)]:
        pairs.append((limbs(n), limbs(m)))
        pairs.append((B**n - 1, B**m - 1))
    # Division with quotients of every size.
    for _ in range(30):
        v = limbs(rng.randint(2, 30))
        q = limbs(rng.randint(1, 30))
        pairs.append((v * q + rng.randrange(v), v))
    signed = []
    for a, b in pairs:
        sa, sb = rng.choice((1, -1)), rng.choice((1, -1))
        signed.append((sa * a, sb * b))
    return signed


def tdiv(a: int, b: int) -> tuple[int, int]:
    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
    return q, a - q * b


def lcm(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else abs(a * b) // math.gcd(a, b)


def binary_lines() -> list[str]:
    lines = []
    for a, b in operands():
        cmp = (a > b) - (a < b)
        fields = [h(a), h(b), h(a + b), h(a - b), h(a * b)]
        if b == 0:
            fields += ["z", "z", "z", "z"]
        else:
            q, r = tdiv(a, b)
            fields += [h(q), h(r), h(a // b), h(a % b)]
        fields += [h(a & b), h(a | b), h(a ^ b), str(cmp), h(math.gcd(a, b)), h(lcm(a, b))]
        lines.append("bin " + " ".join(fields))
    return lines


def knuth_addbacks(u: int, v: int) -> int:
    """Runs Algorithm D in base 2^32 and counts add-back steps."""
    vl = [(v >> (32 * i)) & 0xFFFFFFFF for i in range((v.bit_length() + 31) // 32)]
    n = len(vl)
    s = 32 - vl[-1].bit_length()
    un = u << s
    vn = v << s
    ul = [(un >> (32 * i)) & 0xFFFFFFFF for i in range((u.bit_length() + 31) // 32 + 1)]
    vl = [(vn >> (32 * i)) & 0xFFFFFFFF for i in range(n)]
    m = len(ul) - n - 1
    count = 0
    for j in range(m, -1, -1):
        num = (ul[j + n] << 32) | ul[j + n - 1]
        qhat, rhat = divmod(num, vl[-1])
        while qhat >= B or qhat * vl[-2] > ((rhat << 32) | ul[j + n - 2]):
            qhat -= 1
            rhat += vl[-1]
            if rhat >= B:
                break
        window = sum(ul[j + i] << (32 * i) for i in range(n + 1))
        diff = window - qhat * vn
        if diff < 0:
            count += 1
            qhat -= 1
            diff += vn
        for i in range(n + 1):
            ul[j + i] = (diff >> (32 * i)) & 0xFFFFFFFF
    return count


def division_lines() -> list[str]:
    lines = []
    found = 0
    tries = 0
    # Structured limbs make Algorithm D's rare add-back step reachable.
    while found < 24 and tries < 400000:
        tries += 1
        v = limbs(rng.randint(2, 4), SPECIAL)
        u = limbs(rng.randint(3, 7), SPECIAL)
        if v.bit_length() <= 32 or u < v:
            continue
        if knuth_addbacks(u, v):
            found += 1
            lines.append(f"udiv {h(u)} {h(v)} {h(u // v)} {h(u % v)}")
    if found < 24:
        raise SystemExit("too few add-back cases")
    # Hacker's Delight's qhat cases rescaled to base 2^32.
    for u, v in [
        (0x7FFF800000000000, 0x800000000001),
        (0x800000000000000000000003, 0x200000000000000000000001),
        (0x80000000FFFFFFFF00000000, 0x80000000FFFFFFFF),
        (0x7FFFFFFF00000000FFFFFFFF00000000, 0x7FFFFFFF0000000000000001),
        (0xFFFFFFFFFFFFFFFF00000000000000000000000000000000, 0xFFFFFFFF0000000000000001),
    ]:
        lines.append(f"udiv {h(u)} {h(v)} {h(u // v)} {h(u % v)}")
    return lines


def power_lines() -> list[str]:
    lines = []
    for a, e in [(0, 0), (0, 5), (1, 1000), (2, 0), (2, 1), (2, 64), (3, 100), (-3, 101),
                 (-2, 64), (10, 77), (B - 1, 9), (-(B + 1), 7), (limbs(5), 6), (-limbs(3), 13)]:
        lines.append(f"pow {h(a)} {h(e)} {h(a ** e)}")
    cases = [(4, 13, 497), (2, 0, 1), (0, 0, 7), (5, 3, 1), (7, 1000, 1), (3, 4, 2),
             (-2, 3, 5), (-7, 2, 13), (-1, 999, 1000), (0, 3, 9)]
    for _ in range(24):
        cases.append((rng.choice((1, -1)) * limbs(rng.randint(1, 12)),
                      limbs(rng.randint(1, 8)), limbs(rng.randint(1, 12)) | 1))
    for _ in range(8):
        cases.append((limbs(rng.randint(1, 6)), limbs(rng.randint(1, 4)), limbs(rng.randint(2, 6)) << 1))
    p = (1 << 255) - 19
    cases.append((9, p - 2, p))
    cases.append((2, (1 << 521) - 2, (1 << 521) - 1))
    for b, e, m in cases:
        lines.append(f"modpow {h(b)} {h(e)} {h(m)} {h(pow(b, e, m))}")
    for a in boundaries() + [limbs(n) for n in (1, 2, 3, 7, 33, 90)] + [x * x for x in (B - 1, B, B + 1, 10**40)] + [x * x - 1 for x in (B, 10**40)]:
        lines.append(f"isqrt {h(a)} {h(math.isqrt(a))}")
    return lines


def word_lines() -> list[str]:
    lines = []
    words = [0, 1, 2, 7, 10, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF]
    wides = words + [B, B + 1, (1 << 63) - 1, 1 << 63, (1 << 64) - 1, 0x123456789ABCDEF0]
    values = boundaries() + [limbs(n) for n in (1, 2, 3, 5, 9, 17, 40)]
    for a in values:
        m, c = rng.choice(words), rng.choice(words)
        d = rng.choice(words[1:])
        lines.append(f"w32 {h(a)} {h(m)} {h(c)} {h(a * m + c)} {h(a // d)} {h(a % d)} {h(d)}")
        m, c = rng.choice(wides), rng.choice(wides)
        d = rng.choice(wides[1:])
        lines.append(f"w64 {h(a)} {h(m)} {h(c)} {h(a * m + c)} {h(a // d)} {h(a % d)} {h(d)}")
        b = rng.choice(values)
        m = rng.choice(words)
        under = a - b * m
        lines.append(f"mulsub {h(a)} {h(b)} {h(m)} {h(a + b * m)} {h(under) if under >= 0 else 'under'}")
    return lines


def shift_lines() -> list[str]:
    lines = []
    for a in boundaries() + [limbs(n) for n in (2, 5, 11)]:
        for s in (0, 1, 31, 32, 33, 63, 64, 65, 100, 1000):
            for x in (a, -a):
                lines.append(f"shift {h(x)} {h(s)} {h(x << s)} {h(x >> s)} {h(abs(x).bit_length())}"
                             f" {int(bool(abs(x) >> s & 1))}")
    return lines


def exact_lines() -> list[str]:
    """Exact word division, word quotients and the sum-against-product order."""
    lines = []
    words = [1, 2, 3, 7, 10, 12, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF]

    def word() -> int:
        return rng.choice(words) if rng.random() < 0.4 else rng.getrandbits(32) or 1

    def big() -> int:
        n = rng.randint(0, 9)
        return limbs(n, SPECIAL) if rng.random() < 0.3 else limbs(n)

    def ex(x: int, d: int) -> str:
        if d == 0:
            return "zero"
        return h(x // d) if x % d == 0 else "inexact"

    for i in range(160):
        d = 0 if i % 40 == 0 else word()
        m00, m01 = rng.choice((0, word())), rng.choice((0, word()))
        if i % 4 == 0 or d == 0:
            # Arbitrary inputs: almost never divisible.
            a, b = big(), big()
            m10, m11 = word(), word()
        else:
            # Row 1 is k times row 0 modulo d, and (a, b) is (m01, -m00)
            # modulo d, so d divides both sums but usually neither input.
            k = rng.getrandbits(32) % d
            m10 = (k * m00) % d + d * rng.randrange((B - 1 - (k * m00) % d) // d + 1)
            m11 = (k * m01) % d + d * rng.randrange((B - 1 - (k * m01) % d) // d + 1)
            a = m01 % d + d * big()
            b = (-m00) % d + d * big()
            if i % 4 == 2:
                b = 0
                a = d * big()
        s0, s1 = a * m00 + b * m01, a * m10 + b * m11
        pair = "zero zero" if d == 0 else (
            f"{h(s0 // d)} {h(s1 // d)}" if s0 % d == 0 and s1 % d == 0 else "inexact inexact")
        lines.append(f"lin {h(a)} {h(b)} {h(m00)} {h(m01)} {h(m10)} {h(m11)} {h(d)} {h(s0)}"
                     f" {ex(a, d)} {ex(a * m00, d)} {ex(s0, d)} {pair}")
    quotients = [0, 1, 2, 9, 1 << 28, (1 << 29) + 3, 1 << 31, B - 2, B - 1, B, B + 1, 1 << 40]
    for i in range(120):
        n = rng.randint(1, 8)
        v = limbs(n, SPECIAL) if i % 3 == 0 else limbs(n)
        if v == 0:
            v = 1
        if i % 5 == 0:
            # A small leading limb makes the top-limb estimate loosest.
            v |= 1 << (32 * n - 32)
            v &= (1 << (32 * n - 31)) - 1
        q = rng.choice(quotients) if i % 2 == 0 else rng.getrandbits(rng.randint(1, 34))
        r = rng.choice((0, v - 1, rng.randrange(v)))
        u = v * q + r
        qw = h(q) if q < B else "over"
        lines.append(f"quot {h(u)} {h(v)} {h(q)} {h(r)} {qw}")
    lines.append(f"quot {h(B ** 3)} 0 zero zero zero")
    for i in range(120):
        c = big()
        m = rng.choice((0, 1, 2, 10, 0x7FFFFFFF, 0x80000000, B - 1, rng.getrandbits(32)))
        target = c * m + rng.choice((-2, -1, 0, 0, 1, 2, rng.getrandbits(40) - (1 << 39)))
        if target < 0:
            target = 0
        a = rng.randint(0, target)
        b = target - a
        if i % 6 == 0:
            a, b = target, 0
        cmp = (target > c * m) - (target < c * m)
        lines.append(f"csm {h(a)} {h(b)} {h(c)} {h(m)} {cmp}")
    return lines


DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def to_radix(x: int, r: int) -> str:
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    x = abs(x)
    out = []
    while x:
        x, d = divmod(x, r)
        out.append(DIGITS[d])
    return sign + "".join(reversed(out))


def radix_lines() -> list[str]:
    lines = []
    values = boundaries() + [limbs(n) for n in (1, 3, 8, 30, 70)] + [10**k for k in (9, 18, 19, 27, 100)]
    values += [10**k - 1 for k in (9, 18, 100)]
    for a in values:
        for r in (2, 3, 7, 8, 10, 16, 32, 36):
            x = rng.choice((1, -1)) * a
            lines.append(f"radix {h(x)} {r} {to_radix(x, r)}")
    return lines


def signed_bytes(x: int) -> bytes:
    n = (x if x >= 0 else ~x).bit_length() // 8 + 1
    return x.to_bytes(n, "big", signed=True)


def byte_lines() -> list[str]:
    lines = []
    values = boundaries() + [limbs(n) for n in (1, 2, 5)] + [0x80, 0x7F, 0xFF, 0x100, 0x8000, 0x800000]
    for a in values:
        for x in (a, -a):
            n = (abs(x).bit_length() + 7) // 8
            mag = abs(x).to_bytes(n, "big")
            sb = signed_bytes(x)
            lines.append(f"bytes {h(x)} {hb(mag)} {hb(mag[::-1])} {hb(sb)} {hb(sb[::-1])}")
    return lines


def pi_digits(n: int) -> str:
    # Gibbons's unbounded spigot, as the benchmark game states it.
    q, r, t, k, digits = 1, 0, 1, 0, []
    while len(digits) < n:
        k += 1
        k2 = 2 * k + 1
        r = (2 * q + r) * k2
        q *= k
        t *= k2
        if q > r:
            continue
        d, rem = divmod(3 * q + r, t)
        if rem + q >= t:
            continue
        digits.append(str(d))
        r = 10 * (r - d * t)
        q *= 10
    return "".join(digits)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    groups = {
        "binary": binary_lines(),
        "division": division_lines(),
        "powers": power_lines(),
        "words": word_lines(),
        "shifts": shift_lines(),
        "radix": radix_lines(),
        "byte_strings": byte_lines(),
        "pi": [f"pi 1000 {pi_digits(1000)}"],
        "exact": exact_lines(),
    }
    out = ["// Generated by tools/generate_vectors.py from Python's int; do not edit.", ""]
    for name, lines in groups.items():
        out.append(f"pub fn {name}() -> String {{")
        for line in lines:
            out.append(f"    #|{line}")
        out.append("    #|")
        out.append("}")
        out.append("")
    (root / "laws" / "vectors.hirsel").write_text("\n".join(out))
    total = sum(len(v) for v in groups.values())
    print(f"{total} cases: " + ", ".join(f"{k} {len(v)}" for k, v in groups.items()))


if __name__ == "__main__":
    main()
