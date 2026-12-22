"""Every answer in math_problems.py checked a second way: brute force, a closed form, or numerical integration."""

import itertools
import math
import re

import pytest

from pidgin import math_problems as mp
from pidgin import study_math_only as math_only

SEEDS = range(1, 6)


@pytest.mark.parametrize("family", list(mp.FAMILIES))
@pytest.mark.parametrize("seed", SEEDS)
def test_draw_is_stable_and_well_formed(family: str, seed: int) -> None:
    a, b = mp.draw(family, seed), mp.draw(family, seed)
    assert a == b and a.family == family and a.question and a.answer >= 0


def test_subsets_against_brute_force() -> None:
    for m, p in ((5, 3), (8, 5), (10, 7)):
        brute = sum(1 for r in range(m + 1) for c in itertools.combinations(range(1, m + 1), r) if sum(c) % p == 0)
        assert mp.subsets_with_sum(m, p) == brute
    brute = sum(1 for c in itertools.combinations(range(1, 13), 5) if sum(c) % 4 == 0)
    assert mp.subsets_with_sum(12, 4, size=5) == brute


def test_subsets_against_closed_forms() -> None:
    # Roots of unity. {1..30} mod 7: four full rounds (product 2^4 for each nontrivial root) plus residues 1 and 2,
    # whose factor (1 + w^j)(1 + w^2j) sums to 6 - 3 = 3 over j = 1..6, so 16 * 3 = 48.
    # {1..30} mod 5, size 10: six full rounds give (1 + y^5)^6, whose y^10 coefficient is C(6, 2), for 4 roots.
    assert mp.subsets_with_sum(30, 7) == (2**30 + 48) // 7
    assert mp.subsets_with_sum(30, 5, size=10) == (math.comb(30, 10) + 4 * math.comb(6, 2)) // 5


@pytest.mark.parametrize("seed", SEEDS)
def test_subset_questions_match_their_answers(seed: int) -> None:
    for family in ("subset_easy", "subset_hard", "subset_harder"):
        problem = mp.draw(family, seed)
        numbers = [int(x) for x in re.findall(r"\d+", problem.question)]
        if family == "subset_harder":
            size, _, _, m, p = numbers  # "{k}-element subsets of {1, 2, ..., m} ... divisible by p"
            assert problem.answer == mp.subsets_with_sum(m, p, size=size)
        else:
            _, _, m, p = numbers
            assert problem.answer == mp.subsets_with_sum(m, p)


@pytest.mark.parametrize("seed", SEEDS)
def test_crt(seed: int) -> None:
    problem = mp.draw("crt", seed)
    pairs = [(int(r), int(q)) for r, q in re.findall(r"n ≡ (\d+) \(mod (\d+)\)", problem.question)]
    assert len(pairs) == 3
    assert all(problem.answer % q == r for r, q in pairs)
    assert not any(all(n % q == r for r, q in pairs) for n in range(1, problem.answer))


@pytest.mark.parametrize("seed", SEEDS)
def test_power(seed: int) -> None:
    problem = mp.draw("power", seed)
    b = int(re.match(r"What are the last three digits of (\d+)\^", problem.question).group(1))  # type: ignore[union-attr]
    # A second route: b is odd and coprime to 1000, so by Euler (phi(1000) = 400) the exponent counts mod 400.
    assert math.gcd(b, 1000) == 1
    assert problem.answer == b ** (b**b % 400) % 1000


def test_tilings_known_values() -> None:
    # 3 x 2n: 3, 11, 41, 153, 571, 2131, 7953 (a_n = 4 a_(n-1) - a_(n-2))
    assert [mp.domino_tilings_3xn(n) for n in range(2, 15, 2)] == [3, 11, 41, 153, 571, 2131, 7953]
    assert mp.domino_tilings_3xn(5) == 0


def test_long_cycles_against_brute_force() -> None:
    for n in range(1, 9):
        brute = 0
        for perm in itertools.permutations(range(n)):
            seen, ok = [False] * n, True
            for i in range(n):
                length, j = 0, i
                while not seen[j]:
                    seen[j], j, length = True, perm[j], length + 1
                if 0 < length < 3:
                    ok = False
            brute += ok
        assert mp.permutations_long_cycles(n) == brute, n


@pytest.mark.parametrize("seed", SEEDS)
def test_roots(seed: int) -> None:
    problem = mp.draw("roots", seed)
    chosen = [int(r) for r in re.findall(r"-?\d+", problem.built_from)]
    polynomial = "+ " + problem.question.removeprefix("The equation ").split(" = 0")[0]
    terms = re.findall(r"([+-]) ([\d,]*)(x⁴|x³|x²|x)?", polynomial)
    assert " ".join(f"{sign} {size}{x}" for sign, size, x in terms) == polynomial, terms  # nothing skipped
    exponent = {"x⁴": 4, "x³": 3, "x²": 2, "x": 1, "": 0}
    coefficients = {
        exponent[x]: (-1 if sign == "-" else 1) * int(size.replace(",", "") or 1) for sign, size, x in terms
    }
    for r in chosen:
        assert sum(c * r**e for e, c in coefficients.items()) == 0, (polynomial, r)
    assert len(set(chosen)) == 4 and problem.answer == sorted(chosen)[2] * sorted(chosen)[3]


@pytest.mark.parametrize("seed", SEEDS)
def test_power_sums(seed: int) -> None:
    problem = mp.draw("power_sums", seed)
    p1, p2, p3 = (int(x) for x in re.findall(r"= (-?\d+)", problem.question))
    # Newton's identities: e1, e2, e3 from p1..p3, then p4, p5
    e1, e2 = p1, (p1 * p1 - p2) // 2
    e3 = (p3 - e1 * p2 + e2 * p1) // 3
    p4 = e1 * p3 - e2 * p2 + e3 * p1
    p5 = e1 * p4 - e2 * p3 + e3 * p2
    assert problem.answer == p5


@pytest.mark.parametrize("triple", mp.TRIPLES)
def test_integral_numerically(triple: tuple[int, int, int]) -> None:
    b, k, c = triple
    a_coefficient, inside = mp.integral_parts(b, k)
    f = lambda x: (3 * x**3 + a_coefficient * x) / math.sqrt(x * x + inside)  # noqa: E731
    n = 20_000
    h = b / n
    simpson = h / 3 * (f(0) + f(b) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, n)))
    assert abs(simpson - b * b * c) < 1e-6


@pytest.mark.parametrize("seed", SEEDS)
def test_factor(seed: int) -> None:
    for family in ("factor_4", "factor_6"):
        problem = mp.draw(family, seed)
        n = int(re.search(r"The number ([\d,]+) is", problem.question).group(1).replace(",", ""))  # type: ignore[union-attr]
        p = problem.answer
        assert mp.is_prime(p) and n % p == 0 and mp.is_prime(n // p) and p < n // p


@pytest.mark.parametrize("seed", SEEDS)
def test_dlog_unique(seed: int) -> None:
    for family in ("dlog_small", "dlog_large"):
        problem = mp.draw(family, seed)
        nums = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", problem.question)]
        _, top, g, y, p = nums[:5]
        assert top == p - 1
        solutions = [x for x in range(1, p) if pow(g, x, p) == y] if p < 5000 else None
        assert pow(g, problem.answer, p) == y
        if solutions is not None:
            assert solutions == [problem.answer]
        # p > 5000: unique because g is a primitive root
        factors = [d for d in range(2, p) if (p - 1) % d == 0 and mp.is_prime(d)]
        assert all(pow(g, (p - 1) // d, p) != 1 for d in factors)


def test_is_prime_against_trial_division() -> None:
    assert [n for n in range(2000) if mp.is_prime(n)] == [
        n for n in range(2000) if n > 1 and all(n % d for d in range(2, int(n**0.5) + 1))
    ]


def test_answer_parsing() -> None:
    assert math_only.given("so the count is 44.\nANSWER: 44") == 44
    assert math_only.given("ANSWER: 1,009,117") == 1_009_117
    assert math_only.given("**ANSWER: 611**") == 611
    assert math_only.given("ANSWER: 12\nwait, no.\nANSWER: 13") == 13  # the last one counts
    assert math_only.given("ANSWER: -5") == -5
    assert math_only.given("The answer is 44.") is None


def test_repeat_ids_keep_the_saved_ids() -> None:
    # Saved runs were made before repeats existed; their ids must still mark them as done (repeat 1).
    ids = [s.id for s in math_only.samples(["tiling"], [1], 3)]
    assert ids == ["tiling 01", "tiling 01 #2", "tiling 01 #3"]
