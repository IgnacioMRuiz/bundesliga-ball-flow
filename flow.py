"""Where a team takes the ball, measured like wind: events in, one direction, volume and speed per area of the pitch out.

Open play only. Passes and runs with the ball count, in three phases: settled possession, after winning the ball, and
second balls. Coordinates are in metres and every team attacks towards x = 105.
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

DATA = Path(os.environ.get("FLOW_DATA", Path(__file__).resolve().parent / "data"))
SEASON = 743  # Impect's id for the Bundesliga 2023/24
LENGTH, WIDTH = 105.0, 68.0
PHASES = {"possession": "IN_POSSESSION", "won": "ATTACKING_TRANSITION", "second": "SECOND_BALL"}

CELL = 2.0           # metres
NX, NY = 53, 34      # cells along and across the pitch
BINS = 12            # directions, 30 degrees each
STEP = 0.5           # a movement is walked in steps of this many metres
MIN_MOVEMENTS = 5    # an area crossed by fewer movements stays empty, so no single action can be read off a map

COLUMNS = ["match", "order", "team", "player", "receiver", "action", "completed", "phase", "sequence", "duration",
           "x", "y", "end_x", "end_y"]


def names(kind):
    """id -> name, for "squads" or "players"."""
    rows = json.loads((DATA / kind / f"{kind}_{SEASON}.json").read_text(encoding="utf8"))
    return {r["id"]: r["name"] if kind == "squads" else r["commonname"] for r in rows}


def find_team(text):
    """The one squad whose name contains the text: "bayern" -> (id, "FC Bayern München")."""
    found = [(i, n) for i, n in names("squads").items() if text.lower() in n.lower()]
    if len(found) != 1:
        raise SystemExit(f'"{text}" matches {[n for _, n in found] or "no team"}. Teams: {sorted(names("squads").values())}')
    return found[0]


def read_match(path):
    match, rows = int(path.stem.split("_")[-1]), []
    for e in json.loads(path.read_text(encoding="utf8")):
        start = (e["start"] or {}).get("adjCoordinates") or {}
        end = (e["end"] or {}).get("adjCoordinates") or {}
        to = (e["pass"] or {}).get("receiver") or {}
        rows.append((match, e["index"], e["squadId"], (e["player"] or {}).get("id"),
                     to.get("playerId") if to.get("type") == "TEAMMATE" else None,
                     e["actionType"], e["result"] == "SUCCESS", e["phase"], e["sequenceIndex"], e["duration"],
                     start.get("x"), start.get("y"), end.get("x"), end.get("y")))
    return rows


def load():
    """Every event of the season, one row each. The first call reads the 306 files and keeps the table in ./data."""
    table = DATA / "events.parquet"
    if not table.exists():
        files = sorted((DATA / "events").glob("*.json"))
        if not files:
            raise SystemExit("No events found. Run download.py first.")
        with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
            rows = [r for part in pool.map(read_match, files, chunksize=6) for r in part]
        d = pd.DataFrame(rows, columns=COLUMNS)
        # from the centre spot to the corner on the attacking team's left of its own goal line
        d["x"], d["end_x"] = d.x + LENGTH / 2, d.end_x + LENGTH / 2
        d["y"], d["end_y"] = WIDTH / 2 - d.y, WIDTH / 2 - d.end_y
        d.sort_values(["match", "order"], ignore_index=True).to_parquet(table)
    return pd.read_parquet(table)


def movements(events):
    """Passes and runs with the ball in open play, without the ones too short, too long in time or too fast to be real."""
    d = events[events.action.isin(["PASS", "DRIBBLE"]) & events.phase.isin(PHASES.values())].dropna(subset=["x", "end_x"])
    d = d.assign(dx=d.end_x - d.x, dy=d.end_y - d.y)
    d["metres"] = np.hypot(d.dx, d.dy)
    d = d[(d.metres >= 1) & (d.duration > 0.15) & (d.duration < 12)]
    d = d.assign(speed=d.metres / d.duration)
    return d[d.speed < 40]


def walk(moves):
    """Cut every movement into half-metre steps: which movement each step belongs to, its cell and its length."""
    n = np.maximum(1, np.ceil(moves.metres.to_numpy() / STEP).astype(int))
    who = np.repeat(np.arange(len(n)), n)
    along = (np.arange(len(who)) - np.repeat(np.cumsum(n) - n, n) + 0.5) / n[who]
    cx = ((moves.x.to_numpy()[who] + moves.dx.to_numpy()[who] * along) / CELL).astype(int).clip(0, NX - 1)
    cy = ((moves.y.to_numpy()[who] + moves.dy.to_numpy()[who] * along) / CELL).astype(int).clip(0, NY - 1)
    return who, cx, cy, (moves.metres.to_numpy() / n)[who]


def crossings(who, cx, cy):
    """How many different movements go through each cell or one of the eight around it."""
    wide, tall = NX + 2, NY + 2  # one cell of margin on each side
    seen = np.unique(who * (wide * tall) + (cy + 1) * wide + cx + 1)
    around = np.array([j * wide + i for j in (-1, 0, 1) for i in (-1, 0, 1)])
    seen = np.unique((seen[:, None] + around).ravel())
    return np.bincount(seen % (wide * tall), minlength=wide * tall).reshape(tall, wide)[1:-1, 1:-1]


def field(moves, smooth=2.2):
    """Per cell: the main direction (radians, 0 = towards goal), the volume (0 to 1) and the speed (metres a second).

    The main direction is the busiest window of three neighbouring bins, averaged by the metres in each. An average over
    every direction would point nowhere in the areas where a team plays both ways.
    """
    who, cx, cy, metres = walk(moves)
    angle = np.arctan2(moves.dy, moves.dx).to_numpy()
    towards = np.round(angle / (2 * np.pi / BINS)).astype(int) % BINS
    travel = np.bincount((cy * NX + cx) * BINS + towards[who], weights=metres, minlength=NY * NX * BINS).reshape(NY, NX, BINS)
    rush = np.bincount(cy * NX + cx, weights=metres * moves.speed.to_numpy()[who], minlength=NY * NX).reshape(NY, NX)
    blur = lambda grid: gaussian_filter(grid, smooth / CELL, mode="nearest")
    travel = np.stack([blur(travel[..., b]) for b in range(BINS)], axis=2)
    total = travel.sum(axis=2)

    window = travel + np.roll(travel, 1, axis=2) + np.roll(travel, -1, axis=2)
    near = (window.argmax(axis=2)[..., None] + np.array([-1, 0, 1])) % BINS
    weight, turn = np.take_along_axis(travel, near, axis=2), near * 2 * np.pi / BINS
    direction = np.arctan2((np.sin(turn) * weight).sum(axis=2), (np.cos(turn) * weight).sum(axis=2))
    volume = np.sqrt(np.clip(total / np.percentile(total, 98), 0, 1))
    speed = blur(rush) / np.maximum(total, 1e-9)

    empty = crossings(who, cx, cy) < MIN_MOVEMENTS
    return tuple(np.where(empty, np.nan, a) for a in (direction, volume, speed))


def reading(moves):
    """Metres the ball travels in a match, and how many of every ten take it closer to the other end."""
    return moves.metres.sum() / moves.match.nunique(), 10 * moves.dx.sum() / moves.metres.sum()
