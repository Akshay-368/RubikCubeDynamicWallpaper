"""Beginner's Method 3x3 Rubik's Cube solver with stage-by-stage output.

Orientation flow:
    1. Orient White center to TOP (if not already there)
    2. White Cross (on TOP)
    3. White Corners (complete first layer on TOP)
    4. Flip Cube (x2 so White is BOTTOM, Yellow is TOP)
    5. Middle Layer Edges (complete second layer)
    6. Yellow Cross (orient last-layer edges)
    7. Align Yellow Cross Edges (permute last-layer edges)
    8. Position Yellow Corners (permute last-layer corners)
    9. Orient Yellow Corners (twist last-layer corners + final U alignment)

Whole-cube rotations ('x', 'y', 'z', 'x2', etc.) are intentionally allowed
so the resulting move list feels natural when animated in Blender.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Tuple

from .cube import BACK, BOTTOM, FRONT, LEFT, RIGHT, RubiksCube, TOP, simplify_moves

Coord = Tuple[int, int, int]

# All 12 edge pieces: each entry pairs the two sticker coordinates.
EDGES: Tuple[Tuple[Coord, Coord], ...] = (
    # Top layer
    ((TOP, 2, 1), (FRONT, 0, 1)),   # UF
    ((TOP, 1, 2), (RIGHT, 0, 1)),   # UR
    ((TOP, 0, 1), (BACK, 0, 1)),    # UB
    ((TOP, 1, 0), (LEFT, 0, 1)),    # UL
    # Middle layer
    ((FRONT, 1, 2), (RIGHT, 1, 0)), # FR
    ((FRONT, 1, 0), (LEFT, 1, 2)),  # FL
    ((BACK, 1, 0), (RIGHT, 1, 2)),  # BR
    ((BACK, 1, 2), (LEFT, 1, 0)),   # BL
    # Bottom layer
    ((BOTTOM, 0, 1), (FRONT, 2, 1)), # DF
    ((BOTTOM, 1, 2), (RIGHT, 2, 1)), # DR
    ((BOTTOM, 2, 1), (BACK, 2, 1)),  # DB
    ((BOTTOM, 1, 0), (LEFT, 2, 1)),  # DL
)

EDGE_NAMES: Tuple[str, ...] = (
    "UF", "UR", "UB", "UL",
    "FR", "FL", "BR", "BL",
    "DF", "DR", "DB", "DL",
)

# All 8 corner pieces: each entry groups the three sticker coordinates.
CORNERS: Tuple[Tuple[Coord, Coord, Coord], ...] = (
    # Top layer
    ((TOP, 2, 2), (FRONT, 0, 2), (RIGHT, 0, 0)),   # UFR
    ((TOP, 2, 0), (FRONT, 0, 0), (LEFT, 0, 2)),    # UFL
    ((TOP, 0, 0), (BACK, 0, 2), (LEFT, 0, 0)),     # UBL
    ((TOP, 0, 2), (BACK, 0, 0), (RIGHT, 0, 2)),    # UBR
    # Bottom layer
    ((BOTTOM, 0, 2), (FRONT, 2, 2), (RIGHT, 2, 0)), # DFR
    ((BOTTOM, 0, 0), (FRONT, 2, 0), (LEFT, 2, 2)),  # DFL
    ((BOTTOM, 2, 0), (BACK, 2, 2), (LEFT, 2, 0)),   # DBL
    ((BOTTOM, 2, 2), (BACK, 2, 0), (RIGHT, 2, 2)),  # DBR
)

CORNER_NAMES: Tuple[str, ...] = (
    "UFR", "UFL", "UBL", "UBR",
    "DFR", "DFL", "DBL", "DBR",
)

# Top-layer corner slots mapped to the two side faces that meet at each slot.
TOP_CORNER_SLOTS: Tuple[Tuple[Coord, Coord, Coord, int, int], ...] = (
    ((TOP, 2, 2), (FRONT, 0, 2), (RIGHT, 0, 0), FRONT, RIGHT),  # UFR
    ((TOP, 2, 0), (FRONT, 0, 0), (LEFT, 0, 2), FRONT, LEFT),    # UFL
    ((TOP, 0, 0), (BACK, 0, 2), (LEFT, 0, 0), BACK, LEFT),      # UBL
    ((TOP, 0, 2), (BACK, 0, 0), (RIGHT, 0, 2), BACK, RIGHT),    # UBR
)

# Standard Beginner's Method algorithms
ALGO_SEXY = ("R", "U", "R'", "U'")
ALGO_RIGHT_CORNER = ("R'", "D'", "R", "D")
ALGO_MIDDLE_RIGHT = ("U", "R", "U'", "R'", "U'", "F'", "U", "F")
ALGO_MIDDLE_LEFT = ("U'", "L'", "U", "L", "U", "F", "U'", "F'")
ALGO_YELLOW_CROSS = ("F", "R", "U", "R'", "U'", "F'")
ALGO_SUNE = ("R", "U", "R'", "U", "R", "U2", "R'")
ALGO_NIKLAS = ("U", "R", "U'", "L'", "U", "R'", "U'", "L")


@dataclass
class StageResult:
    """Snapshot of a single Beginner's Method stage."""

    stage: str
    moves: List[str]
    state: List[List[List[str]]]
    state_net: str

    @property
    def move_count(self) -> int:
        return len(self.moves)

    def to_dict(self) -> Dict[str, object]:
        return {
            "stage": self.stage,
            "move_count": self.move_count,
            "moves": self.moves,
            "state": self.state,
        }


@dataclass
class SolveResult:
    """Complete result returned by solve_beginners_method()."""

    initial_state: List[List[List[str]]]
    stages: List[StageResult]
    solved: bool
    solved_state: List[List[List[str]]]

    @property
    def all_moves(self) -> List[str]:
        flat: List[str] = []
        for s in self.stages:
            flat.extend(s.moves)
        return flat

    @property
    def total_moves(self) -> int:
        return sum(s.move_count for s in self.stages)


class _MoveRecorder:
    """Wraps a RubiksCube and logs moves per stage."""

    def __init__(self, cube: RubiksCube) -> None:
        self.cube = cube
        self._current: List[str] = []

    def do(self, *moves: str) -> None:
        for m in moves:
            self.cube.apply_move(m)
            self._current.append(m)

    def finish_stage(self, name: str, colors_only: bool = False, simplify: bool = False) -> StageResult:
        moves = simplify_moves(self._current) if simplify else self._current
        self._current = []
        return StageResult(
            stage=name,
            moves=moves,
            state=self.cube.to_list(),
            state_net=self.cube.format_net(colors_only=colors_only),
        )


def _find_edge(cube: RubiksCube, color_a: str, color_b: str) -> Tuple[str, Tuple[Coord, Coord]]:
    target = frozenset((color_a, color_b))
    for name, coords in zip(EDGE_NAMES, EDGES):
        colors = frozenset((cube.color(*coords[0]), cube.color(*coords[1])))
        if colors == target:
            return name, coords
    raise RuntimeError(f"Edge with colors {color_a}/{color_b} not found!")


def _find_corner(
    cube: RubiksCube,
    color_a: str,
    color_b: str,
    color_c: str,
) -> Tuple[str, Tuple[Coord, Coord, Coord]]:
    target = frozenset((color_a, color_b, color_c))
    for name, coords in zip(CORNER_NAMES, CORNERS):
        colors = frozenset(cube.color(*c) for c in coords)
        if colors == target:
            return name, coords
    raise RuntimeError(f"Corner with colors {color_a}/{color_b}/{color_c} not found!")


def _orient_white_to_top(rec: _MoveRecorder) -> None:
    cube = rec.cube
    if cube.center_color(TOP) == "W":
        return
    if cube.center_color(BOTTOM) == "W":
        rec.do("x2")
    elif cube.center_color(FRONT) == "W":
        rec.do("x")
    elif cube.center_color(BACK) == "W":
        rec.do("x'")
    elif cube.center_color(LEFT) == "W":
        rec.do("z")
    elif cube.center_color(RIGHT) == "W":
        rec.do("z'")
    if cube.center_color(TOP) != "W":
        raise RuntimeError("Failed to orient White center to TOP")


def _solve_white_cross(rec: _MoveRecorder) -> None:
    cube = rec.cube
    top_color = cube.center_color(TOP)

    for _ in range(4):
        front_color = cube.center_color(FRONT)

        # Already solved?
        if cube.color(TOP, 2, 1) == top_color and cube.color(FRONT, 0, 1) == front_color:
            rec.do("y")
            continue

        edge_name, _ = _find_edge(cube, top_color, front_color)

        # Step 1: Bring target edge out of TOP layer (never disturbs already-solved edges).
        if edge_name == "UF":
            rec.do("F2")
        elif edge_name == "UR":
            rec.do("R2")
        elif edge_name == "UB":
            rec.do("B2")
        elif edge_name == "UL":
            rec.do("L2")
        # Step 2: Bring target edge out of MIDDLE layer while restoring affected TOP slot.
        elif edge_name == "FR":
            rec.do("R'", "D'", "R")
        elif edge_name == "FL":
            rec.do("L", "D", "L'")
        elif edge_name == "BR":
            rec.do("R", "D'", "R'")
        elif edge_name == "BL":
            rec.do("L'", "D'", "L")

        # Step 3: Align target edge directly under FRONT (DF slot).
        edge_name, _ = _find_edge(cube, top_color, front_color)
        align_d = {
            "DF": (),
            "DL": ("D",),
            "DB": ("D2",),
            "DR": ("D'",),
        }
        if edge_name not in align_d:
            raise RuntimeError(f"Expected edge in BOTTOM layer, got {edge_name}")
        rec.do(*align_d[edge_name])

        # Step 4: Insert DF -> UF with correct orientation.
        if cube.color(BOTTOM, 0, 1) == top_color:
            rec.do("F2")
        else:
            # White sticker faces FRONT: D' L' F L preserves all other TOP cross edges.
            rec.do("D'", "L'", "F", "L")

        if not (cube.color(TOP, 2, 1) == top_color and cube.color(FRONT, 0, 1) == front_color):
            raise RuntimeError(f"Failed to insert white cross edge for {front_color}")

        rec.do("y")


def _solve_white_corners(rec: _MoveRecorder) -> None:
    cube = rec.cube
    top_color = cube.center_color(TOP)

    for _ in range(4):
        front_color = cube.center_color(FRONT)
        right_color = cube.center_color(RIGHT)

        def ufr_solved() -> bool:
            return (
                cube.color(TOP, 2, 2) == top_color
                and cube.color(FRONT, 0, 2) == front_color
                and cube.color(RIGHT, 0, 0) == right_color
            )

        if ufr_solved():
            rec.do("y")
            continue

        corner_name, _ = _find_corner(cube, top_color, front_color, right_color)

        # Pop target corner down to BOTTOM layer without disturbing solved TOP corners.
        if corner_name == "UFR":
            rec.do("R'", "D'", "R")
        elif corner_name == "UFL":
            rec.do("L", "D", "L'")
        elif corner_name == "UBL":
            rec.do("L'", "D'", "L")
        elif corner_name == "UBR":
            rec.do("R", "D", "R'")

        # Move target corner directly under UFR (DFR slot).
        corner_name, _ = _find_corner(cube, top_color, front_color, right_color)
        align_d = {
            "DFR": (),
            "DFL": ("D",),
            "DBL": ("D2",),
            "DBR": ("D'",),
        }
        if corner_name not in align_d:
            raise RuntimeError(f"Expected corner in BOTTOM layer, got {corner_name}")
        rec.do(*align_d[corner_name])

        # Apply the classic R' D' R D trigger until UFR is oriented correctly.
        for _ in range(6):
            if ufr_solved():
                break
            rec.do(*ALGO_RIGHT_CORNER)
        else:
            raise RuntimeError(f"Failed to orient white corner {front_color}/{right_color}")

        rec.do("y")


def _middle_layer_solved(cube: RubiksCube) -> bool:
    for face in (FRONT, RIGHT, BACK, LEFT):
        c = cube.center_color(face)
        if cube.color(face, 1, 0) != c or cube.color(face, 1, 2) != c:
            return False
    return True


def _solve_middle_layer(rec: _MoveRecorder) -> None:
    cube = rec.cube
    top_color = cube.center_color(TOP)  # Yellow

    for _ in range(20):
        if _middle_layer_solved(cube):
            return

        # Look for a TOP edge that does NOT contain Yellow.
        candidate: Optional[Tuple[str, Tuple[Coord, Coord]]] = None
        for idx in range(4):  # UF, UR, UB, UL
            coords = EDGES[idx]
            c_top = cube.color(*coords[0])
            c_side = cube.color(*coords[1])
            if c_top != top_color and c_side != top_color:
                candidate = (EDGE_NAMES[idx], coords)
                break

        if candidate is not None:
            edge_name, coords = candidate
            side_color = cube.color(*coords[1])
            edge_top_color = cube.color(*coords[0])

            # Bring candidate edge to UF using U moves.
            move_to_uf = {
                "UF": (),
                "UR": ("U",),
                "UB": ("U2",),
                "UL": ("U'",),
            }
            rec.do(*move_to_uf[edge_name])

            # Align its side sticker with the matching side center using U/y pairs.
            for _ in range(4):
                if cube.color(FRONT, 0, 1) == cube.center_color(FRONT):
                    break
                rec.do("U", "y'")  # keeps the edge above the next center relative to viewer

            # Rotate so the matching center is FRONT (already guaranteed by U, y').
            if cube.center_color(FRONT) != side_color:
                raise RuntimeError("Failed to align middle-layer edge with its center")

            # Insert right or left depending on edge's TOP sticker color.
            if edge_top_color == cube.center_color(RIGHT):
                rec.do(*ALGO_MIDDLE_RIGHT)
            elif edge_top_color == cube.center_color(LEFT):
                rec.do(*ALGO_MIDDLE_LEFT)
            else:
                raise RuntimeError(
                    f"Middle-layer edge color {edge_top_color} matches neither "
                    f"RIGHT ({cube.center_color(RIGHT)}) nor LEFT ({cube.center_color(LEFT)})"
                )
        else:
            # No non-yellow edge in TOP: pop an unsolved middle edge out of FR.
            for _ in range(4):
                f_ok = cube.color(FRONT, 1, 2) == cube.center_color(FRONT)
                r_ok = cube.color(RIGHT, 1, 0) == cube.center_color(RIGHT)
                if not (f_ok and r_ok):
                    break
                rec.do("y")
            rec.do(*ALGO_MIDDLE_RIGHT)

    if not _middle_layer_solved(cube):
        raise RuntimeError("Exceeded iteration limit solving middle layer")


def _solve_yellow_cross(rec: _MoveRecorder) -> None:
    cube = rec.cube
    y_color = cube.center_color(TOP)

    for _ in range(6):
        n = cube.color(TOP, 0, 1) == y_color
        w = cube.color(TOP, 1, 0) == y_color
        e = cube.color(TOP, 1, 2) == y_color
        s = cube.color(TOP, 2, 1) == y_color
        count = sum((n, w, e, s))

        if count == 4:
            return
        if count == 0:
            # Dot shape -> apply algorithm from any orientation.
            rec.do(*ALGO_YELLOW_CROSS)
        elif count == 2:
            if (n and s) or (w and e):
                # Line shape -> make horizontal (W and E).
                if n and s:
                    rec.do("U")
                rec.do(*ALGO_YELLOW_CROSS)
            else:
                # L-shape -> place at back-left (N and W).
                if n and e:
                    rec.do("U'")
                elif e and s:
                    rec.do("U2")
                elif s and w:
                    rec.do("U")
                rec.do(*ALGO_YELLOW_CROSS)
        else:
            raise RuntimeError("Impossible yellow cross parity (odd number of oriented edges)")

    raise RuntimeError("Failed to form yellow cross")


def _aligned_top_edges(cube: RubiksCube) -> List[int]:
    return [
        face
        for face in (FRONT, RIGHT, BACK, LEFT)
        if cube.color(face, 0, 1) == cube.center_color(face)
    ]


def _align_yellow_edges(rec: _MoveRecorder) -> None:
    cube = rec.cube

    for _ in range(10):
        # Find a U rotation that maximizes matched side edges (must be 2 or 4).
        best_u = 0
        best_matches: List[int] = []
        for u_turns in range(4):
            probe = cube.copy()
            for _ in range(u_turns):
                probe.apply_move("U")
            matches = _aligned_top_edges(probe)
            if len(matches) > len(best_matches):
                best_matches = matches
                best_u = u_turns

        if best_u == 1:
            rec.do("U")
        elif best_u == 2:
            rec.do("U2")
        elif best_u == 3:
            rec.do("U'")

        matches = _aligned_top_edges(cube)
        if len(matches) == 4:
            return

        if len(matches) == 2:
            mset = set(matches)
            # Opposite pair -> apply Sune once to create an adjacent pair.
            if mset == {FRONT, BACK} or mset == {LEFT, RIGHT}:
                rec.do(*ALGO_SUNE)
                continue

            # Adjacent pair -> Sune (R U R' U R U2 R') followed by U swaps FRONT and LEFT,
            # preserving BACK and RIGHT. Rotate y so the matched pair sits at BACK and RIGHT.
            if mset == {BACK, RIGHT}:
                pass
            elif mset == {FRONT, RIGHT}:
                rec.do("y'")
            elif mset == {FRONT, LEFT}:
                rec.do("y2")
            elif mset == {BACK, LEFT}:
                rec.do("y")

            rec.do(*ALGO_SUNE, "U")
        else:
            rec.do(*ALGO_SUNE)

    raise RuntimeError("Failed to align yellow cross edges")


def _corner_colors_at_slot(cube: RubiksCube, slot_idx: int) -> FrozenSet[str]:
    c1, c2, c3, _, _ = TOP_CORNER_SLOTS[slot_idx]
    return frozenset((cube.color(*c1), cube.color(*c2), cube.color(*c3)))


def _slot_target_colors(cube: RubiksCube, slot_idx: int) -> FrozenSet[str]:
    _, _, _, f1, f2 = TOP_CORNER_SLOTS[slot_idx]
    return frozenset((cube.center_color(TOP), cube.center_color(f1), cube.center_color(f2)))


def _correctly_positioned_corners(cube: RubiksCube) -> List[int]:
    return [
        idx
        for idx in range(4)
        if _corner_colors_at_slot(cube, idx) == _slot_target_colors(cube, idx)
    ]


def _position_yellow_corners(rec: _MoveRecorder) -> None:
    cube = rec.cube

    for _ in range(10):
        good = _correctly_positioned_corners(cube)
        if len(good) == 4:
            return

        if len(good) >= 1:
            # Niklas (U R U' L' U R' U' L) preserves UFR (index 0) and cycles the other 3.
            idx = good[0]
            if idx == 1:      # UFL -> UFR
                rec.do("y'")
            elif idx == 2:    # UBL -> UFR
                rec.do("y2")
            elif idx == 3:    # UBR -> UFR
                rec.do("y")

        rec.do(*ALGO_NIKLAS)

    raise RuntimeError("Failed to position yellow corners")


def _orient_yellow_corners(rec: _MoveRecorder) -> None:
    cube = rec.cube
    y_color = cube.center_color(TOP)

    for _ in range(4):
        if cube.color(TOP, 2, 2) != y_color:
            for _ in range(6):
                if cube.color(TOP, 2, 2) == y_color:
                    break
                rec.do(*ALGO_RIGHT_CORNER)
            else:
                raise RuntimeError("Failed to orient yellow corner at UFR")
        rec.do("U")

    # Final U alignment so all side stickers match their centers.
    for u_turns in range(4):
        if cube.is_solved():
            return
        if u_turns < 3:
            rec.do("U")

    if not cube.is_solved():
        raise RuntimeError("Cube is not solved after orienting yellow corners")


def solve_beginners_method(
    cube: RubiksCube,
    colors_only_nets: bool = False,
    simplify: bool = False,
) -> SolveResult:
    """Solve a copy of `cube` using the Beginner's Method.

    The input `cube` is not mutated. Returns a SolveResult containing every
    stage's name, move list, and resulting cube state.

    If `simplify=True`, redundant consecutive same-axis moves within each stage
    are collapsed (e.g., ``U U U -> U'``, ``D2 D' -> D``, ``U y' U y' U y' -> U' y``)
    while preserving every Beginner's Method stage boundary.
    """
    working = cube.copy()
    initial_state = working.to_list()
    rec = _MoveRecorder(working)
    stages: List[StageResult] = []

    if working.is_solved():
        return SolveResult(
            initial_state=initial_state,
            stages=[],
            solved=True,
            solved_state=working.to_list(),
        )

    _orient_white_to_top(rec)
    orient_moves = rec._current
    if orient_moves:
        stages.append(rec.finish_stage("Orient White to Top", colors_only=colors_only_nets, simplify=simplify))

    _solve_white_cross(rec)
    stages.append(rec.finish_stage("White Cross", colors_only=colors_only_nets, simplify=simplify))

    _solve_white_corners(rec)
    stages.append(rec.finish_stage("White Corners (First Layer)", colors_only=colors_only_nets, simplify=simplify))

    rec.do("x2")
    stages.append(rec.finish_stage("Flip Cube (Yellow on Top)", colors_only=colors_only_nets, simplify=simplify))

    _solve_middle_layer(rec)
    stages.append(rec.finish_stage("Middle Layer Edges", colors_only=colors_only_nets, simplify=simplify))

    _solve_yellow_cross(rec)
    stages.append(rec.finish_stage("Yellow Cross", colors_only=colors_only_nets, simplify=simplify))

    _align_yellow_edges(rec)
    stages.append(rec.finish_stage("Align Yellow Cross Edges", colors_only=colors_only_nets, simplify=simplify))

    _position_yellow_corners(rec)
    stages.append(rec.finish_stage("Position Yellow Corners", colors_only=colors_only_nets, simplify=simplify))

    _orient_yellow_corners(rec)
    stages.append(rec.finish_stage("Orient Yellow Corners (Solved)", colors_only=colors_only_nets, simplify=simplify))

    return SolveResult(
        initial_state=initial_state,
        stages=stages,
        solved=working.is_solved(),
        solved_state=working.to_list(),
    )
