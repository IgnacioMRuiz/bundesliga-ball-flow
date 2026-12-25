"""The passing routes a team repeats most, with names.

    python chains.py bayern
    python chains.py freiburg --players 4 --draw 1

A chain is completed open-play passes in a row, with nobody else touching the ball in between, that leave it at least
15 metres closer to the other end. It has as many players as it takes, and a player can appear twice (a one-two).
Every stretch of a longer move counts, so the same pass can be part of several chains: the counts do not add up.
"""
import argparse
import collections
from pathlib import Path

import numpy as np

import flow
import pitch

GAIN = 15                # metres closer to the other end
TIMES, MATCHES = 5, 3    # a chain is listed from this many times, in this many matches


def runs(events):
    """Completed open-play passes in a row where each receiver plays the next one."""
    d = events[["match", "team", "player", "receiver", "action", "completed", "phase", "sequence", "x", "y", "end_x", "end_y"]]
    d = d.astype({"player": "Int64", "receiver": "Int64"}).astype(object).where(d.notna(), None)
    run, phases = [], set(flow.PHASES.values())
    for e in d.itertuples(index=False):
        same = run and e.match == run[-1].match and e.sequence == run[-1].sequence and e.player == run[-1].receiver
        if same and e.action in ("RECEPTION", "DRIBBLE"):
            continue  # the receiver controls the ball or runs with it
        good = e.action == "PASS" and e.completed and e.phase in phases and e.receiver is not None
        if run and not (good and same and e.team == run[-1].team):
            yield run
            run = []
        if good:
            run.append(e)
    if run:
        yield run


def chains(events, squad):
    """players -> (times, matches, metres gained, average route), the most repeated first."""
    routes, days = collections.defaultdict(list), collections.defaultdict(set)
    played = events.match.isin(events.match[events.team == squad].unique())
    for run in runs(events[played]):
        if run[0].team != squad:
            continue
        for i in range(len(run)):
            for j in range(i, len(run)):
                if round(run[j].end_x - run[i].x, 6) >= GAIN:  # rounded, so that 15 metres exactly counts
                    who = (run[i].player, *(e.receiver for e in run[i:j + 1]))
                    routes[who].append([(e.x, e.y, e.end_x, e.end_y) for e in run[i:j + 1]])
                    days[who].add(run[i].match)
    kept = {}
    for who, r in routes.items():
        if len(r) >= TIMES and len(days[who]) >= MATCHES:
            mean = np.mean(r, axis=0)
            kept[who] = (len(r), len(days[who]), mean[-1][2] - mean[0][0], mean)
    return dict(sorted(kept.items(), key=lambda c: (-c[1][0], -c[1][1], -c[1][2])))


def draw(who, chain, team, path):
    times, matches, metres, route = chain
    fig, ax = pitch.draw(" → ".join(n.split()[-1] for n in who),
                         f"{team}, 2023/24\n{times} times in {matches} matches, {metres:.0f} metres upfield on average")
    for k, (x, y, end_x, end_y) in enumerate(route):
        ax.annotate("", xy=pitch.upright(end_x, end_y), xytext=pitch.upright(x, y), zorder=3,
                    arrowprops=dict(arrowstyle="-|>", color="#8fc9b9", linewidth=2.4, shrinkA=0, shrinkB=0, mutation_scale=16))
        if k:  # from where the ball arrived to where the next pass starts
            before = route[k - 1]
            ax.plot(*zip(pitch.upright(before[2], before[3]), pitch.upright(x, y)), color=pitch.QUIET, linewidth=1.2,
                    linestyle=(0, (2, 2)), zorder=2)
    spots = [(route[0][0], route[0][1]), *((r[2], r[3]) for r in route)]
    for name, (x, y) in zip(who, spots):
        side = -1 if y > 34 else 1
        ax.scatter(*pitch.upright(x, y), s=42, color=pitch.INK, zorder=4)
        ax.annotate(name.split()[-1], pitch.upright(x, y), xytext=(9 * side, 0), textcoords="offset points", color=pitch.INK,
                    fontsize=11, ha="left" if side > 0 else "right", va="center", zorder=5)
    pitch.save(fig, path)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("team")
    ask.add_argument("--players", type=int, help="only chains with this many players in them")
    ask.add_argument("--top", type=int, default=10)
    ask.add_argument("--draw", type=int, metavar="N", help="draw the Nth chain of the list")
    a = ask.parse_args()

    squad, team = flow.find_team(a.team)
    who = flow.names("players")
    found = [([who[p] for p in k], v) for k, v in chains(flow.load(), squad).items() if a.players in (None, len(k))]
    print(f"{team}: {len(found)} chain{"s" * (len(found) != 1)}\n")
    for rank, (players, (times, matches, metres, _)) in enumerate(found[:a.top], 1):
        print(f"{rank:>3}. {' > '.join(players)}: {times} times in {matches} matches, {metres:.0f} m")
    if a.draw:
        if not 1 <= a.draw <= len(found):
            raise SystemExit(f"There is no chain number {a.draw}.")
        draw(*found[a.draw - 1], team, Path(__file__).resolve().parent / "output" / f"chain_{a.team}_{a.draw}.png".lower())


if __name__ == "__main__":
    main()
