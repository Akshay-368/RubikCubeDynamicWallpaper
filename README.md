# Rubik's Cube Dynamic Wallpaper

A 3×3 Rubik's Cube engine and **Beginner's Method** solver written in Python, built as the foundation for an automated **Blender** animation and **Windows dynamic wallpaper** where the cube scrambles and solves itself in the background.

Rubik's Cube Dynamic Wallpaper | Python, NumPy, Blender (bpy), JSON, Git

Built a 3×3 Rubik's Cube simulator and Beginner's Method solver in Python using a 6×3×3 NumPy state matrix, supporting WCA face turns, slice moves, and whole-cube rotations with an opt-in coaxial move simplifier (e.g., reducing a seeded solve from 169 to 148 moves).
Verified algebraic correctness and solver reliability with 23 unittest suites covering group-theory cycle orders ((R U) × 105), all 12 rotation conjugations, independent move-replay validation, and 150+ random scrambles.
Engineered a headless Blender 5.3 (bpy) pipeline consuming versioned solver JSON to procedurally model 26 beveled cubies, apply studio softbox lighting, and keyframe zero-drift quaternion arc turns into a seamless 1920×1080 @ 30 fps looping H.264 wallpaper (2,559 frames, 85.3s).

---

## Project Goal & Architecture

The project is split into three decoupled phases so each layer stays clean and easy to maintain:

```mermaid
flowchart LR
    A["Phase 1: Python Cube Engine & Solver"] --> B["JSON Run File (scramble + stage moves)"]
    B --> C["Phase 2: Blender 3x3 Rig & Animation"]
    C --> D["Phase 3: Windows Dynamic Wallpaper"]
```

- **Phase 1 (Complete):** Simulate a physically accurate 3×3 cube, generate random scrambles, solve them with the human-style Beginner's Method, optionally simplify redundant coaxial turns (`--simplify`), print each stage's moves and resulting cube net, verify the solution independently, and export the entire run to JSON.
- **Phase 2 (Complete):** Blender 5.3.1 Python script (`blender_anim/build_and_animate.py`) builds a 26-cubie beveled dark-graphite cube with glossy recessed tiles, dark minimalist studio lighting, zero-drift quaternion arc animation, floating hover, and seamless loop re-orientation, and renders the full `1920×1080 @ 30 fps` H.264 MP4 wallpaper loop (`runs/rubik_wallpaper.mp4`).
- **Phase 3 (Complete):** Running live on Windows 11 via **Lively Wallpaper `2.2.1.0`** playing `runs/rubik_wallpaper.mp4` on a seamless loop with minimal CPU/GPU/battery overhead.

---

## Current State

- **Phase 1 (Python cube engine & solver) is complete and verified.**
  - All 12 face turns (`U`, `L`, `F`, `R`, `B`, `D`, clockwise and counter-clockwise), double turns (`U2`, `U'2`, etc.), whole-cube rotations (`x`, `y`, `z`), and slice moves (`M`, `E`, `S`) are implemented and algebraically verified.
  - The Beginner's Method solver solves arbitrary scrambles from any initial cube orientation, records every stage separately, keeps whole-cube rotations in the move stream so animations feel natural, and supports an opt-in `--simplify` cleanup pass (reduces seed `42` from `169 → 148` moves).
  - **23/23 automated test methods pass**, including 150 random scrambles (lengths 15–34), 100 simplified solver scrambles, all 18 single-move scrambles, 7 rotated starting orientations, independent move-replay checks, and JSON export roundtrip verification.
  - Sample exported runs are included at [`runs/sample_solve.json`](runs/sample_solve.json) (raw) and [`runs/sample_solve_simplified.json`](runs/sample_solve_simplified.json) (simplified for Blender).
- **Phase 2 (Blender scene, animation & full render) is complete.**
  - Targets **Blender 5.3.1** (tested headless on Windows with an RTX 3050 6GB GPU).
  - Generates [`blender_anim/rubik_cube.blend`](blender_anim/rubik_cube.blend) (`2559` frames = `85.3s @ 30 fps`, `1920×1080`), verified visually across start, scrambled, white cross, mid-solve, floor-clearance check (frame `897`), and seamless solved end states.
  - Full H.264/MPEG4 wallpaper loop rendered and committed at [`runs/rubik_wallpaper.mp4`](runs/rubik_wallpaper.mp4) (`33.9 MB`, `16` TAA samples with EEVEE raytracing, `47m 58s` render time), alongside a 20-frame test clip at [`blender_anim/test_clip.mp4`](blender_anim/test_clip.mp4).
- **Phase 3 (Windows dynamic wallpaper) is complete.**
  - **Lively Wallpaper `2.2.1.0`** is installed and actively running [`runs/rubik_wallpaper.mp4`](runs/rubik_wallpaper.mp4) seamlessly behind the Windows 11 desktop icons.

---

## Repository Structure

```text
RubikCubeWallpaper/
├── README.md                          # Project documentation
├── SETUP_AND_RESTORE.md               # Clean uninstall & fresh GitHub restore guide
├── RubikCube.py                       # Original prototype/reference script (kept untouched)
├── runs/
│   ├── sample_solve.json              # Raw exported scramble + solve run (seed 42)
│   ├── sample_solve_simplified.json   # Simplified run for Blender (seed 42, 148 moves)
│   └── rubik_wallpaper.mp4            # Full rendered 85.3s 1080p@30fps wallpaper loop (33.9 MB)
├── cube_solver/
│   ├── __init__.py                    # Package exports
│   ├── cube.py                        # RubiksCube class, moves, rotations, simplify_moves()
│   ├── solver.py                      # Beginner's Method solver with stage-by-stage snapshots
│   ├── export.py                      # JSON serializer for Blender handoff
│   ├── main.py                        # CLI runner & independent replay verification
│   └── test_cube.py                   # Unit tests & scramble/simplifier stress tests
└── blender_anim/
    ├── build_and_animate.py           # Blender 5.x cube builder, studio setup & animator
    ├── rubik_cube.blend               # Generated animated scene (opens in Camera + Rendered)
    ├── test_clip.mp4                  # 20-frame H.264 encoder test clip (325 KB)
    └── previews/                      # Rendered 1920x1080 key-moment preview PNGs
```

---

## Setup & Requirements

> Want to delete this folder to save disk space and restore everything later? See **[SETUP_AND_RESTORE.md](SETUP_AND_RESTORE.md)** for the full step-by-step clean uninstall & fresh clone guide.

### 1. Python (Phase 1)
- **Python 3.10+** (developed and tested on Python 3.12)
- **NumPy** (`pip install numpy`)

```powershell
# Clone and switch to the active feature branch
git clone https://github.com/Akshay-368/RubikCubeDynamicWallpaper.git
cd RubikCubeDynamicWallpaper
git checkout feat/blender-animation
```

### 2. Blender 5.3.1 (Phase 2)
Blender is installed via Windows Package Manager (`winget`):

```powershell
winget install --id BlenderFoundation.Blender --exact --accept-package-agreements --accept-source-agreements
```

- **Windows UAC prompt:** The MSI installer asks for administrator permission—click **Yes** when prompted.
- **Default install path:** `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`
- **Dependencies:** None extra—Blender ships with its **own bundled Python interpreter** containing `bpy`, `bmesh`, and `mathutils`.
- **Editor warning note:** If VS Code / Pylance reports `Cannot find module 'bmesh'` or `'bpy'` in `blender_anim/build_and_animate.py`, nothing is broken—it's just linting against system Python 3.12. You can ignore it, or install type stubs for autocomplete:
  ```powershell
  pip install fake-bpy-module-latest
  ```
- **Verify installation:**
  ```powershell
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --version
  ```

### 3. Lively Wallpaper 2.2.1.0 (Phase 3)
Lively Wallpaper is the free, open-source Windows app that plays video wallpapers behind desktop icons. Install it via `winget`:

```powershell
winget install --id rocksdanister.LivelyWallpaper --exact --accept-package-agreements --accept-source-agreements
```

- **Dependencies (installed automatically by `winget`):**
  - `Microsoft.VCRedist.2015+.x64` (Visual C++ x64 Redistributable)
  - `Microsoft.EdgeWebView2Runtime` (Microsoft Edge WebView2 Runtime — required by Lively's UI and optional HTML/WebGL wallpapers)
- **Windows UAC prompt:** Approve the administrator prompt during setup.
- **Default install path:** `C:\Program Files\Lively Wallpaper\Lively.exe`
- **Verify / launch:** Click **Lively Wallpaper** on the desktop or Start Menu (it uses the rainbow flower icon).

---

## How to Set Up & Navigate Lively Wallpaper (Phase 3)

> **Important:** Windows **Settings → Personalization → Background** only supports still images, not `.mp4` videos. Always apply the video through **Lively Wallpaper**.

### Applying `rubik_wallpaper.mp4`
1. Open **Lively Wallpaper** (double-click the rainbow flower desktop shortcut, click its taskbar icon, or expand the system tray chevron **`^`** near the clock).
2. Click the **`+` (Add Wallpaper)** icon in the left sidebar.
3. Click **Browse** (or drag and drop directly into the window) and choose:
   ```text
   c:\Users\aksha\RubikCubeWallpaper\runs\rubik_wallpaper.mp4
   ```
4. Click **OK** to save it to your **Library** and immediately apply it behind your desktop icons.

*(Note: Lively v2.2.1.0's `Lively.exe setwp` command does not apply unadded external files reliably on first run—adding the MP4 through the `+` button in the Lively UI works reliably every time.)*

### Navigating Lively Wallpaper
- **Library** (left sidebar): Switch between wallpapers, right-click a tile to **Set as Wallpaper**, **Customize**, or **Delete**.
- **System Tray (`^` near clock):** Right-click the Lively flower icon anytime to **Pause/Play**, **Mute**, **Open Lively**, or **Exit**.
- **Settings (gear icon) → General:**
  - Enable **Start with Windows** so the wallpaper resumes automatically on boot.
- **Settings → Performance (recommended for laptops):**
  - **Other application fullscreen:** `Pause` *(zero overhead during games or fullscreen video)*
  - **Laptop on battery:** `Pause` *(optional—saves battery when unplugged)*
  - **Other application focused:** `Keep running` *(or `Pause` for maximum battery life)*
- **Settings → Wallpaper → Video Player:**
  - Keep **`mpv`** selected for lightweight hardware-accelerated H.264 decoding.

---

## How to Run

### Phase 1: Python Solver & JSON Export

Run all commands from the repository root (`RubikCubeWallpaper/`):

```powershell
# Random 20-move scramble with numbered stickers (W1..W9, etc.)
python -m cube_solver.main

# Reproducible scramble using a seed
python -m cube_solver.main --seed 42

# Custom scramble length + single-letter colors in console nets
python -m cube_solver.main --scramble-length 25 --colors-only

# Clean animation-ready run (collapses redundant same-axis turns) + JSON export
python -m cube_solver.main --seed 42 --colors-only --simplify --export-json runs/sample_solve_simplified.json
```

### CLI Options (`cube_solver.main`)

| Flag | Default | Description |
| --- | --- | --- |
| `--scramble-length` | `20` | Number of random face turns in the scramble |
| `--seed` | `None` (random) | Optional integer seed for reproducible scrambles |
| `--colors-only` | `False` | Print single-letter color codes (`W`) instead of numbered stickers (`W1`–`W9`) |
| `--simplify` | `False` | Collapse redundant consecutive same-axis turns within each stage |
| `--export-json` | `None` | Output file path for the JSON handoff file |

### Phase 2: Blender Scene Builder & Renderer

```powershell
# Rebuild rubik_cube.blend + render 5 key-moment preview PNGs
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python blender_anim/build_and_animate.py -- --input runs/sample_solve_simplified.json --output-blend blender_anim/rubik_cube.blend --preview-dir blender_anim/previews

# Render the full 1920x1080 @ 30fps H.264 MP4 loop directly
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python blender_anim/build_and_animate.py -- --input runs/sample_solve_simplified.json --output-blend blender_anim/rubik_cube.blend --render-video runs/rubik_wallpaper.mp4
```

To inspect interactively, simply double-click `blender_anim/rubik_cube.blend` (saved with Camera View + Rendered shading + overlays off) and press **`Spacebar`** to play/pause. *(If playback feels slow in Rendered mode, press `Z` → **Material Preview**.)*

#### Script Options (`blender_anim/build_and_animate.py`)

| Flag | Default | Description |
| --- | --- | --- |
| `--input` | *(required)* | Path to solver JSON file (`format_version: 1`) |
| `--output-blend` | `None` | Path to save the generated `.blend` scene |
| `--preview-dir` | `None` | Directory to save key-moment preview PNGs |
| `--render-video` | `None` | Output path for full H.264 MP4 render |
| `--width` / `--height` | `1920` / `1080` | Output resolution (matches native laptop screen) |
| `--fps` | `30` | Animation frame rate |
| `--scramble-frames` | `6` | Frames per scramble quarter-turn (~`0.20s` snappy) |
| `--solve-frames` | `13` | Frames per solve quarter-turn (~`0.43s` calm) |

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
- Classes & functions: `RubiksCube`, `StageResult`, `SolveResult`, `simplify_moves`, `solve_beginners_method`, `export_run_to_json`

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
  - `simplify_moves(moves)` — collapses consecutive same-face/rotation turns modulo 4 and recombines commuting same-axis runs (`{U, D, y}`, `{L, R, x}`, `{F, B, z}`) without altering cube state (e.g., `U U U → U'`, `D2 D' → D`, `U y' U y' U y' → U' y`).

### `cube_solver/solver.py`
Implements the human-style **Beginner's Method** solver without mutating the input cube.

- **Data classes:**
  - `StageResult` — stores `stage` name, `moves` list, `state` snapshot (`6×3×3` nested list), `state_net` (ASCII net), `move_count` property, and `to_dict()`.
  - `SolveResult` — stores `initial_state`, list of `StageResult` objects, `solved` flag, `solved_state`, `all_moves` (flat list), and `total_moves`.
- **Internal helper:** `_MoveRecorder` wraps the working cube copy and records every move applied within each stage.
- **Piece & inspection helpers:**
  - `_find_edge(cube, color_a, color_b)` / `_find_corner(cube, color_a, color_b, color_c)` — locates pieces across all 12 edges and 8 corners.
  - `_middle_layer_solved(cube)` / `_aligned_top_edges(cube)` / `_correctly_positioned_corners(cube)` — checks stage invariants.
- **Main entry point:** `solve_beginners_method(cube, colors_only_nets=False, simplify=False) -> SolveResult` (pass `simplify=True` to clean redundant coaxial turns inside each stage while preserving every stage boundary).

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
Contains two `unittest.TestCase` classes (23 test methods total):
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
- **`TestBeginnersMethodSolver` (8 tests):**
  - Already-solved cube returns 0 moves and no stages
  - Sune and Niklas keep F2L solved and satisfy expected top-layer invariants
  - All 18 single-move scrambles solve cleanly and replay accurately
  - 150 random scrambles (lengths 15–34) solve cleanly without mutating the input cube, emit only valid move tokens, and pass independent replay verification
  - 7 rotated starting orientations (White not on `TOP`) solve and replay cleanly
  - `simplify_moves()` examples and 50 random sequence equivalence checks preserve exact numbered-sticker state
  - 100 random scrambles solved with `simplify=True` stay solved, never increase move count, and replay cleanly
  - JSON export roundtrip matches move lists, counts, and stage metadata

### `blender_anim/build_and_animate.py`
Standalone Blender 5.x (`bpy`) generator and animator that turns any exported solver JSON into a wallpaper-ready animated 3D scene.

- **3D Cube Geometry (`build_cubie_object`, `build_cube`):**
  - Builds `CubeRoot` + **26 independent beveled cubies** (`0.945` size, `0.065` bevel, `4` segments, smooth shaded) spaced on a `1.0` unit integer grid.
  - Adds a dark recessed bezel groove (`#0A0B0F`) and slightly proud glossy beveled colored tile (`0.775` size, `0.036` thick, `0.022` bevel) on each exterior face.
  - Uses a lifted dark-graphite body (`#1E222E`, satin roughness `0.30`, clearcoat `0.45`) so bevels catch crisp rim highlights instead of disappearing into the dark backdrop.
  - Floats at `CubeRoot.location.z = 2.95` (clearing the cube's worst-case diagonal corner radius of `1.5√3 ≈ 2.60` plus `0.085` float amplitude with zero floor clipping on every frame).
- **Tile Color Palette:**

  | Face | Code | Hex | Look |
  | --- | :---: | :---: | --- |
  | Top (`+Z`) | `W` | `#EDEFF4` | Soft crisp white (avoids highlight clipping) |
  | Bottom (`-Z`) | `Y` | `#FFCE26` | Rich golden yellow |
  | Front (`-Y`) | `G` | `#13B85D` | Vibrant emerald green |
  | Back (`+Y`) | `B` | `#1E6BFF` | Deep sapphire blue |
  | Left (`-X`) | `R` | `#E22A37` | Classic crimson red |
  | Right (`+X`) | `O` | `#FF7718` | Warm vivid orange |

- **Dark Minimalist Studio (`setup_studio`):**
  - Vertical dark slate-blue world gradient (`#0B0F18` → `#1D253A` → `#0C101A`) + matte-satin `StudioFloor` (`#121622`) catching soft colored bounce reflections.
  - 5 large rectangular softbox area lights (`KeyLight`, `RimLight_Left`, `FillLight_Right`, `TopStrip`, `BackKicker`) for smooth gradient sheen with no harsh circular glare hotspots.
  - `50mm` hero camera framed with generous desktop-icon breathing room; `AgX` color management (`Medium High Contrast`).
- **Zero-Drift Animation Engine (`animate_move`, `build_animation`, `animate_subtle_float`):**
  - Coordinate mapping from `cube_solver` to Blender: `+X` Right, `-Y` Front, `+Z` Up (`-90°` around outward face normal = clockwise turn).
  - Tracks each cubie's exact integer grid slot `(ix, iy, iz) ∈ {-1, 0, 1}` and normalized quaternion `quat`.
  - Samples **every frame** along the true circular arc (`ease_in_out_cubic` timing) so cubies never clip diagonally across the center of the cube across 170+ moves.
  - Timeline structure (`2559` frames = `85.3s @ 30 fps`):
    - `1.5s` solved intro hold → fast scramble (`6` frames/turn, `~0.20s`) → `1.2s` pause → calm Beginner's Method solve (`13` frames/turn, `~0.43s`, `0.4s` pause between stages) → smooth re-orientation returning White to Top & Green to Front → `2.5s` solved hold (seamless loop back to frame 1!).
  - Adds a gentle looping hover + subtle tilt on `CubeRoot` so the cube feels alive even during pauses.
- **Viewport & Render Setup (`configure_render`, `configure_viewport_defaults`):**
  - Uses Blender 5.x `BLENDER_EEVEE` with raytracing (`64` TAA samples for still previews; `16` TAA samples benchmarked at `~1.25s/frame` for `1080p` H.264 video).
  - Saves `.blend` scenes opening straight into **Camera View + Rendered shading** with overlays hidden.
  - Outputs H.264/MPEG4 via Blender 5.x `media_type = 'VIDEO'`.

### `RubikCube.py`
The original standalone prototype kept untouched at the repo root for historical reference. All active development happens inside `cube_solver/`.

---

## Branching Workflow

```text
main                # Clean, working milestone snapshots only
└── dev             # Integration branch for testing completed phases together
    └── feat/*      # Short-lived feature branches (e.g. feat/cube-solver, feat/blender-animation)
```

Current work lives on `feat/blender-animation`, branched off `dev` (after `feat/cube-solver` was merged into `dev`). Once reviewed, it merges into `dev` via Pull Request and later into `main` when milestones are complete.

---

## Future Roadmap

- [x] **Optional move-cleanup pass (Phase 1 polish):** Added `--simplify` flag collapsing redundant same-axis turns (`D2 D' → D`, `U U U → U'`, `U y' U y' U y' → U' y`).
- [x] **Blender 3×3 cube rig & animation script (Phase 2):** Built `blender_anim/build_and_animate.py` with 26 beveled dark-graphite cubies, glossy recessed tiles, dark minimalist studio lighting, zero-drift quaternion arc animation, and seamless loop re-orientation.
- [x] **Render full wallpaper loop (Phase 2 finish):** Rendered `runs/rubik_wallpaper.mp4` (`85.3s`, `1920×1080 @ 30 fps`, H.264 `HIGH`, `16` TAA samples with EEVEE raytracing, `33.9 MB`) and committed both MP4s to the repo.
- [x] **Windows dynamic wallpaper setup (Phase 3 — Option A):** Installed **Lively Wallpaper `2.2.1.0`** (with `Microsoft.VCRedist.2015+.x64` and `Microsoft.EdgeWebView2Runtime`) and applied `runs/rubik_wallpaper.mp4` live on Windows 11.
- [ ] **Optional future enhancements:**
  - **Multi-scramble loop:** Generate 3–4 different seeded runs and concatenate them into a ~5-minute video so it repeats less often.
  - **Real-time endless scrambles (Option B):** Export the Blender cube model as `.glb`/`.glTF` and build a lightweight **Three.js / WebGL** wallpaper hosted inside Lively Wallpaper (using a pre-baked environment map and simple soft shadows for smooth 60–120 fps and truly endless random scrambles instead of offline raytracing).
