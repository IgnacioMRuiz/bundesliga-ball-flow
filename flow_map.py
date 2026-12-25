"""Draw a team's season as a wind map.

    python flow_map.py bayern
    python flow_map.py stuttgart --phase won
    python flow_map.py leverkusen --player "Granit Xhaka"

The lines follow the ball, a thicker line carries more of it and the colour is its speed.
"""
import argparse
from pathlib import Path

import numpy as np

import flow
import pitch

WORDS = {None: "Open play", "possession": "Settled possession", "won": "After winning the ball", "second": "Second balls"}
MIN_PLAYER = 400  # movements a player needs before a season map of them means anything


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("team")
    ask.add_argument("--phase", choices=flow.PHASES)
    ask.add_argument("--player")
    a = ask.parse_args()

    squad, team = flow.find_team(a.team)
    moves = flow.movements(flow.load())
    moves = moves[moves.team == squad]
    title, smooth = team, 2.2
    if a.player:
        moves = moves[moves.player.map(flow.names("players")) == a.player]
        title, smooth = f"{a.player}, {team}", 4.5
    if a.phase:
        moves, smooth = moves[moves.phase == flow.PHASES[a.phase]], max(smooth, 3.0)
    if len(moves) < MIN_PLAYER:
        raise SystemExit(f"Only {len(moves)} movements: too few to draw.")

    direction, volume, speed = flow.field(moves, smooth)
    metres, gained = flow.reading(moves)
    fig, ax = pitch.draw(title, f"{WORDS[a.phase]}, Bundesliga 2023/24\n"
                         f"{metres:,.0f} metres of ball a match, {gained:.1f} of every 10 upfield")
    along, across = (np.arange(flow.NX) + 0.5) * flow.CELL, (np.arange(flow.NY) + 0.5) * flow.CELL
    lines = ax.streamplot(across, along, (np.sin(direction) * volume).T, (np.cos(direction) * volume).T,
                          color=speed.T, linewidth=0.3 + 2.2 * np.nan_to_num(volume).T, cmap=pitch.SLOW_TO_FAST,
                          density=2.2, arrowsize=0.7, zorder=2)
    lines.lines.set_capstyle("round")
    lines.lines.set_clim(*np.nanpercentile(speed, [5, 95]))
    bar = fig.colorbar(lines.lines, cax=fig.add_axes([0.66, 0.027, 0.26, 0.008]), orientation="horizontal")
    bar.outline.set_visible(False)
    bar.ax.tick_params(colors=pitch.QUIET, labelsize=8, length=0)
    fig.text(0.645, 0.03, "m/s", color=pitch.QUIET, fontsize=9, ha="right", va="center")
    name = "_".join(filter(None, [a.team, a.player, a.phase])).lower().replace(" ", "_")
    pitch.save(fig, Path(__file__).resolve().parent / "output" / f"flow_{name}.png")


if __name__ == "__main__":
    main()
