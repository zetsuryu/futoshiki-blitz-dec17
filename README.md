# Futoshiki Blitz: Fastest Inequality Grid Solver

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/zetsuryu/futoshiki-blitz-dec17/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/zetsuryu/futoshiki-blitz-dec17/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for the make.fun bounty
[Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/c/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989).

`main.py` is a pure-stdlib Python 3 solver. It reads a batch of
Futoshiki puzzles (grid size 4–8, up to 32 puzzles) from
`/input/<id>.in` and writes the solved grids to `/output/<id>.out`;
run by hand without `/input`, it reads stdin and writes stdout.

Each cell keeps a bitmask domain of possible values. A work queue
propagates every domain shrink: singleton cells clear their value
from row/column peers, and each inequality `a < b` cuts values
`<= min(a)` out of `b` and values `>= max(b)` out of `a`, so bounds
travel through empty cells along inequality chains. Search branches
on the smallest remaining domain (MRV), values in increasing order,
which keeps the run deterministic.

```sh
python3 main.py < sample.txt
```
