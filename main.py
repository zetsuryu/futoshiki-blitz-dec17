"""Futoshiki Blitz solver.

Reads a batch of Futoshiki puzzles and writes the solved grids.
In grading, the batch is the single file /input/<id>.in and the answer
goes to /output/<id>.out.  Run by hand with no /input directory, it
reads standard input and writes standard output instead.

Method: one bitmask domain per cell.  A work queue propagates every
domain shrink: a singleton removes its value from row/column peers,
and an inequality a < b cuts values <= min(a) out of b and values
>= max(b) out of a, so bounds travel through empty cells along
inequality chains.  Whenever the queue drains, rows and columns that
changed are scanned for hidden singles (a value that fits in only
one cell of the unit), which are assigned and propagated in turn.
Search branches on the smallest domain larger than one (MRV, ties
broken by inequality degree), trying values in increasing order.
"""

import os
import sys

# Per-N structure cache: peers[i] = row/column neighbours of cell i,
# units = the N rows followed by the N columns, cell_units[i] = the
# (row unit, column unit) indices containing cell i.
_STRUCT = {}


def structure(n):
    got = _STRUCT.get(n)
    if got is not None:
        return got
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    cell_units = tuple((i // n, n + i % n) for i in range(n * n))
    got = (tuple(peers), tuple(units), cell_units)
    _STRUCT[n] = got
    return got


def propagate(dom, peers, less, greater, queue, units, cell_units, full):
    """Shrink domains until fixpoint.  False on a contradiction.

    less[x] lists cells y with x < y; greater[x] lists cells y with
    y < x (so x > y).  When x shrinks, each y in less[x] loses values
    <= min(x) and each y in greater[x] loses values >= max(x).  A
    singleton also clears its value from every row/column peer.
    Units touched by a shrink are marked dirty; when the queue
    drains, dirty units are scanned for hidden singles.
    """
    dirty = bytearray(b"\x01") * len(units)
    inqueue = bytearray(len(dom))
    for x in queue:
        inqueue[x] = 1
    while True:
        while queue:
            x = queue.pop()
            inqueue[x] = 0
            dx = dom[x]
            if dx == 0:
                return False
            if dx & (dx - 1) == 0:  # singleton: clear peers
                for p in peers[x]:
                    dp = dom[p]
                    if dp & dx:
                        dp &= ~dx
                        if dp == 0:
                            return False
                        dom[p] = dp
                        row_u, col_u = cell_units[p]
                        dirty[row_u] = 1
                        dirty[col_u] = 1
                        if not inqueue[p]:
                            inqueue[p] = 1
                            queue.append(p)
            if less[x]:
                # Values <= min(x) cannot sit above x.
                lo_cut = (1 << ((dx & -dx).bit_length())) - 1
                for y in less[x]:
                    dy = dom[y]
                    nd = dy & ~lo_cut
                    if nd != dy:
                        if nd == 0:
                            return False
                        dom[y] = nd
                        row_u, col_u = cell_units[y]
                        dirty[row_u] = 1
                        dirty[col_u] = 1
                        if not inqueue[y]:
                            inqueue[y] = 1
                            queue.append(y)
            if greater[x]:
                # Values >= max(x) cannot sit below x.
                keep_below = (1 << (dx.bit_length() - 1)) - 1
                for y in greater[x]:
                    dy = dom[y]
                    nd = dy & keep_below
                    if nd != dy:
                        if nd == 0:
                            return False
                        dom[y] = nd
                        row_u, col_u = cell_units[y]
                        dirty[row_u] = 1
                        dirty[col_u] = 1
                        if not inqueue[y]:
                            inqueue[y] = 1
                            queue.append(y)
        # Hidden singles in dirty units: a value present in exactly
        # one cell's domain must go there.  once/twice accumulate
        # which values appear in at least one / at least two cells.
        todo = [u for u in range(len(units)) if dirty[u]]
        for u in todo:
            dirty[u] = 0
        for u in todo:
            unit = units[u]
            once = 0
            twice = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
            if once != full:  # some value has nowhere to go
                return False
            if twice == 0:  # unit already fully assigned
                continue
            singles = once & ~twice
            while singles:
                bit = singles & -singles
                singles ^= bit
                for i in unit:
                    if dom[i] & bit:
                        if dom[i] != bit:
                            dom[i] = bit
                            row_u, col_u = cell_units[i]
                            dirty[row_u] = 1
                            dirty[col_u] = 1
                            if not inqueue[i]:
                                inqueue[i] = 1
                                queue.append(i)
                        break
        if not queue:
            return True


def search(dom, peers, less, greater, units, cell_units, full, degree):
    """Return a solved domain list, or None.  dom is already propagated."""
    # MRV: smallest domain with more than one value; ties go to the
    # cell touching the most inequalities.
    best = -1
    best_size = 99
    best_degree = -1
    for i, d in enumerate(dom):
        if d & (d - 1):
            size = d.bit_count()
            if size < best_size or (size == best_size
                                     and degree[i] > best_degree):
                best_size = size
                best_degree = degree[i]
                best = i
    if best < 0:
        return dom
    d = dom[best]
    while d:
        bit = d & -d
        d ^= bit
        child = dom[:]
        child[best] = bit
        if propagate(child, peers, less, greater, [best],
                     units, cell_units, full):
            solved = search(child, peers, less, greater,
                            units, cell_units, full, degree)
            if solved is not None:
                return solved
    return None


def solve_one(nums, pos):
    """Solve the puzzle starting at nums[pos]; return (lines, next_pos)."""
    n = nums[pos]
    k = nums[pos + 1]
    pos += 2
    ncells = n * n
    full = (1 << n) - 1
    dom = [full] * ncells
    for i in range(ncells):
        v = nums[pos + i]
        if v:
            dom[i] = 1 << (v - 1)
    pos += ncells
    less = [[] for _ in range(ncells)]
    greater = [[] for _ in range(ncells)]
    degree = [0] * ncells
    for _ in range(k):
        a = nums[pos] * n + nums[pos + 1]
        b = nums[pos + 2] * n + nums[pos + 3]
        pos += 4
        less[a].append(b)
        greater[b].append(a)
        degree[a] += 1
        degree[b] += 1
    less = [tuple(cells) for cells in less]
    greater = [tuple(cells) for cells in greater]
    peers, units, cell_units = structure(n)
    # Queue givens and inequality endpoints once so bounds propagate
    # through empty cells before any branching.
    queue = [i for i in range(ncells)
             if dom[i] & (dom[i] - 1) == 0 or less[i] or greater[i]]
    if not propagate(dom, peers, less, greater, queue,
                     units, cell_units, full):
        raise ValueError("unsolvable puzzle")
    solved = search(dom, peers, less, greater,
                    units, cell_units, full, degree)
    if solved is None:
        raise ValueError("unsolvable puzzle")
    digits = ("", "1", "2", "3", "4", "5", "6", "7", "8")
    lines = []
    for r in range(n):
        base = r * n
        lines.append(" ".join(digits[solved[base + c].bit_length()]
                               for c in range(n)))
    return lines, pos


def solve_batch(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 1
    out = []
    for _ in range(nums[0]):
        lines, pos = solve_one(nums, pos)
        out.extend(lines)
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = "/input"
    name = None
    if os.path.isdir(in_dir):
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve_batch(data)
        os.makedirs("/output", exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join("/output", out_name), "wb") as fh:
            fh.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve_batch(data))


if __name__ == "__main__":
    main()
