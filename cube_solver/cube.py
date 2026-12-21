"""Core 3x3 Rubik's Cube representation, moves, rotations, and scrambling.

Face indexing (standard unfolded net, each face viewed from outside):
    0: Top    (U, White  'W')
    1: Left   (L, Red    'R')
    2: Front  (F, Green  'G')
    3: Right  (R, Orange 'O')
    4: Back   (B, Blue   'B')
    5: Bottom (D, Yellow 'Y')

Net layout:
          [0: U]
    [1: L][2: F][3: R][4: B]
          [5: D]

Stickers retain unique numbered labels (e.g., 'W1'..'W9') so orientation
and exact permutation invariants can be inspected and tested. Color checks
always compare the leading character (sticker[0]).
"""

from __future__ import annotations

import random
from typing import Iterable, List, Optional, Sequence

import numpy as np

TOP = 0
LEFT = 1
FRONT = 2
RIGHT = 3
BACK = 4
BOTTOM = 5

FACE_NAMES = ("top", "left", "front", "right", "back", "bottom")
FACE_COLORS = ("W", "R", "G", "O", "B", "Y")
FACE_LETTERS = ("U", "L", "F", "R", "B", "D")

# Opposite face pairs for avoiding redundant scramble moves on the same axis.
_MOVE_AXIS = {
    "U": 0, "D": 0,
    "L": 1, "R": 1,
    "F": 2, "B": 2,
}


def _make_solved_state() -> np.ndarray:
    """Create a fresh 6x3x3 solved cube with numbered sticker labels."""
    faces = []
    for color in FACE_COLORS:
        labels = [f"{color}{i}" for i in range(1, 10)]
        faces.append(np.array(labels, dtype="<U2").reshape(3, 3))
    return np.stack(faces, axis=0)


class RubiksCube:
    """Mutable 3x3 Rubik's Cube supporting WCA turns, rotations, and slices."""

    def __init__(self, state: Optional[np.ndarray] = None) -> None:
        if state is None:
            self.state = _make_solved_state()
        else:
            arr = np.array(state, dtype="<U2", copy=True)
            if arr.shape != (6, 3, 3):
                raise ValueError(f"Expected cube state shape (6, 3, 3), got {arr.shape}")
            self.state = arr
        self._move_map = {
            "U": self._u,
            "L": self._l,
            "F": self._f,
            "R": self._r,
            "B": self._b,
            "D": self._d,
            "x": self._x,
            "y": self._y,
            "z": self._z,
            "M": self._m,
            "E": self._e,
            "S": self._s,
        }

    # ------------------------------------------------------------------
    # Copying & inspection
    # ------------------------------------------------------------------

    def copy(self) -> "RubiksCube":
        """Return an independent deep copy of this cube."""
        return RubiksCube(self.state)

    def to_list(self) -> List[List[List[str]]]:
        """Return the cube state as nested Python lists (JSON-friendly)."""
        return self.state.tolist()

    def color(self, face: int, row: int, col: int) -> str:
        """Return the single-letter color code at (face, row, col)."""
        return str(self.state[face, row, col])[0]

    def sticker(self, face: int, row: int, col: int) -> str:
        """Return the full numbered sticker label at (face, row, col)."""
        return str(self.state[face, row, col])

    def center_color(self, face: int) -> str:
        """Return the color letter of a face's center sticker."""
        return self.color(face, 1, 1)

    def is_face_solved(self, face_index: int) -> bool:
        """Return True if all 9 stickers on the face share its center color."""
        center = self.center_color(face_index)
        face = self.state[face_index]
        return all(str(s)[0] == center for s in face.flat)

    def is_solved(self) -> bool:
        """Return True if every face is monochrome matching its center."""
        return all(self.is_face_solved(i) for i in range(6))

    def is_exact_solved(self) -> bool:
        """Return True if every numbered sticker matches the initial solved array."""
        return bool(np.array_equal(self.state, _make_solved_state()))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, RubiksCube):
            return NotImplemented
        return bool(np.array_equal(self.state, other.state))

    # ------------------------------------------------------------------
    # Basic clockwise face turns (looking directly at each face)
    # ------------------------------------------------------------------

    def _snapshot(self):
        return (
            self.state[TOP].copy(),
            self.state[LEFT].copy(),
            self.state[FRONT].copy(),
            self.state[RIGHT].copy(),
            self.state[BACK].copy(),
            self.state[BOTTOM].copy(),
        )

    def _u(self) -> None:
        u, l, f, r, b, _ = self._snapshot()
        self.state[TOP] = np.rot90(u, -1)
        self.state[LEFT][0, :] = f[0, :]
        self.state[BACK][0, :] = l[0, :]
        self.state[RIGHT][0, :] = b[0, :]
        self.state[FRONT][0, :] = r[0, :]

    def _d(self) -> None:
        _, l, f, r, b, d = self._snapshot()
        self.state[BOTTOM] = np.rot90(d, -1)
        self.state[RIGHT][2, :] = f[2, :]
        self.state[BACK][2, :] = r[2, :]
        self.state[LEFT][2, :] = b[2, :]
        self.state[FRONT][2, :] = l[2, :]

    def _f(self) -> None:
        u, l, f, r, _, d = self._snapshot()
        self.state[FRONT] = np.rot90(f, -1)
        self.state[RIGHT][:, 0] = u[2, :]
        self.state[BOTTOM][0, :] = r[:, 0][::-1]
        self.state[LEFT][:, 2] = d[0, :]
        self.state[TOP][2, :] = l[:, 2][::-1]

    def _b(self) -> None:
        u, l, _, r, b, d = self._snapshot()
        self.state[BACK] = np.rot90(b, -1)
        self.state[LEFT][:, 0] = u[0, :][::-1]
        self.state[BOTTOM][2, :] = l[:, 0]
        self.state[RIGHT][:, 2] = d[2, :][::-1]
        self.state[TOP][0, :] = r[:, 2]

    def _r(self) -> None:
        u, _, f, r, b, d = self._snapshot()
        self.state[RIGHT] = np.rot90(r, -1)
        self.state[TOP][:, 2] = f[:, 2]
        self.state[BACK][:, 0] = u[:, 2][::-1]
        self.state[BOTTOM][:, 2] = b[:, 0][::-1]
        self.state[FRONT][:, 2] = d[:, 2]

    def _l(self) -> None:
        u, l, f, _, b, d = self._snapshot()
        self.state[LEFT] = np.rot90(l, -1)
        self.state[FRONT][:, 0] = u[:, 0]
        self.state[BOTTOM][:, 0] = f[:, 0]
        self.state[BACK][:, 2] = d[:, 0][::-1]
        self.state[TOP][:, 0] = b[:, 2][::-1]

    # ------------------------------------------------------------------
    # Whole-cube rotations (WCA convention: x follows R, y follows U, z follows F)
    # ------------------------------------------------------------------

    def _x(self) -> None:
        u, l, f, r, b, d = self._snapshot()
        self.state[TOP] = f
        self.state[BACK] = np.rot90(u, 2)
        self.state[BOTTOM] = np.rot90(b, 2)
        self.state[FRONT] = d
        self.state[RIGHT] = np.rot90(r, -1)
        self.state[LEFT] = np.rot90(l, 1)

    def _y(self) -> None:
        u, l, f, r, b, d = self._snapshot()
        self.state[LEFT] = f
        self.state[BACK] = l
        self.state[RIGHT] = b
        self.state[FRONT] = r
        self.state[TOP] = np.rot90(u, -1)
        self.state[BOTTOM] = np.rot90(d, 1)

    def _z(self) -> None:
        u, l, f, r, b, d = self._snapshot()
        self.state[RIGHT] = np.rot90(u, -1)
        self.state[BOTTOM] = np.rot90(r, -1)
        self.state[LEFT] = np.rot90(d, -1)
        self.state[TOP] = np.rot90(l, -1)
        self.state[FRONT] = np.rot90(f, -1)
        self.state[BACK] = np.rot90(b, 1)

    # ------------------------------------------------------------------
    # Slice moves (WCA convention: M follows L, E follows D, S follows F)
    # ------------------------------------------------------------------

    def _m(self) -> None:
        self._l(); self._l(); self._l()  # L'
        self._r()                        # R
        self._x(); self._x(); self._x()  # x'

    def _e(self) -> None:
        self._d(); self._d(); self._d()  # D'
        self._u()                        # U
        self._y(); self._y(); self._y()  # y'

    def _s(self) -> None:
        self._f(); self._f(); self._f()  # F'
        self._b()                        # B
        self._z()                        # z

    # ------------------------------------------------------------------
    # Public move API
    # ------------------------------------------------------------------

    def apply_move(self, move: str) -> None:
        """Apply a single move token (e.g., 'U', \"R'\", 'F2', \"U'2\", 'x', 'M')."""
        base, turns = parse_move(move)
        if base not in self._move_map:
            raise ValueError(f"Invalid move: {move!r}")
        fn = self._move_map[base]
        for _ in range(turns):
            fn()

    def apply_moves(self, moves: Iterable[str]) -> List[str]:
        """Apply an iterable of move tokens and return them as a list."""
        applied: List[str] = []
        for move in moves:
            self.apply_move(move)
            applied.append(move)
        return applied

    def scramble(self, length: int = 20, seed: Optional[int] = None) -> List[str]:
        """Apply a random sequence of face turns avoiding redundant moves.

        Returns the list of scramble moves applied.
        """
        if length < 0:
            raise ValueError("Scramble length must be non-negative")
        rng = random.Random(seed)
        faces = FACE_LETTERS
        modifiers = ("", "'", "2")
        moves: List[str] = []
        prev_face: Optional[str] = None
        prev_axis: Optional[int] = None
        prev_prev_axis: Optional[int] = None

        for _ in range(length):
            candidates = []
            for f in faces:
                axis = _MOVE_AXIS[f]
                if f == prev_face:
                    continue
                # Avoid A B A' style sequences on the same axis (e.g. R L R).
                if prev_axis == axis and prev_prev_axis == axis:
                    continue
                candidates.append(f)
            face = rng.choice(candidates)
            move = face + rng.choice(modifiers)
            moves.append(move)
            prev_prev_axis = prev_axis
            prev_axis = _MOVE_AXIS[face]
            prev_face = face

        self.apply_moves(moves)
        return moves

    # ------------------------------------------------------------------
    # Formatting
    # ------------------------------------------------------------------

    def format_net(self, colors_only: bool = False) -> str:
        """Render the cube as an unfolded ASCII net."""
        def fmt_cell(face: int, r: int, c: int) -> str:
            return self.color(face, r, c) if colors_only else self.sticker(face, r, c)

        def fmt_row(face: int, r: int) -> str:
            return " ".join(fmt_cell(face, r, c) for c in range(3))

        cell_w = 1 if colors_only else 2
        block_w = cell_w * 3 + 2  # 3 cells + 2 spaces
        indent = " " * (block_w + 3)

        lines: List[str] = []
        # Top face
        for r in range(3):
            lines.append(f"{indent}{fmt_row(TOP, r)}")
        lines.append("")
        # Middle band: Left, Front, Right, Back
        for r in range(3):
            row_str = "   ".join(fmt_row(f, r) for f in (LEFT, FRONT, RIGHT, BACK))
            lines.append(row_str)
        lines.append("")
        # Bottom face
        for r in range(3):
            lines.append(f"{indent}{fmt_row(BOTTOM, r)}")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.format_net()


VALID_BASE_MOVES = frozenset({"U", "L", "F", "R", "B", "D", "x", "y", "z", "M", "E", "S"})


def parse_move(move: str) -> tuple[str, int]:
    """Parse a move string into (base_move, quarter_turns_cw in {1, 2, 3})."""
    if not isinstance(move, str) or not move:
        raise ValueError(f"Invalid move: {move!r}")
    base = move[0]
    suffix = move[1:]
    if base not in VALID_BASE_MOVES:
        raise ValueError(f"Invalid base move in {move!r}")
    if suffix == "":
        return base, 1
    if suffix == "'":
        return base, 3
    if suffix in ("2", "'2", "2'"):
        return base, 2
    raise ValueError(f"Invalid move suffix in {move!r}")


def invert_move(move: str) -> str:
    """Return the exact inverse of a move token."""
    base, turns = parse_move(move)
    if turns == 1:
        return f"{base}'"
    if turns == 3:
        return base
    return f"{base}2"


def invert_sequence(moves: Sequence[str]) -> List[str]:
    """Return the inverse of a move sequence (reversed, each move inverted)."""
    return [invert_move(m) for m in reversed(moves)]


# Coaxial move groups that commute with one another around the same 3D axis.
_COMMUTING_AXIS_GROUP = {
    "U": 0, "D": 0, "y": 0,
    "L": 1, "R": 1, "x": 1,
    "F": 2, "B": 2, "z": 2,
}
_AXIS_CANONICAL_ORDER = {
    0: ("U", "D", "y"),
    1: ("L", "R", "x"),
    2: ("F", "B", "z"),
}


def _format_move(base: str, turns_mod_4: int) -> Optional[str]:
    t = turns_mod_4 % 4
    if t == 0:
        return None
    if t == 1:
        return base
    if t == 2:
        return f"{base}2"
    return f"{base}'"


def simplify_moves(moves: Sequence[str]) -> List[str]:
    """Collapse redundant consecutive coaxial moves without changing cube state.

    Merges adjacent same-face/rotation turns modulo 4 and recombines commuting
    same-axis runs (e.g. ``U U U -> U'``, ``D2 D' -> D``, ``U y' U y' U y' -> U' y``).
    Non-coaxial slice moves (M/E/S) act as barriers (consecutive identical slices
    still merge).
    """
    out: List[str] = []
    i = 0
    n = len(moves)

    while i < n:
        base, turns = parse_move(moves[i])
        axis = _COMMUTING_AXIS_GROUP.get(base)
        if axis is None:
            # Slice move (M/E/S): only combine consecutive identical bases.
            total = turns
            i += 1
            while i < n:
                nb, nt = parse_move(moves[i])
                if nb != base:
                    break
                total += nt
                i += 1
            tok = _format_move(base, total)
            if tok is not None:
                out.append(tok)
            continue

        # Collect maximal run on this commuting axis.
        counts = {b: 0 for b in _AXIS_CANONICAL_ORDER[axis]}
        while i < n:
            nb, nt = parse_move(moves[i])
            if _COMMUTING_AXIS_GROUP.get(nb) != axis:
                break
            counts[nb] += nt
            i += 1

        for b in _AXIS_CANONICAL_ORDER[axis]:
            tok = _format_move(b, counts[b])
            if tok is not None:
                out.append(tok)

    # Re-run if canceling a group exposed new adjacent same-axis moves.
    if len(out) < len(moves):
        return simplify_moves(out)
    return out
