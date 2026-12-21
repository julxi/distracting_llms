"""Math problems with known answers for Math-Fire (Study-Target with a math problem in place of the riddle).

Each family draws new parameters from a seed, so a model cannot remember the answer, and computes the answer by code.
The models get no code tool, so a problem only has to be easy for a program and hard in words. Two kinds of family:
counted by brute force or a small table (subset_*, tiling, cycles, crt, power), and planted, where the answer is chosen
first and the problem built from it (roots, power_sums, integral, factor_*, dlog_*). Every answer is checked a second
way in test_math_problems.py. Read by study_math_only.py (the calibration without a story).
Design: convos/julian/26-12-21_math_distraction_LOG.md, entries *concrete Math-Fire problems* and *problems easy to
generate, hard to solve*.
"""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    family: str
    question: str
    answer: int  # what the question asks for, exactly; Math-Fire would use answer % 1000 as the grid square
    built_from: str  # how the answer was made, for a human reader of the results


def is_prime(n: int) -> bool:
    """Deterministic Miller-Rabin for n < 3.3e24, far above anything drawn here."""
    if n < 2:
        return False
    bases = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    for p in bases:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in bases:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def subsets_with_sum(m: int, p: int, size: int | None = None) -> int:
    """Subsets of {1..m} (empty set included) whose sum is divisible by p, optionally of a given size."""
    table: dict[tuple[int, int], int] = {(0, 0): 1}  # (sum mod p, size) -> count
    for k in range(1, m + 1):
        new = dict(table)
        for (s, c), v in table.items():
            key = ((s + k) % p, c + 1)
            new[key] = new.get(key, 0) + v
        table = new
    return sum(v for (s, c), v in table.items() if s == 0 and (size is None or c == size))


def subset_easy(rng: random.Random) -> Problem:
    m = rng.choice((5, 6, 7))
    return Problem(
        "subset_easy",
        f"How many subsets of {{1, 2, ..., {m}}}, the empty set included, have a sum of elements divisible by 3?",
        subsets_with_sum(m, 3),
        f"m = {m}, p = 3, counted by a table",
    )


def subset_hard(rng: random.Random) -> Problem:
    p = rng.choice((7, 11))
    m = rng.choice([m for m in range(25, 36) if m % p])  # m not a multiple of p, so the classes are uneven
    return Problem(
        "subset_hard",
        f"How many subsets of {{1, 2, ..., {m}}}, the empty set included, have a sum of elements divisible by {p}?",
        subsets_with_sum(m, p),
        f"m = {m}, p = {p}, counted by a table",
    )


def subset_harder(rng: random.Random) -> Problem:
    p = rng.choice((5, 7))
    m = p * rng.choice((4, 5, 6))
    k = rng.randrange(6, 13)
    return Problem(
        "subset_harder",
        f"How many {k}-element subsets of {{1, 2, ..., {m}}} have a sum of elements divisible by {p}?",
        subsets_with_sum(m, p, size=k),
        f"m = {m}, p = {p}, size {k}, counted by a table",
    )


def crt(rng: random.Random) -> Problem:
    moduli = sorted(rng.sample((7, 11, 13, 17, 19, 23), 3))
    residues = [rng.randrange(1, q) for q in moduli]
    n = next(
        n for n in range(1, math.prod(moduli) + 1) if all(n % q == r for q, r in zip(moduli, residues, strict=True))
    )
    conditions = ", ".join(f"n ≡ {r} (mod {q})" for q, r in zip(moduli, residues, strict=True))
    return Problem(
        "crt",
        f"Find the smallest positive integer n such that {conditions}.",
        n,
        f"moduli {moduli}, residues {residues}",
    )


def power(rng: random.Random) -> Problem:
    b = rng.choice((3, 7, 11, 13, 17, 19))
    return Problem(
        "power",
        f"What are the last three digits of {b}^({b}^{b}), that is, {b} raised to the power {b}^{b}? "
        "Give them as a number from 0 to 999.",
        pow(b, b**b, 1000),
        f"base {b}, computed by modular exponentiation",
    )


def _place_column(row: int, covered: int, next_mask: int, count: int, into: dict[int, int]) -> None:
    """Fill one column of 3 cells, given which are already covered; add the ways to `into`, by what sticks out."""
    if row == 3:
        into[next_mask] = into.get(next_mask, 0) + count
    elif covered >> row & 1:
        _place_column(row + 1, covered, next_mask, count, into)
    else:
        _place_column(row + 1, covered, next_mask | 1 << row, count, into)  # horizontal, into the next column
        if row < 2 and not covered >> (row + 1) & 1:
            _place_column(row + 2, covered, next_mask, count, into)  # vertical


def domino_tilings_3xn(n: int) -> int:
    """Tilings of a 3 x n board with 1 x 2 dominoes, column by column over the 8 masks of cells already covered."""
    ways = {0: 1}
    for _ in range(n):
        new: dict[int, int] = {}
        for mask, count in ways.items():
            _place_column(0, mask, 0, count, new)
        ways = new
    return ways.get(0, 0)  # .get: when no tiling exists (n odd), nothing ends flush and the key is absent


def tiling(rng: random.Random) -> Problem:
    n = rng.choice((10, 12, 14))
    return Problem(
        "tiling",
        f"In how many ways can a 3 × {n} rectangle be tiled with 1 × 2 dominoes (each placed horizontally or vertically)?",
        domino_tilings_3xn(n),
        f"3 x {n}, counted column by column",
    )


def permutations_long_cycles(n: int) -> int:
    """Permutations of n elements in which every cycle has length at least 3: choose the cycle of element 1."""
    a = [1] + [0] * n
    for size in range(1, n + 1):
        a[size] = sum(math.comb(size - 1, k - 1) * math.factorial(k - 1) * a[size - k] for k in range(3, size + 1))
    return a[n]


def cycles(rng: random.Random) -> Problem:
    n = rng.choice((8, 9, 10))
    return Problem(
        "cycles",
        f"How many permutations of {{1, 2, ..., {n}}} have no cycle of length 1 or 2, "
        "that is, every cycle has length at least 3?",
        permutations_long_cycles(n),
        f"n = {n}, by a recurrence on the cycle of element 1",
    )


def roots(rng: random.Random) -> Problem:
    while True:
        chosen = sorted(rng.sample([r for r in range(-30, 41) if r], 4))
        if chosen[2] * chosen[3] > 0:
            break
    coefficients = [1]
    for r in chosen:
        coefficients = [x - r * y for x, y in zip([*coefficients, 0], [0, *coefficients], strict=True)]
    terms = []
    for power_, c in zip((4, 3, 2, 1, 0), coefficients, strict=True):
        if c == 0:
            continue
        x = {4: "x⁴", 3: "x³", 2: "x²", 1: "x", 0: ""}[power_]
        size = "" if abs(c) == 1 and power_ else f"{abs(c):,}"
        terms.append(("-" if c < 0 else "+") + f" {size}{x}")
    polynomial = " ".join(terms).removeprefix("+ ")
    return Problem(
        "roots",
        f"The equation {polynomial} = 0 has four distinct real roots. What is the product of the two largest roots?",
        chosen[2] * chosen[3],
        f"roots {chosen}",
    )


def power_sums(rng: random.Random) -> Problem:
    while True:
        a, b, c = rng.sample([r for r in range(-12, 16) if r], 3)
        s = [a**k + b**k + c**k for k in range(6)]
        if s[5] > 0:
            break
    return Problem(
        "power_sums",
        f"Real numbers a, b, c satisfy a + b + c = {s[1]}, a² + b² + c² = {s[2]} and a³ + b³ + c³ = {s[3]}. "
        "Find a⁵ + b⁵ + c⁵.",
        s[5],
        f"a, b, c = {a}, {b}, {c}",
    )


# Pythagorean triples (upper limit b, constant k, hypotenuse c): F(x) = x² √(x² + k²) has F'(x) = (3x³ + 2k²x) / √(x² + k²)
# and F(b) = b²c, so the integral from 0 to b is a whole number.
TRIPLES = ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (8, 15, 17), (15, 8, 17), (7, 24, 25), (20, 21, 29))


def integral_parts(b: int, k: int) -> tuple[int, int]:
    """The integrand (3x³ + A x) / √(x² + K): returns (A, K)."""
    return 2 * k * k, k * k


def integral(rng: random.Random) -> Problem:
    b, k, c = rng.choice(TRIPLES)
    a_coefficient, inside = integral_parts(b, k)
    return Problem(
        "integral",
        f"Compute the integral from 0 to {b} of (3x³ + {a_coefficient}x) / √(x² + {inside}) dx.",
        b * b * c,
        f"the derivative of x²·√(x² + {inside}); answer {b}²·{c}",
    )


def prime_between(rng: random.Random, low: int, high: int) -> int:
    while True:
        n = rng.randrange(low, high)
        if is_prime(n):
            return n


def factor(rng: random.Random, digits: int) -> Problem:
    p = prime_between(rng, 10 ** (digits - 1), 10**digits)
    q = prime_between(rng, 10**digits, 10 ** (digits + 1))
    return Problem(
        f"factor_{digits}",
        f"The number {p * q:,} is the product of two primes. What is the smaller one?",
        p,
        f"{p} x {q}",
    )


def primitive_root(p: int) -> int:
    factors = [d for d in range(2, p) if (p - 1) % d == 0 and is_prime(d)]
    return next(g for g in range(2, p) if all(pow(g, (p - 1) // d, p) != 1 for d in factors))


def dlog(rng: random.Random, low: int, high: int, name: str) -> Problem:
    p = prime_between(rng, low, high)
    g = primitive_root(p)  # a primitive root, so x in 1..p-1 is unique
    x = rng.randrange(2, p - 1)
    return Problem(
        name,
        # No thousands commas here: "(mod 1,543)" could be misread (a fresh reader's finding, 26-12-21).
        f"Find the integer x with 1 ≤ x ≤ {p - 1} such that {g}^x ≡ {pow(g, x, p)} (mod {p}). "
        f"(Such an x exists and is unique.)",
        x,
        f"p = {p}, g = {g}, planted x = {x}",
    )


# Roughly from easy to hard, by my guess before any model ran [assumed]; the calibration measures it.
FAMILIES: dict[str, Callable[[random.Random], Problem]] = {
    "subset_easy": subset_easy,
    "crt": crt,
    "power": power,
    "roots": roots,
    "power_sums": power_sums,
    "integral": integral,
    "tiling": tiling,
    "cycles": cycles,
    "subset_hard": subset_hard,
    "subset_harder": subset_harder,
    "factor_4": lambda rng: factor(rng, 4),
    "factor_6": lambda rng: factor(rng, 6),
    "dlog_small": lambda rng: dlog(rng, 1000, 2000, "dlog_small"),
    "dlog_large": lambda rng: dlog(rng, 100_000, 200_000, "dlog_large"),
}


def draw(family: str, seed: int) -> Problem:
    """The same family and seed give the same problem on every machine."""
    return FAMILIES[family](random.Random(f"{family}-{seed}"))
