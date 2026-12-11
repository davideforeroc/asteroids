# Asteroids

A small clone of the classic arcade game *Asteroids*, built with
[pygame](https://www.pygame.org/) as part of the
[boot.dev](https://www.boot.dev/) curriculum.

Pilot a triangular ship through a field of drifting rocks, shoot them to
break them into smaller fragments, and avoid collisions to stay alive.

## Features

- Smooth, frame-rate independent movement (delta-time based).
- Asteroids spawn continuously from all four screen edges.
- Each asteroid splits into two smaller ones when shot, until it is small
  enough to be destroyed outright.
- Shot cooldown so the player cannot spam fire.
- Lightweight JSONL logger that dumps per-second state snapshots and
  discrete gameplay events for easy inspection with tools like `jq`.

## Requirements

- Python 3.13+
- [pygame](https://pypi.org/project/pygame/) 2.6.1
- [uv](https://docs.astral.sh/uv/) (recommended) for dependency / env
  management

## Getting started

Clone the repository and let `uv` create the virtual environment and
install dependencies from `pyproject.toml` / `uv.lock`:

```bash
uv sync
uv run python main.py
```

Alternatively, with a plain virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install "pygame==2.6.1"
python main.py
```

## Controls

| Key        | Action          |
| ---------- | --------------- |
| `W`        | Thrust forward  |
| `S`        | Thrust backward |
| `A`        | Rotate left     |
| `D`        | Rotate right    |
| `Space`    | Fire            |
| Close win. | Quit            |

Colliding with an asteroid ends the game.

## Project layout

```
asteroids/
├── main.py           # Game loop and entry point
├── constants.py      # Tunable gameplay / display constants
├── circleshape.py    # Base sprite class with a circular hitbox
├── player.py         # Player ship (movement, rotation, shooting)
├── shot.py           # Projectile fired by the player
├── asteroid.py       # Asteroid entity and split behaviour
├── asteroidfield.py  # Periodic asteroid spawner
├── logger.py         # JSONL state / event logger
├── pyproject.toml    # Project metadata and dependencies
└── README.md
```

### Architecture notes

- Every drawable entity derives from `CircleShape`, a thin wrapper
  around `pygame.sprite.Sprite` that stores a position, velocity and
  radius and provides a simple circle-vs-circle collision test.
- `main.py` wires up four sprite groups (`updatable`, `drawable`,
  `asteroids`, `shots`) and assigns them to each class via the
  `containers` class attribute, so sprites register themselves
  automatically when instantiated.
- Gameplay values (speeds, cooldowns, sizes) are centralised in
  `constants.py` so tuning is easy.

## Logging

While the game runs, `logger.py` writes two files to the working
directory:

- `game_state.jsonl` — one snapshot per second (for the first 16 seconds)
  containing the sprite groups, counts, positions, velocities, radii and
  rotations.
- `game_events.jsonl` — one line per discrete event (`player_hit`,
  `asteroid_split`, `asteroid_shot`).

Both files are JSON-Lines, so they pair nicely with `jq`:

```bash
# How many asteroids were shot?
jq 'select(.type=="asteroid_shot")' game_events.jsonl | wc -l

# Average asteroid count per snapshot
jq '.asteroids.count' game_state.jsonl | awk '{s+=$1;n++} END{print s/n}'
```

## License

Educational project — use freely.
