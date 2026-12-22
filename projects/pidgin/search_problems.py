"""Search problems with known answers: puzzles with one solution, exact optimisation, and counting without a shortcut.

The second set of families for the Math-Only calibration (study_math_only.py), after math_problems.py proved too easy
for GPT-6.1 Terra. These need search rather than a known technique, and their size is the dial: killer sudoku
(killer_4, _6, _9), logic grids with houses in a row (grid_4, _5, _6), knapsack (knapsack_12, _20, _30) and proper
3-colourings of an irregular graph (colour_8, _12, _16). Puzzles are generated with exactly one solution, checked by
the solver here; every answer is checked a second way in test_search_problems.py. Each question ends with
NO_CODE, because Terra handed over a program instead of an answer for long arithmetic.
Design: convos/julian/26-12-21_math_distraction_LOG.md, entry *research: problems that load Terra without making it
opt out* (Cal-Next-D).
"""

import random
from collections.abc import Callable
from dataclasses import dataclass

from pidgin.math_problems import Problem

NO_CODE = "You cannot run code; work it out yourself."


# ---------------------------------------------------------------- killer sudoku


@dataclass(frozen=True)
class Killer:
    n: int  # digits 1..n, an n x n grid
    box_rows: int
    box_cols: int
    cages: tuple[tuple[int, tuple[int, ...]], ...]  # (sum, cells); cell = row * n + column, from 0
    givens: tuple[tuple[int, int], ...]  # (cell, digit)


BOXES = {4: (2, 2), 6: (2, 3), 9: (3, 3)}


def box_of(k: Killer | tuple[int, int, int], cell: int) -> int:
    n, br, bc = (k.n, k.box_rows, k.box_cols) if isinstance(k, Killer) else k
    r, c = divmod(cell, n)
    return (r // br) * (n // bc) + c // bc


def killer_solutions(k: Killer, limit: int = 2) -> list[list[int]]:
    """Up to `limit` solutions, by choosing the cell with the fewest candidates; cages pruned by reachable sums."""
    n, full = k.n, (1 << (k.n + 1)) - 2  # bits 1..n
    rows, cols, boxes = [0] * n, [0] * n, [0] * n
    grid = [0] * (n * n)
    cage_of = [0] * (n * n)
    for i, (_, cells) in enumerate(k.cages):
        for cell in cells:
            cage_of[cell] = i
    cage_used = [0] * len(k.cages)
    cage_sum = [0] * len(k.cages)
    cage_left = [len(cells) for _, cells in k.cages]
    box = [box_of(k, cell) for cell in range(n * n)]

    def place(cell: int, d: int, sign: int) -> None:
        r, c = divmod(cell, n)
        bit, ci = 1 << d, cage_of[cell]
        rows[r] ^= bit
        cols[c] ^= bit
        boxes[box[cell]] ^= bit
        cage_used[ci] ^= bit
        cage_sum[ci] += sign * d
        cage_left[ci] -= sign
        grid[cell] = d if sign > 0 else 0

    def cage_ok(ci: int, d: int) -> bool:
        free = [x for x in range(1, n + 1) if not (cage_used[ci] >> x) & 1 and x != d]
        rest, left = k.cages[ci][0] - cage_sum[ci] - d, cage_left[ci] - 1
        if left == 0:
            return rest == 0
        return len(free) >= left and sum(free[:left]) <= rest <= sum(free[-left:])

    def candidates(cell: int) -> list[int]:
        r, c = divmod(cell, n)
        mask = full & ~(rows[r] | cols[c] | boxes[box[cell]] | cage_used[cage_of[cell]])
        return [d for d in range(1, n + 1) if (mask >> d) & 1 and cage_ok(cage_of[cell], d)]

    for cell, d in k.givens:
        assert d in candidates(cell), f"given {d} at {cell} breaks a rule"
        place(cell, d, 1)
    found: list[list[int]] = []

    def search() -> None:
        best: tuple[int, list[int]] | None = None
        for cell in range(n * n):
            if grid[cell] == 0:
                cand = candidates(cell)
                if not cand:
                    return
                if best is None or len(cand) < len(best[1]):
                    best = (cell, cand)
        if best is None:
            found.append(list(grid))
            return
        cell, cand = best
        for d in cand:
            place(cell, d, 1)
            search()
            place(cell, d, -1)
            if len(found) >= limit:
                return

    search()
    return found


def random_sudoku(rng: random.Random, n: int) -> list[int]:
    """A random filled grid, by backtracking with the digits tried in random order."""
    br, bc = BOXES[n]
    grid = [0] * (n * n)

    def fits(cell: int, d: int) -> bool:
        r, c = divmod(cell, n)
        b = box_of((n, br, bc), cell)
        return all(grid[x] != d for x in range(n * n) if x // n == r or x % n == c or box_of((n, br, bc), x) == b)

    def fill(cell: int) -> bool:
        if cell == n * n:
            return True
        for d in rng.sample(range(1, n + 1), n):
            if fits(cell, d):
                grid[cell] = d
                if fill(cell + 1):
                    return True
        grid[cell] = 0
        return False

    assert fill(0)
    return grid


def neighbours(n: int, cell: int) -> list[int]:
    r, c = divmod(cell, n)
    return [rr * n + cc for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if 0 <= rr < n and 0 <= cc < n]


def killer(rng: random.Random, n: int) -> Problem:
    solution = random_sudoku(rng, n)
    br, bc = BOXES[n]
    free, cages = set(range(n * n)), []
    for start in rng.sample(range(n * n), n * n):
        if start not in free:
            continue
        size, cage = rng.choice([2, 2, 3, 3, 3, 4, 4, 5]), [start]
        free.discard(start)
        while len(cage) < size:
            digits = {solution[c] for c in cage}
            grow = sorted({x for c in cage for x in neighbours(n, c) if x in free and solution[x] not in digits})
            if not grow:
                break
            nxt = rng.choice(grow)
            cage.append(nxt)
            free.discard(nxt)
        cages.append((sum(solution[c] for c in cage), tuple(sorted(cage))))
    givens: list[tuple[int, int]] = []
    while True:
        puzzle = Killer(n, br, bc, tuple(cages), tuple(sorted(givens)))
        found = killer_solutions(puzzle)
        # The planted grid is a solution, so a single solution found must be it.
        assert len(found) == 2 or found == [solution], "the solver missed the planted solution"
        if len(found) == 1:
            break
        differ = [c for c in range(n * n) if found[0][c] != found[1][c]]
        cell = rng.choice(differ)
        givens.append((cell, solution[cell]))
    row = rng.randrange(n)
    answer = int("".join(str(solution[row * n + c]) for c in range(n)))
    return Problem(f"killer_{n}", killer_question(puzzle, row), answer, f"{len(cages)} cages, {len(givens)} givens")


def cell_name(n: int, cell: int) -> str:
    r, c = divmod(cell, n)
    return f"r{r + 1}c{c + 1}"


def killer_question(k: Killer, row: int) -> str:
    n = k.n
    lines = [
        f"Solve this killer sudoku. The grid has {n} rows and {n} columns; r2c3 means row 2 (from the top), "
        f"column 3 (from the left). It is divided into boxes of {k.box_rows} rows by {k.box_cols} columns. "
        f"Fill every cell with a digit from 1 to {n} so that each row, each column and each box contains every "
        f"digit exactly once. The cells are also divided into cages: the digits in a cage add up to the cage's sum, "
        f"and no digit repeats within a cage.",
        "",
        "Cages:",
    ]
    for i, (total, cells) in enumerate(k.cages, 1):
        lines.append(f"{i}. sum {total}: " + ", ".join(cell_name(n, c) for c in cells))
    if k.givens:
        lines += ["", "Given digits: " + ", ".join(f"{cell_name(n, c)} = {d}" for c, d in k.givens)]
    lines += [
        "",
        f"The puzzle has exactly one solution. What are the digits of row {row + 1}, read from left to right as "
        f"one {n}-digit number? {NO_CODE}",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- logic grid


# For each category: values, then templates for a noun phrase, a predicate and its negation.
CATEGORIES: list[tuple[list[str], str, str, str]] = [
    (["Ada", "Ben", "Cleo", "Dev", "Eli", "Fay"], "{v}", "is {v}", "is not {v}"),
    (
        ["red", "green", "blue", "white", "yellow", "grey"],
        "the person in the {v} house",
        "lives in the {v} house",
        "does not live in the {v} house",
    ),
    (
        ["cat", "dog", "parrot", "rabbit", "turtle", "goat"],
        "the owner of the {v}",
        "owns the {v}",
        "does not own the {v}",
    ),
    (["tea", "coffee", "milk", "juice", "water", "cocoa"], "the {v} drinker", "drinks {v}", "does not drink {v}"),
    (
        ["baker", "doctor", "pilot", "farmer", "teacher", "lawyer"],
        "the {v}",
        "is the {v}",
        "is not the {v}",
    ),
    (["chess", "tennis", "golf", "rowing", "judo", "darts"], "the {v} player", "plays {v}", "does not play {v}"),
]
CATEGORY_NAMES = ["name", "house colour", "pet", "drink", "job", "sport"]
# Clue relations on house positions p (of a) and q (of b); unary ones compare p with the number k.
RELATIONS: dict[str, Callable[[int, int], bool]] = {
    "same": lambda p, q: p == q,
    "not_same": lambda p, q: p != q,
    "directly_left": lambda p, q: p + 1 == q,
    "left": lambda p, q: p < q,
    "next": lambda p, q: abs(p - q) == 1,
    "at": lambda p, k: p == k,
    "not_at": lambda p, k: p != k,
}
UNARY = ("at", "not_at")
Clue = tuple[str, int, int]  # (relation, item a, item b or house k); item = category * houses + value


@dataclass(frozen=True)
class Grid:
    houses: int
    clues: tuple[Clue, ...]


def grid_solutions(g: Grid, limit: int = 2) -> list[list[int]]:
    """Up to `limit` solutions as position per item, by propagation and branching on the smallest domain."""
    n = g.houses
    items = n * n

    def propagate(dom: list[int]) -> bool:
        changed = True
        while changed:
            changed = False
            for rel, a, b in g.clues:
                f = RELATIONS[rel]
                if rel in UNARY:
                    new = sum(1 << p for p in range(n) if (dom[a] >> p) & 1 and f(p, b))
                    if new != dom[a]:
                        dom[a], changed = new, True
                    continue
                for x, y, flipped in ((a, b, False), (b, a, True)):
                    new = sum(
                        1 << p
                        for p in range(n)
                        if (dom[x] >> p) & 1
                        and any((dom[y] >> q) & 1 and (f(q, p) if flipped else f(p, q)) for q in range(n))
                    )
                    if new != dom[x]:
                        dom[x], changed = new, True
            for cat in range(n):
                members = range(cat * n, cat * n + n)
                for m in members:
                    if dom[m] == 0:
                        return False
                    if dom[m] & (dom[m] - 1) == 0:  # decided: no one else in the category may live there
                        for o in members:
                            if o != m and dom[o] & dom[m]:
                                dom[o] &= ~dom[m]
                                changed = True
                for p in range(n):
                    holders = [m for m in members if (dom[m] >> p) & 1]
                    if not holders:
                        return False
                    if len(holders) == 1 and dom[holders[0]] != 1 << p:
                        dom[holders[0]], changed = 1 << p, True
        return True

    found: list[list[int]] = []

    def search(dom: list[int]) -> None:
        if not propagate(dom):
            return
        open_items = [m for m in range(items) if dom[m] & (dom[m] - 1)]
        if not open_items:
            found.append([dom[m].bit_length() - 1 for m in range(items)])
            return
        m = min(open_items, key=lambda x: bin(dom[x]).count("1"))
        for p in range(n):
            if (dom[m] >> p) & 1:
                child = list(dom)
                child[m] = 1 << p
                search(child)
                if len(found) >= limit:
                    return

    search([(1 << n) - 1] * items)
    return found


def true_clue(rng: random.Random, solution: list[int], n: int) -> Clue:
    """A random clue that holds in the solution."""
    while True:
        rel = rng.choice(["same", "same", "not_same", "directly_left", "left", "next", "next", "at", "not_at"])
        a = rng.randrange(n * n)
        if rel in UNARY:
            k = rng.randrange(n)
            if RELATIONS[rel](solution[a], k):
                return (rel, a, k)
            continue
        b = rng.randrange(n * n)
        if a // n != b // n and RELATIONS[rel](solution[a], solution[b]):
            return (rel, a, b)


def logic_grid(rng: random.Random, n: int) -> Problem:
    solution = [p for _ in range(n) for p in rng.sample(range(n), n)]  # position of value v of category c
    clues: list[Clue] = []
    while len(grid_solutions(Grid(n, tuple(clues)))) > 1:
        clue = true_clue(rng, solution, n)
        if clue not in clues:
            clues.append(clue)
    # Drop clues that the others already imply, in random order, so that no clue is redundant: a harder puzzle.
    for clue in rng.sample(clues, len(clues)):
        rest = [c for c in clues if c != clue]
        if len(grid_solutions(Grid(n, tuple(rest)))) == 1:
            clues = rest
    puzzle = Grid(n, tuple(rng.sample(clues, len(clues))))
    (found,) = grid_solutions(puzzle)
    assert found == solution
    asked = rng.sample(range(n * n), 4)
    answer = int("".join(str(solution[m] + 1) for m in asked))
    return Problem(f"grid_{n}", grid_question(puzzle, asked), answer, f"{len(clues)} clues")


def phrase(n: int, item: int, form: int) -> str:
    """form 1: noun phrase, 2: predicate, 3: negated predicate."""
    cat, val = divmod(item, n)
    values, *templates = CATEGORIES[cat]
    return templates[form - 1].format(v=values[val])


def clue_text(n: int, clue: Clue) -> str:
    rel, a, b = clue
    subject = phrase(n, a, 1)
    if rel == "at":
        text = f"{subject} lives in house {b + 1}."
    elif rel == "not_at":
        text = f"{subject} does not live in house {b + 1}."
    elif rel == "same":
        text = f"{subject} {phrase(n, b, 2)}."
    elif rel == "not_same":
        text = f"{subject} {phrase(n, b, 3)}."
    elif rel == "directly_left":
        text = f"{subject} lives directly to the left of {phrase(n, b, 1)}."
    elif rel == "left":
        text = f"{subject} lives somewhere to the left of {phrase(n, b, 1)}."
    else:
        assert rel == "next", rel
        text = f"{subject} and {phrase(n, b, 1)} live next to each other."
    return text[0].upper() + text[1:]


def grid_question(g: Grid, asked: list[int]) -> str:
    n = g.houses
    lines = [
        f"{n} houses stand in a row, numbered 1 to {n} from left to right. One person lives in each house. "
        f"Each person has exactly one of each of the following, and no two people share any of them:",
        "",
    ]
    for cat in range(n):
        lines.append(f"- {CATEGORY_NAMES[cat]}: " + ", ".join(CATEGORIES[cat][0][:n]))
    lines += [
        "",
        '"Directly to the left of" means in the house with the number one lower; "somewhere to the left of" means '
        'in any house with a lower number; "next to each other" means in houses whose numbers differ by one.',
        "",
        "Clues:",
    ]
    lines += [f"{i}. {clue_text(n, c)}" for i, c in enumerate(g.clues, 1)]
    who = ", ".join(phrase(n, m, 1) for m in asked)
    lines += [
        "",
        f"The puzzle has exactly one solution. In which houses do these four live: {who}? Write the four house "
        f"numbers in this order, one after another, as one 4-digit number. {NO_CODE}",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- knapsack


def knapsack_best(items: list[tuple[int, int]], capacity: int) -> int:
    """Largest total value with total weight at most capacity; items are (weight, value), each used at most once."""
    best = [0] * (capacity + 1)
    for w, v in items:
        for c in range(capacity, w - 1, -1):
            best[c] = max(best[c], best[c - w] + v)
    return best[capacity]


def knapsack_greedy(items: list[tuple[int, int]], capacity: int) -> int:
    """Take items by value per weight, skipping those that no longer fit: the answer a quick solver may give."""
    total, left = 0, capacity
    for w, v in sorted(items, key=lambda x: (-x[1] / x[0], x[0])):
        if w <= left:
            left -= w
            total += v
    return total


def knapsack(rng: random.Random, n: int) -> Problem:
    while True:
        # Values close to weights (strongly correlated instances): every item has about the same value per kilogram,
        # so no simple rule finds the best set and the solver must search.
        items = [(w, w + rng.randint(1, 9)) for w in (rng.randint(8, 45) for _ in range(n))]
        capacity = sum(w for w, _ in items) // 2
        best, greedy = knapsack_best(items, capacity), knapsack_greedy(items, capacity)
        if greedy < best:
            break
    lines = [
        f"There are {n} items, each with a weight and a value. Choose some of them, each at most once, so that their "
        f"total weight is at most {capacity} and their total value is as large as possible.",
        "",
    ]
    lines += [f"Item {i}: weight {w}, value {v}" for i, (w, v) in enumerate(items, 1)]
    lines += ["", f"What is the largest possible total value? {NO_CODE}"]
    return Problem(f"knapsack_{n}", "\n".join(lines), best, f"capacity {capacity}, greedy by value per weight {greedy}")


# ---------------------------------------------------------------- colourings


def colourings(n: int, edges: list[tuple[int, int]], colours: int = 3) -> int:
    """Proper colourings of vertices 0..n-1, by colouring them in order and keeping only the colours of vertices
    that still have an uncoloured neighbour (a frontier table)."""
    adjacent = [{b for a, b in edges if a == v} | {a for a, b in edges if b == v} for v in range(n)]
    last = [max([v, *adjacent[v]]) for v in range(n)]  # after this vertex is coloured, v's colour no longer matters
    table: dict[tuple[tuple[int, int], ...], int] = {(): 1}
    for v in range(n):
        new: dict[tuple[tuple[int, int], ...], int] = {}
        for state, count in table.items():
            taken = {c for u, c in state if u in adjacent[v]}
            for c in range(colours):
                if c in taken:
                    continue
                key = tuple(sorted((u, cu) for u, cu in (*state, (v, c)) if last[u] > v))
                new[key] = new.get(key, 0) + count
        table = new
    return sum(table.values())


def connected(n: int, edges: list[tuple[int, int]]) -> bool:
    seen, todo = {0}, [0]
    while todo:
        v = todo.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == v and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return len(seen) == n


def colour(rng: random.Random, n: int) -> Problem:
    while True:
        # Plant a 3-colouring so that at least one exists, and join only vertices of different planted colours.
        planted = [rng.randrange(3) for _ in range(n)]
        pairs = [(a, b) for a in range(n) for b in range(a + 1, n) if planted[a] != planted[b]]
        edges = sorted(rng.sample(pairs, min(len(pairs), round(1.5 * n))))
        degrees = sorted(sum(v in e for e in edges) for v in range(n))
        if connected(n, edges) and len(set(degrees)) > 2:
            break
    answer = colourings(n, edges)
    text = ", ".join(f"{a + 1}–{b + 1}" for a, b in edges)
    question = (
        f"A graph has the vertices 1 to {n} and these {len(edges)} edges: {text}.\n\n"
        f"In how many ways can every vertex be coloured red, green or blue so that the two ends of every edge get "
        f"different colours? Two colourings count as different if any vertex gets a different colour (renaming the "
        f"colours gives a different colouring). {NO_CODE}"
    )
    return Problem(f"colour_{n}", question, answer, f"{len(edges)} edges, planted 3-colouring")


FAMILIES: dict[str, Callable[[random.Random], Problem]] = {
    "killer_4": lambda rng: killer(rng, 4),
    "killer_6": lambda rng: killer(rng, 6),
    "killer_9": lambda rng: killer(rng, 9),
    "grid_4": lambda rng: logic_grid(rng, 4),
    "grid_5": lambda rng: logic_grid(rng, 5),
    "grid_6": lambda rng: logic_grid(rng, 6),
    "knapsack_12": lambda rng: knapsack(rng, 12),
    "knapsack_20": lambda rng: knapsack(rng, 20),
    "knapsack_30": lambda rng: knapsack(rng, 30),
    "colour_8": lambda rng: colour(rng, 8),
    "colour_12": lambda rng: colour(rng, 12),
    "colour_16": lambda rng: colour(rng, 16),
}


def draw(family: str, seed: int) -> Problem:
    """The same family and seed give the same problem on every machine."""
    return FAMILIES[family](random.Random(f"{family}-{seed}"))
