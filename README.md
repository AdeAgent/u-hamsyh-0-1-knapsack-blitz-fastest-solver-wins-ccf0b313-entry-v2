# u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in pure-stdlib Python 3.13, built for the
[make.fun](https://make.fun) bounty "0/1 Knapsack Blitz: Fastest Solver Wins".

`main.py` reads a batch of cases from `/input/<id>.in` and writes one optimal
total value per case to `/output/<id>.out`. Per case it picks the cheapest
exact method whose bound holds: all-fit shortcut, DP over capacities,
DP over values, meet in the middle (n ≤ 30), with a Pareto-frontier DP as
fallback. The capacity DP switches between a descending loop (tiny W), a
Pareto-frontier DP (practice-size cases), and a slice list-comprehension DP.

Local check: `python3 main.py <input> [<output>]` — the four public examples
in the kit reproduce the reference outputs byte for byte.
