# Where does your opponent go up the pitch?

A Bundesliga team moves the ball about 700 times a match. Draw a whole season of that on one pitch and you get a solid block of
lines. This code turns it into two things a coach can read: a map of where the ball goes from each area, and a list of the
passing routes a team repeats most, with names.

**Read the article, with the moving maps:** https://ignaciomolina.pages.dev/flow

| The map | The routes |
|---|---|
| ![Bayern's 2023/24 season as a wind map](images/flow_bayern.png) | ![Stuttgart's most repeated four-player route](images/chain_stuttgart_1.png) |

## Run it

```sh
pip install -r requirements.txt
python download.py                                      # Impect's open data, 306 matches
python flow_map.py bayern
python flow_map.py leverkusen --player "Granit Xhaka" --phase won
python chains.py stuttgart --players 4 --draw 1
```

The first map or list reads all the events and takes about half a minute. After that the table stays on disk. Drawings go to `output/`.

## The map

Every pass and every run with the ball in open play is cut into half-metre steps, and each step adds its length to the 2 metre
square it crosses. A long pass therefore counts everywhere it goes through, not only where it was hit.

Each square keeps twelve directions apart and shows the busiest one, together with its two neighbours. Averaging all of them
would leave an arrow pointing nowhere in the areas where a team plays to both sides. Thicker lines carry more ball, and the
colour is the speed of the ball.

`--phase` takes `possession` (settled possession), `won` (after winning the ball) or `second` (second balls). Set pieces are out.

## The routes

A chain is completed passes in a row, with nobody else touching the ball in between, that leave it at least 15 metres closer to
the other end. It has as many players as it takes, and the same player can appear twice. The list keeps chains seen five
times or more in at least three matches.

Two things to know before quoting a number. A pass can count in a short chain and in a longer one, so the counts do not
add up. And the data does not mark as completed the passes received under heavy pressure, so those are missing.

## The files

| File | What it does |
|---|---|
| `download.py` | Gets the open data. |
| `flow.py` | Reads the events and works out direction, volume and speed for each square. |
| `flow_map.py` | Draws the map of a team or a player. |
| `chains.py` | Finds, ranks and draws the passing routes. |
| `pitch.py` | The pitch both drawings share. |

## Data and credits

Data: [IMPECT open data](https://github.com/ImpectAPI/open-data), Bundesliga 2023/24. It is free for non-commercial use under
IMPECT's own terms, which only allow publishing aggregated results. That is why no event data is kept in this repository and why
a square crossed by fewer than five movements stays empty.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ImpectAPI/open-data/main/img/impect_logo_white.svg">
  <img src="https://raw.githubusercontent.com/ImpectAPI/open-data/main/img/impect_logo_black.svg" alt="IMPECT" height="36">
</picture>

The idea of drawing possession like wind comes from [possession-flow](https://github.com/opengoalapp/football-blueprints/tree/main/possession-flow)
by opengoalapp. The split by phase and by player, the passing routes and the code are mine.
