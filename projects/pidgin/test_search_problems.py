"""Every answer in search_problems.py checked a second way: each question is parsed back from its text, as a model
reads it, and solved by a different method than the generator's. This checks the rendering and the answer at once."""

import itertools
import re

import pytest

from pidgin import search_problems as sp

SEEDS = range(1, 3)  # the 9 x 9 and 6-house checks take several seconds each


@pytest.mark.parametrize("family", list(sp.FAMILIES))
@pytest.mark.parametrize("seed", SEEDS)
def test_draw_is_stable_and_well_formed(family: str, seed: int) -> None:
    a, b = sp.draw(family, seed), sp.draw(family, seed)
    assert a == b and a.family == family and a.answer >= 0
    assert a.question.endswith(sp.NO_CODE)


# ---------------------------------------------------------------- killer sudoku: row-major backtracking


def killer_count(text: str) -> tuple[int, list[int], int]:
    """(number of solutions up to 2, the first one, the asked row) for a killer sudoku read from its question."""
    n = int(re.search(r"The grid has (\d+) rows", text)[1])  # type: ignore[index]
    br, bc = map(int, re.search(r"boxes of (\d+) rows by (\d+) columns", text).groups())  # type: ignore[union-attr]
    cages = []
    for total, cells in re.findall(r"^\d+\. sum (\d+): (.+)$", text, re.M):
        cages.append((int(total), [(int(r) - 1) * n + int(c) - 1 for r, c in re.findall(r"r(\d+)c(\d+)", cells)]))
    covered = sorted(c for _, cells in cages for c in cells)
    assert covered == list(range(n * n)), "the cages must cover every cell once"
    givens = {}
    if m := re.search(r"Given digits: (.+)", text):
        givens = {(int(r) - 1) * n + int(c) - 1: int(d) for r, c, d in re.findall(r"r(\d+)c(\d+) = (\d+)", m[1])}
    row = int(re.search(r"the digits of row (\d+)", text)[1]) - 1  # type: ignore[index]
    # Fill whole cages one after another, the smallest first, and check rows, columns and boxes cell by cell: a
    # different order and different pruning than the generator's solver.
    order = [c for _, cells in sorted(cages, key=lambda x: len(x[1])) for c in cells]
    cage_of = {c: i for i, (_, cells) in enumerate(cages) for c in cells}
    grid = [0] * (n * n)
    found: list[list[int]] = []

    def ok(cell: int, d: int) -> bool:
        r, c = divmod(cell, n)
        for x in range(n * n):
            if grid[x] != d:
                continue
            xr, xc = divmod(x, n)
            if xr == r or xc == c or (xr // br == r // br and xc // bc == c // bc) or cage_of[x] == cage_of[cell]:
                return False
        total, cells = cages[cage_of[cell]]
        filled = [grid[x] for x in cells if grid[x]] + [d]
        if len(filled) == len(cells):
            return sum(filled) == total
        return sum(filled) < total

    def fill(i: int) -> None:
        if len(found) == 2:
            return
        if i == n * n:
            found.append(list(grid))
            return
        cell = order[i]
        for d in [givens[cell]] if cell in givens else range(1, n + 1):
            if ok(cell, d):
                grid[cell] = d
                fill(i + 1)
                grid[cell] = 0

    fill(0)
    return len(found), found[0] if found else [], row


@pytest.mark.parametrize("family", ["killer_4", "killer_6", "killer_9"])
@pytest.mark.parametrize("seed", SEEDS)
def test_killer_has_one_solution_and_the_answer_is_its_row(family: str, seed: int) -> None:
    p = sp.draw(family, seed)
    count, solution, row = killer_count(p.question)
    assert count == 1
    n = round(len(solution) ** 0.5)
    assert p.answer == int("".join(str(d) for d in solution[row * n : row * n + n]))


# ---------------------------------------------------------------- logic grid: permutations category by category


def grid_read(text: str) -> tuple[int, list[tuple[str, int, int]], list[int]]:
    """(houses, clues as (relation, item, item or house), asked items) read back from a logic-grid question."""
    n = int(re.match(r"(\d+) houses", text)[1])  # type: ignore[index]
    values = re.findall(r"^- [a-z ]+: (.+)$", text, re.M)
    assert len(values) == n
    phrases: dict[str, tuple[int, str]] = {}  # lower-case text -> (item, form)
    for cat, line in enumerate(values):
        listed = line.split(", ")
        assert listed == sp.CATEGORIES[cat][0][:n]
        for val, v in enumerate(listed):
            for template, kind in zip(sp.CATEGORIES[cat][1:], ("noun", "pred", "neg"), strict=True):
                phrases[template.format(v=v).lower()] = (cat * n + val, kind)
    nouns = {t: i for t, (i, k) in phrases.items() if k == "noun"}
    noun = "(" + "|".join(sorted(map(re.escape, nouns), key=len, reverse=True)) + ")"
    clues = []
    for line in re.findall(r"^\d+\. (.+)\.$", text, re.M):
        s = line.lower()
        if m := re.fullmatch(noun + r" lives in house (\d+)", s):
            clues.append(("at", nouns[m[1]], int(m[2]) - 1))
        elif m := re.fullmatch(noun + r" does not live in house (\d+)", s):
            clues.append(("not_at", nouns[m[1]], int(m[2]) - 1))
        elif m := re.fullmatch(noun + " lives directly to the left of " + noun, s):
            clues.append(("directly_left", nouns[m[1]], nouns[m[2]]))
        elif m := re.fullmatch(noun + " lives somewhere to the left of " + noun, s):
            clues.append(("left", nouns[m[1]], nouns[m[2]]))
        elif m := re.fullmatch(noun + " and " + noun + " live next to each other", s):
            clues.append(("next", nouns[m[1]], nouns[m[2]]))
        else:
            m = re.fullmatch(noun + " (.+)", s)
            assert m, line
            item, kind = phrases[m[2]]
            assert kind in ("pred", "neg"), line
            clues.append(("same" if kind == "pred" else "not_same", nouns[m[1]], item))
    m = re.search(r"do these four live: (.+)\? Write", text)
    asked = [nouns[x.lower()] for x in m[1].split(", ")]  # type: ignore[index]
    return n, clues, asked


def grid_brute(n: int, clues: list[tuple[str, int, int]]) -> list[list[int]]:
    """Plain backtracking, one item at a time, checking each clue once both its items are placed (no propagation,
    unlike the generator's solver)."""
    rel = {
        "same": lambda p, q: p == q,
        "not_same": lambda p, q: p != q,
        "directly_left": lambda p, q: p + 1 == q,
        "left": lambda p, q: p < q,
        "next": lambda p, q: abs(p - q) == 1,
        "at": lambda p, k: p == k,
        "not_at": lambda p, k: p != k,
    }
    pos = [-1] * (n * n)
    found: list[list[int]] = []
    touching = [[c for c in clues if c[1] == m or (c[0] not in ("at", "not_at") and c[2] == m)] for m in range(n * n)]

    def holds(c: tuple[str, int, int]) -> bool:
        r, a, b = c
        if r in ("at", "not_at"):
            return rel[r](pos[a], b)
        return pos[a] < 0 or pos[b] < 0 or rel[r](pos[a], pos[b])

    def place(m: int) -> None:
        if m == n * n:
            found.append(list(pos))
            return
        taken = {pos[x] for x in range(m - m % n, m)}
        for p in range(n):
            if p in taken:
                continue
            pos[m] = p
            if all(holds(c) for c in touching[m]):
                place(m + 1)
            pos[m] = -1
            if len(found) == 2:
                return

    place(0)
    return found


@pytest.mark.parametrize("family", ["grid_4", "grid_5", "grid_6"])
@pytest.mark.parametrize("seed", SEEDS)
def test_grid_has_one_solution_and_the_answer_is_the_asked_houses(family: str, seed: int) -> None:
    p = sp.draw(family, seed)
    n, clues, asked = grid_read(p.question)
    assert len(clues) == len(re.findall(r"^\d+\. ", p.question, re.M))
    (solution,) = grid_brute(n, clues)
    assert p.answer == int("".join(str(solution[m] + 1) for m in asked))


# ---------------------------------------------------------------- knapsack: meet in the middle


def best_meet_in_middle(items: list[tuple[int, int]], capacity: int) -> int:
    def all_sums(part: list[tuple[int, int]]) -> list[tuple[int, int]]:
        sums = [(0, 0)]
        for w, v in part:
            sums += [(sw + w, sv + v) for sw, sv in sums]
        return sums

    half = len(items) // 2
    left, right = all_sums(items[:half]), sorted(all_sums(items[half:]))
    # Best value among right subsets up to each weight, so each left subset looks up the best partner.
    weights, best, top = [], [], -1
    for w, v in right:
        top = max(top, v)
        weights.append(w)
        best.append(top)
    import bisect

    result = 0
    for w, v in left:
        i = bisect.bisect_right(weights, capacity - w) - 1
        if i >= 0:
            result = max(result, v + best[i])
    return result


@pytest.mark.parametrize("family", ["knapsack_12", "knapsack_20", "knapsack_30"])
@pytest.mark.parametrize("seed", SEEDS)
def test_knapsack_answer_by_meet_in_the_middle(family: str, seed: int) -> None:
    p = sp.draw(family, seed)
    items = [(int(w), int(v)) for w, v in re.findall(r"^Item \d+: weight (\d+), value (\d+)$", p.question, re.M)]
    capacity = int(re.search(r"total weight is at most (\d+)", p.question)[1])  # type: ignore[index]
    assert len(items) == int(family.split("_")[1])
    assert p.answer == best_meet_in_middle(items, capacity)
    assert sp.knapsack_greedy(items, capacity) < p.answer, "greedy must not already find the best set"


def test_knapsack_against_brute_force() -> None:
    items = [(5, 9), (7, 8), (3, 4), (9, 14), (4, 4), (6, 11)]
    brute = max(
        sum(v for _, v in c)
        for r in range(len(items) + 1)
        for c in itertools.combinations(items, r)
        if sum(w for w, _ in c) <= 17
    )
    assert sp.knapsack_best(items, 17) == brute == best_meet_in_middle(items, 17)


# ---------------------------------------------------------------- colourings: depth-first counting


def count_dfs(n: int, edges: list[tuple[int, int]]) -> int:
    colour = [-1] * n
    earlier = [[a for a, b in edges if b == v] + [b for a, b in edges if a == v and b < v] for v in range(n)]

    def go(v: int) -> int:
        if v == n:
            return 1
        total = 0
        for c in range(3):
            if all(colour[u] != c for u in earlier[v]):
                colour[v] = c
                total += go(v + 1)
        colour[v] = -1
        return total

    return go(0)


@pytest.mark.parametrize("family", ["colour_8", "colour_12", "colour_16"])
@pytest.mark.parametrize("seed", SEEDS)
def test_colourings_by_depth_first_count(family: str, seed: int) -> None:
    p = sp.draw(family, seed)
    n = int(re.search(r"the vertices 1 to (\d+)", p.question)[1])  # type: ignore[index]
    edges = [(int(a) - 1, int(b) - 1) for a, b in re.findall(r"(\d+)–(\d+)", p.question)]
    assert len(edges) == int(re.search(r"these (\d+) edges", p.question)[1])  # type: ignore[index]
    assert p.answer == count_dfs(n, edges) > 0


def test_colourings_of_known_graphs() -> None:
    # A path of 4 vertices: 3 * 2^3. A triangle: 3!. A 4-cycle: (k-1)^4 + (k-1) = 18.
    assert sp.colourings(4, [(0, 1), (1, 2), (2, 3)]) == 24
    assert sp.colourings(3, [(0, 1), (1, 2), (0, 2)]) == 6
    assert sp.colourings(4, [(0, 1), (1, 2), (2, 3), (0, 3)]) == 18
