"""The pitch both drawings share. It stands upright: the team attacks upwards."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Arc, Rectangle

GROUND, LINES, INK, QUIET = "#161616", "#565656", "#f2f2f2", "#a8a8a8"
SLOW_TO_FAST = LinearSegmentedColormap.from_list("ball", ["#4f7fc4", "#8fc9b9", "#f6e7a6"])
SOURCE = "Data: IMPECT open data, Bundesliga 2023/24"


def upright(x, y):
    """Pitch metres (x towards goal, y from the left touchline) to the drawing."""
    return np.asarray(y), np.asarray(x)


def draw(title, subtitle):
    fig, ax = plt.subplots(figsize=(6.2, 9.6), facecolor=GROUND)
    fig.subplots_adjust(left=0.06, right=0.94, top=0.875, bottom=0.05)
    ax.set(xlim=(-1, 69), ylim=(-1, 106), aspect="equal")
    ax.axis("off")
    box = dict(fill=False, edgecolor=LINES, linewidth=1, zorder=1)
    ax.add_patch(Rectangle((0, 0), 68, 105, **box))
    ax.plot([0, 68], [52.5, 52.5], color=LINES, linewidth=1, zorder=1)
    ax.add_patch(plt.Circle((34, 52.5), 9.15, **box))
    for goal, inside in ((0, 1), (105, -1)):
        for wide, deep in ((40.32, 16.5), (18.32, 5.5)):
            ax.add_patch(Rectangle((34 - wide / 2, goal), wide, inside * deep, **box))
        ax.add_patch(Arc((34, goal + inside * 11), 18.3, 18.3, angle=90 * inside, theta1=-53, theta2=53,
                         color=LINES, linewidth=1, zorder=1))
    fig.text(0.075, 0.964, title, color=INK, fontsize=17, fontweight="bold", va="center")
    fig.text(0.075, 0.943, subtitle, color=QUIET, fontsize=10.5, va="top", linespacing=1.45)
    fig.text(0.075, 0.03, SOURCE, color=QUIET, fontsize=9, va="center")
    return fig, ax


def save(fig, path):
    path.parent.mkdir(exist_ok=True)
    fig.savefig(path, dpi=160, facecolor=GROUND)
    plt.close(fig)
    print("saved", path)
