# Rubik's Cube Dynamic Wallpaper

A 3×3 Rubik's Cube engine and **Beginner's Method** solver written in Python, built as the foundation for an automated **Blender** animation and **Windows dynamic wallpaper** where the cube scrambles and solves itself in the background.

---

## Project Goal & Architecture

The project is split into three decoupled phases so each layer stays clean and easy to maintain:

```mermaid
flowchart LR
    A["Phase 1: Python Cube Engine & Solver"] --> B["JSON Run File (scramble + stage moves)"]
    B --> C["Phase 2: Blender 3x3 Rig & Animation"]
    C --> D["Phase 3: Windows Dynamic Wallpaper"]
```

- **Phase 1 (Complete):** Simulate a physically accurate 3×3 cube, generate random scrambles, solve them with the human-style Beginner's Method, print each stage's moves and resulting cube net, verify the solution independently, and export the entire run to JSON.
- **Phase 2 (Planned):** Load the exported JSON inside Blender, animate each face turn and cube rotation (`x`, `y`, `z`) smoothly, and render a seamless looping video (or export the model for real-time playback).
- **Phase 3 (Planned):** Run the animation as a Windows dynamic wallpaper (e.g., pre-rendered MP4/WebM via Lively Wallpaper for low CPU/GPU usage, or a real-time WebGL/Three.js viewer for endless unique scrambles).

---

## Current State

- **Phase 1 is complete and verified.**
  - All 12 face turns (`U`, `L`, `F`, `R`, `B`, `D`, clockwise and counter-clockwise), double turns (`U2`, `U'2`, etc.), whole-cube rotations (`x`, `y`, `z`), and slice moves (`M`, `E`, `S`) are implemented and algebraically verified.
  - The Beginner's Method solver solves arbitrary scrambles from any initial cube orientation, records every stage separately, and keeps whole-cube rotations in the move stream so animations feel natural.
  - **21/21 automated test methods pass**, including 150 random scrambles (lengths 15–34), all 18 single-move scrambles, 7 rotated starting orientations, independent move-replay checks, and JSON export roundtrip verification.
  - A sample exported run is included at [`runs/sample_solve.json`](runs/sample_solve.json).
- **Phase 2 & 3 (Blender & wallpaper) have not started yet.**

---

## Repository Structure

```text
RubikCubeWallpaper/
├── README.md                  # Project documentation
├── RubikCube.py               # Original prototype/reference script (kept untouched)
├── runs/
│   └── sample_solve.json      # Example exported scramble + solve JSON for Blender
└── cube_solver/
    ├── __init__.py            # Package exports
    ├── cube.py                # RubiksCube class, moves, rotations, scrambling, net display
    ├── solver.py              # Beginner's Method solver with stage-by-stage snapshots
    ├── export.py              # JSON serializer for Blender handoff
    ├── main.py                # CLI runner & independent replay verification
    └── test_cube.py           # Unit tests & 150-scramble solver stress tests
```

---

## Setup & Requirements

- **Python 3.10+** (developed and tested on Python 3.12)
- **NumPy** (`pip install numpy`)

```powershell
# Clone and switch to the active feature branch
git clone https://github.com/Akshay-368/RubikCubeDynamicWallpaper.git
cd RubikCubeDynamicWallpaper
git checkout feat/cube-solver
```

---

## How to Run

Run all commands from the repository root (`RubikCubeWallpaper/`):

```powershell
# Random 20-move scramble with numbered stickers (W1..W9, etc.)
python -m cube_solver.main

# Reproducible scramble using a seed
python -m cube_solver.main --seed 42

# Custom scramble length + single-letter colors in console nets
python -m cube_solver.main --scramble-length 25 --colors-only

# Export the scramble + stage-by-stage solve to JSON (for Blender)
python -m cube_solver.main --seed 42 --colors-only --export-json runs/sample_solve.json
```

### CLI Options

| Flag | Default | Description |
| --- | --- | --- |
| `--scramble-length` | `20` | Number of random face turns in the scramble |
| `--seed` | `None` (random) | Optional integer seed for reproducible scrambles |
| `--colors-only` | `False` | Print single-letter color codes (`W`) instead of numbered stickers (`W1`–`W9`) |
| `--export-json` | `None` | Output file path for the JSON handoff file |

---

## How to Test

```powershell
# Run the full test suite (cube engine + solver + JSON export)
python -m unittest cube_solver.test_cube -v

# Run from any directory
python -m unittest discover -s c:\Users\aksha\RubikCubeWallpaper\cube_solver -t c:\Users\aksha\RubikCubeWallpaper -v

# Run only cube engine math tests
python -m unittest cube_solver.test_cube.TestCubeEngine -v

# Run only Beginner's Method solver tests
python -m unittest cube_solver.test_cube.TestBeginnersMethodSolver -v

# Run a single test method
python -m unittest cube_solver.test_cube.TestBeginnersMethodSolver.test_150_random_scrambles -v
```

---

## Code Reference (File by File)

### `cube_solver/__init__.py`
Exposes the package's public API so callers can import directly from `cube_solver`:
- Constants: `FACE_NAMES`, `FACE_COLORS`, `TOP`, `LEFT`, `FRONT`, `RIGHT`, `BACK`, `BOTTOM`
- Classes & functions: `RubiksCube`, `StageResult`, `SolveResult`, `solve_beginners_method`, `export_run_to_json`

### `cube_solver/cube.py`
Core 3×3 cube state machine and move notation utilities.

- **Cube representation:** A `6×3×3` NumPy array of `<U2` strings representing the standard unfolded net (each face viewed from the outside):

  | Index | Face | Notation | Color | Stickers |
  | :---: | --- | :---: | --- | --- |
  | `0` | Top | `U` | White (`W`) | `W1`–`W9` |
  | `1` | Left | `L` | Red (`R`) | `R1`–`R9` |
  | `2` | Front | `F` | Green (`G`) | `G1`–`G9` |
  | `3` | Right | `R` | Orange (`O`) | `O1`–`O9` |
  | `4` | Back | `B` | Blue (`B`) | `B1`–`B9` |
  | `5` | Bottom | `D` | Yellow (`Y`) | `Y1`–`Y9` |

  ```text
            [0: U]
      [1: L][2: F][3: R][4: B]
            [5: D]
  ```

  Stickers keep numbered suffixes (`W1`–`W9`, etc.) so sticker orientation and exact permutations can be inspected and verified; solved checks compare the leading color character (`sticker[0]`).

- **`RubiksCube` class:**
  - `copy()` — returns an independent deep copy.
  - `to_list()` — converts the `6×3×3` array to nested Python lists for JSON serialization.
  - `color(face, row, col)` / `sticker(face, row, col)` / `center_color(face)` — inspect individual cells.
  - `is_face_solved(face_index)` / `is_solved()` — checks whether every sticker matches its face's center color.
  - `is_exact_solved()` — checks exact match against the initial solved array (including sticker numbers `1`–`9`).
  - `_u`, `_d`, `_f`, `_b`, `_r`, `_l` — exact clockwise face turns.
  - `_x`, `_y`, `_z` — whole-cube rotations following WCA conventions (`x` follows `R`, `y` follows `U`, `z` follows `F`).
  - `_m`, `_e`, `_s` — slice moves following WCA conventions (`M = L' R x'`, `E = D' U y'`, `S = F' B z`).
  - `apply_move(move)` / `apply_moves(moves)` — parses and applies single, prime (`'`), and double (`2`, `'2`, `2'`) move tokens.
  - `scramble(length=20, seed=None)` — applies a random sequence of face turns while avoiding redundant consecutive moves on the same face or axis (e.g., `R R'`, `R L R`), and returns the move list.
  - `format_net(colors_only=False)` — renders the cube as an unfolded ASCII net.
- **Standalone helpers:**
  - `parse_move(move)` — parses a token into `(base_move, quarter_turns_cw)`.
  - `invert_move(move)` / `invert_sequence(moves)` — computes exact inverse moves/sequences.

### `cube_solver/solver.py`
Implements the human-style **Beginner's Method** solver without mutating the input cube.

- **Data classes:**
  - `StageResult` — stores `stage` name, `moves` list, `state` snapshot (`6×3×3` nested list), `state_net` (ASCII net), `move_count` property, and `to_dict()`.
  - `SolveResult` — stores `initial_state`, list of `StageResult` objects, `solved` flag, `solved_state`, `all_moves` (flat list), and `total_moves`.
- **Internal helper:** `_MoveRecorder` wraps the working cube copy and records every move applied within each stage.
- **Piece & inspection helpers:**
  - `_find_edge(cube, color_a, color_b)` / `_find_corner(cube, color_a, color_b, color_c)` — locates pieces across all 12 edges and 8 corners.
  - `_middle_layer_solved(cube)` / `_aligned_top_edges(cube)` / `_correctly_positioned_corners(cube)` — checks stage invariants.
- **Main entry point:** `solve_beginners_method(cube, colors_only_nets=False) -> SolveResult`

#### Solving Workflow

| Step | Stage Name | Key Logic / Algorithm |
| :---: | --- | --- |
| 0 | **Orient White to Top** *(if needed)* | Uses `x`/`z` rotations to place the White center on `TOP`. |
| 1 | **White Cross** | Places each White edge into `DF` and inserts into `UF` (`F2` or `D' L' F L`), rotating `y` between sides. |
| 2 | **White Corners (First Layer)** | Brings each White corner to `DFR` and repeats `R' D' R D` until oriented at `UFR`. |
| 3 | **Flip Cube (Yellow on Top)** | Applies `x2` so the solved White layer moves to `BOTTOM` and Yellow is on `TOP`. |
| 4 | **Middle Layer Edges** | Matches non-Yellow top edges to side centers and inserts right (`U R U' R' U' F' U F`) or left (`U' L' U L U F U' F'`). Pops trapped middle edges out when needed. |
| 5 | **Yellow Cross** | Handles Dot, L-shape, and Line states using `F R U R' U' F'`. |
| 6 | **Align Yellow Cross Edges** | Uses Sune (`R U R' U R U2 R'`) + `U` (which swaps `FRONT` and `LEFT`, preserving `BACK` and `RIGHT`). |
| 7 | **Position Yellow Corners** | Uses Niklas (`U R U' L' U R' U' L`), which preserves `UFR` and cycles the other three corners. |
| 8 | **Orient Yellow Corners (Solved)** | Repeats `R' D' R D` on `UFR`, turning only `U` between corners, then finishes with up to one `U` alignment turn. |

### `cube_solver/export.py`
Converts a scramble + `SolveResult` into a clean JSON schema for Blender.

- `build_run_payload(scramble_moves, result, seed=None)` — creates the JSON dictionary.
- `export_run_to_json(output_path, scramble_moves, result, seed=None)` — creates parent directories if needed and writes formatted JSON.

#### JSON Output Schema (`format_version: 1`)
```json
{
  "format_version": 1,
  "face_order": ["top", "left", "front", "right", "back", "bottom"],
  "seed": 42,
  "scramble": {
    "move_count": 20,
    "moves": ["D", "U2", "R", "..."]
  },
  "solution": {
    "solved": true,
    "total_moves": 169,
    "moves": ["R'", "D'", "R", "..."],
    "stages": [
      {
        "stage": "White Cross",
        "move_count": 31,
        "moves": ["R'", "D'", "R", "..."],
        "state": [[["..."]]]
      }
    ]
  },
  "initial_state": [[["..."]]],
  "solved_state": [[["..."]]]
}
```

### `cube_solver/main.py`
CLI entry point that:
1. Instantiates a fresh `RubiksCube` and scrambles it.
2. Prints the scramble moves and starting ASCII net.
3. Calls `solve_beginners_method()` and prints each stage's moves, move count, and resulting cube net.
4. Prints a stage-by-stage summary table.
5. Independently creates a fresh solved cube, replays `scramble + solution.all_moves`, and confirms `is_solved()`.
6. Optionally exports the run to JSON via `--export-json`.

### `cube_solver/test_cube.py`
Contains two `unittest.TestCase` classes (21 test methods total):
- **`TestCubeEngine` (15 tests):**
  - Initial solved state & center colors
  - Every base move and prime applied 4× returns the exact numbered-sticker identity
  - Double turns (`2`, `'2`, `2'`) are self-inverse
  - Move + inverse cancels cleanly
  - Classic group-theory orders: `(R U R' U') × 6`, `(R U) × 105`, and `Sune × 6`
  - Checkerboard (`U2 D2 L2 R2 F2 B2`) is self-inverse
  - Slice move identities (`M = L' R x'`, `E = D' U y'`, `S = F' B z`)
  - All 12 whole-cube rotation conjugations (e.g., `x U x' == F`, `y F y' == R`, `z U z' == L`)
  - Rotations preserve `is_solved()`, `scramble()` + `invert_sequence()` restores exact state, all 54 sticker labels remain conserved, centers stay fixed under face turns, `format_net()` includes all faces, and invalid moves raise `ValueError`
- **`TestBeginnersMethodSolver` (6 tests):**
  - Already-solved cube returns 0 moves and no stages
  - Sune and Niklas keep F2L solved and satisfy expected top-layer invariants
  - All 18 single-move scrambles solve cleanly and replay accurately
  - 150 random scrambles (lengths 15–34) solve cleanly without mutating the input cube, emit only valid move tokens, and pass independent replay verification
  - 7 rotated starting orientations (White not on `TOP`) solve and replay cleanly
  - JSON export roundtrip matches move lists, counts, and stage metadata

### `RubikCube.py`
The original standalone prototype kept untouched at the repo root for historical reference. All active development happens inside `cube_solver/`.

---

## Branching Workflow

```text
main                # Clean, working milestone snapshots only
└── dev             # Integration branch for testing completed phases together
    └── feat/*      # Short-lived feature branches (e.g. feat/cube-solver)
```

Current work lives on `feat/cube-solver`, branched off `dev`. Once reviewed, it merges into `dev` via Pull Request and later into `main` when milestones are complete.

---

## Future Roadmap

- [ ] **Optional move-cleanup pass (Phase 1 polish):** Merge adjacent redundant turns (e.g., `D2 D' → D`, `U U U → U'`) and simplify `U y'` alignment loops during middle-layer insertion so animations look extra smooth.
- [ ] **Blender 3×3 cube rig & animation script (Phase 2):**
  - Build a beveled, shaded 3×3 Rubik's Cube with 26 cubies and clean materials/lighting.
  - Write a Blender Python (`bpy`) script that reads the JSON file produced by `export.py` and keyframes each scramble and solve move smoothly with easing (including pauses between scramble, solve stages, and solved state).
- [ ] **Windows dynamic wallpaper setup (Phase 3):**
  - **Option A (Low overhead):** Render a seamless looping MP4/WebM from Blender and set it as the Windows desktop background with Lively Wallpaper.
  - **Option B (Endless unique scrambles):** Export the Blender cube model as `.glb`/`.glTF` and play back live solver runs in real time (e.g., Three.js inside Lively Wallpaper or a lightweight desktop app).
- [ ] **Decide on `runs/` tracking:** Keep `runs/sample_solve.json` as a committed reference or add `runs/` to `.gitignore` once Blender reads freshly generated runs.
