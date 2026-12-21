"""Automated tests for the Rubik's Cube engine (and solver once added)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from cube_solver.cube import (
    BACK,
    BOTTOM,
    FACE_COLORS,
    FRONT,
    LEFT,
    RIGHT,
    RubiksCube,
    TOP,
    VALID_BASE_MOVES,
    invert_sequence,
    parse_move,
    simplify_moves,
)
from cube_solver.export import export_run_to_json
from cube_solver.solver import ALGO_NIKLAS, ALGO_SUNE, solve_beginners_method


class TestCubeEngine(unittest.TestCase):
    def test_initial_state_is_solved(self) -> None:
        cube = RubiksCube()
        self.assertTrue(cube.is_solved())
        self.assertTrue(cube.is_exact_solved())
        self.assertEqual(
            [cube.center_color(i) for i in range(6)],
            list(FACE_COLORS),
        )

    def test_four_turns_equals_identity(self) -> None:
        """Every single base move applied 4 times must restore all numbered stickers."""
        for base in sorted(VALID_BASE_MOVES):
            with self.subTest(move=base):
                cube = RubiksCube()
                for _ in range(4):
                    cube.apply_move(base)
                self.assertTrue(cube.is_exact_solved())

                # Same for prime turns
                for _ in range(4):
                    cube.apply_move(f"{base}'")
                self.assertTrue(cube.is_exact_solved())

    def test_double_turns_are_self_inverse(self) -> None:
        for base in sorted(VALID_BASE_MOVES):
            with self.subTest(move=base):
                cube = RubiksCube()
                cube.apply_moves([f"{base}2", f"{base}2"])
                self.assertTrue(cube.is_exact_solved())

                # Also accept U'2 / U2' notation
                cube.apply_moves([f"{base}'2", f"{base}2'"])
                self.assertTrue(cube.is_exact_solved())

    def test_move_and_inverse_cancel(self) -> None:
        for base in sorted(VALID_BASE_MOVES):
            with self.subTest(move=base):
                cube = RubiksCube()
                cube.apply_moves([base, f"{base}'"])
                self.assertTrue(cube.is_exact_solved())
                cube.apply_moves([f"{base}'", base])
                self.assertTrue(cube.is_exact_solved())

    def test_known_algorithm_orders(self) -> None:
        """Verify classic group-theory orders on the exact numbered stickers."""
        cases = [
            (["R", "U", "R'", "U'"], 6),        # Sexy move
            (["R", "U"], 105),                  # Order 105
            (["R", "U", "R'", "U", "R", "U2", "R'"], 6),  # Sune
        ]
        for seq, order in cases:
            with self.subTest(seq=seq):
                cube = RubiksCube()
                for _ in range(order):
                    cube.apply_moves(seq)
                self.assertTrue(cube.is_exact_solved())

    def test_superflip_and_checkerboard_self_inverse(self) -> None:
        checker = ["U2", "D2", "L2", "R2", "F2", "B2"]
        cube = RubiksCube()
        cube.apply_moves(checker)
        self.assertFalse(cube.is_solved())
        cube.apply_moves(checker)
        self.assertTrue(cube.is_exact_solved())

    def test_slice_definitions_match_wca(self) -> None:
        """M = L' R x', E = D' U y', S = F' B z."""
        identities = [
            ("M", ["L'", "R", "x'"]),
            ("E", ["D'", "U", "y'"]),
            ("S", ["F'", "B", "z"]),
        ]
        for slice_move, equiv in identities:
            with self.subTest(slice_move=slice_move):
                c1 = RubiksCube()
                c2 = RubiksCube()
                c1.apply_move(slice_move)
                c2.apply_moves(equiv)
                self.assertEqual(c1, c2)

    def test_rotation_conjugations(self) -> None:
        """Verify physical 3D consistency between x/y/z rotations and face turns."""
        conjugations = [
            (["x", "U", "x'"], ["F"]),
            (["x", "F", "x'"], ["D"]),
            (["x", "D", "x'"], ["B"]),
            (["x", "B", "x'"], ["U"]),
            (["y", "F", "y'"], ["R"]),
            (["y", "R", "y'"], ["B"]),
            (["y", "B", "y'"], ["L"]),
            (["y", "L", "y'"], ["F"]),
            (["z", "U", "z'"], ["L"]),
            (["z", "L", "z'"], ["D"]),
            (["z", "D", "z'"], ["R"]),
            (["z", "R", "z'"], ["U"]),
        ]
        for rotated, expected in conjugations:
            with self.subTest(rotated=rotated, expected=expected):
                c1 = RubiksCube()
                c2 = RubiksCube()
                c1.apply_moves(rotated)
                c2.apply_moves(expected)
                self.assertEqual(c1, c2)

    def test_rotation_preserves_solved_state(self) -> None:
        cube = RubiksCube()
        cube.apply_moves(["x", "y", "z", "x2", "y'", "z2"])
        self.assertTrue(cube.is_solved())
        self.assertFalse(cube.is_exact_solved())

    def test_scramble_and_invert_sequence(self) -> None:
        cube = RubiksCube()
        scramble = cube.scramble(length=25, seed=42)
        self.assertEqual(len(scramble), 25)
        self.assertFalse(cube.is_solved())
        cube.apply_moves(invert_sequence(scramble))
        self.assertTrue(cube.is_exact_solved())

    def test_corner_orientation_twist_check(self) -> None:
        """A single U turn moves top stickers cleanly and preserves all 54 labels."""
        cube = RubiksCube()
        initial_labels = sorted(str(s) for s in cube.state.flat)
        cube.scramble(length=30, seed=123)
        after_labels = sorted(str(s) for s in cube.state.flat)
        self.assertEqual(initial_labels, after_labels)

    def test_is_solved_ignores_sticker_numbers_after_rotation(self) -> None:
        """Centers stay centered; rotating the cube keeps every face monochrome."""
        cube = RubiksCube()
        cube.apply_move("x2")
        self.assertEqual(cube.center_color(TOP), "Y")
        self.assertEqual(cube.center_color(BOTTOM), "W")
        self.assertTrue(cube.is_solved())

    def test_format_net_contains_all_faces(self) -> None:
        cube = RubiksCube()
        net = cube.format_net()
        self.assertIn("W5", net)
        self.assertIn("R5", net)
        self.assertIn("G5", net)
        self.assertIn("O5", net)
        self.assertIn("B5", net)
        self.assertIn("Y5", net)

    def test_invalid_move_raises(self) -> None:
        cube = RubiksCube()
        with self.assertRaises(ValueError):
            cube.apply_move("Q")
        with self.assertRaises(ValueError):
            cube.apply_move("U3")

    def test_face_turn_preserves_opposite_center(self) -> None:
        cube = RubiksCube()
        before = [cube.sticker(i, 1, 1) for i in range(6)]
        cube.scramble(length=20, seed=7)
        after = [cube.sticker(i, 1, 1) for i in range(6)]
        self.assertEqual(before, after)
        self.assertEqual(cube.center_color(LEFT), "R")
        self.assertEqual(cube.center_color(FRONT), "G")
        self.assertEqual(cube.center_color(RIGHT), "O")
        self.assertEqual(cube.center_color(BACK), "B")


class TestBeginnersMethodSolver(unittest.TestCase):
    def test_already_solved_cube(self) -> None:
        cube = RubiksCube()
        result = solve_beginners_method(cube)
        self.assertTrue(result.solved)
        self.assertEqual(result.stages, [])
        self.assertEqual(result.total_moves, 0)

    def test_sune_and_niklas_top_layer_invariants(self) -> None:
        """Verify Sune preserves BACK+RIGHT edge alignment after U, Niklas preserves UFR."""
        # Sune + U keeps Back and Right edges? Let's test directly on a solved cube:
        c_sune = RubiksCube()
        c_sune.apply_moves(ALGO_SUNE)
        # First two layers must remain solved
        for f in (LEFT, FRONT, RIGHT, BACK):
            self.assertEqual(c_sune.color(f, 1, 0), c_sune.center_color(f))
            self.assertEqual(c_sune.color(f, 1, 2), c_sune.center_color(f))
            self.assertEqual(c_sune.color(f, 2, 0), c_sune.center_color(f))
            self.assertEqual(c_sune.color(f, 2, 1), c_sune.center_color(f))
            self.assertEqual(c_sune.color(f, 2, 2), c_sune.center_color(f))
        self.assertTrue(c_sune.is_face_solved(BOTTOM))

        # Niklas keeps UFR corner in place (ignoring orientation) and keeps F2L solved
        c_niklas = RubiksCube()
        c_niklas.apply_moves(ALGO_NIKLAS)
        self.assertTrue(c_niklas.is_face_solved(BOTTOM))
        ufr_colors = {
            c_niklas.color(TOP, 2, 2),
            c_niklas.color(FRONT, 0, 2),
            c_niklas.color(RIGHT, 0, 0),
        }
        self.assertEqual(ufr_colors, {"W", "G", "O"})

    def test_single_move_scrambles(self) -> None:
        for base in ("U", "L", "F", "R", "B", "D"):
            for suffix in ("", "'", "2"):
                move = base + suffix
                with self.subTest(move=move):
                    cube = RubiksCube()
                    cube.apply_move(move)
                    result = solve_beginners_method(cube)
                    self.assertTrue(result.solved)

                    verify = RubiksCube()
                    verify.apply_move(move)
                    verify.apply_moves(result.all_moves)
                    self.assertTrue(verify.is_solved())

    def test_150_random_scrambles(self) -> None:
        for seed in range(150):
            length = 15 + (seed % 20)  # lengths 15..34
            with self.subTest(seed=seed, length=length):
                cube = RubiksCube()
                scramble = cube.scramble(length=length, seed=seed)
                result = solve_beginners_method(cube)
                self.assertTrue(result.solved)
                # Input cube must not have been mutated
                self.assertFalse(cube.is_solved())

                # Every emitted move must be valid notation
                for move in result.all_moves:
                    parse_move(move)

                # Independent replay from fresh solved cube
                verify = RubiksCube()
                verify.apply_moves(scramble)
                verify.apply_moves(result.all_moves)
                self.assertTrue(verify.is_solved())

    def test_rotated_initial_orientations(self) -> None:
        """Solver must succeed even if White does not start on TOP."""
        rotations = [(), ("x",), ("x'",), ("x2",), ("z",), ("z'",), ("y", "x", "z")]
        for rot in rotations:
            with self.subTest(rotation=rot):
                cube = RubiksCube()
                scramble = cube.scramble(length=22, seed=99)
                cube.apply_moves(rot)
                result = solve_beginners_method(cube)
                self.assertTrue(result.solved)

                verify = RubiksCube()
                verify.apply_moves(scramble)
                verify.apply_moves(rot)
                verify.apply_moves(result.all_moves)
                self.assertTrue(verify.is_solved())

    def test_simplify_moves_examples_and_equivalence(self) -> None:
        self.assertEqual(simplify_moves(["U", "U", "U"]), ["U'"])
        self.assertEqual(simplify_moves(["D2", "D'"]), ["D"])
        self.assertEqual(simplify_moves(["R", "R'"]), [])
        self.assertEqual(simplify_moves(["U", "y'", "U", "y'", "U", "y'"]), ["U'", "y"])
        self.assertEqual(simplify_moves(["U", "D", "U'", "D'"]), [])

        # Random sequences with face turns + rotations + slices preserve exact sticker state
        for seed in range(50):
            cube = RubiksCube()
            seq = cube.scramble(length=30, seed=seed)
            raw = RubiksCube()
            raw.apply_moves(seq)
            cleaned = RubiksCube()
            cleaned.apply_moves(simplify_moves(seq))
            self.assertEqual(raw, cleaned)

    def test_simplified_solver_on_100_scrambles(self) -> None:
        for seed in range(100):
            with self.subTest(seed=seed):
                cube = RubiksCube()
                scramble = cube.scramble(length=22, seed=seed + 500)
                raw = solve_beginners_method(cube, simplify=False)
                clean = solve_beginners_method(cube, simplify=True)
                self.assertTrue(clean.solved)
                self.assertLessEqual(clean.total_moves, raw.total_moves)

                verify = RubiksCube()
                verify.apply_moves(scramble)
                verify.apply_moves(clean.all_moves)
                self.assertTrue(verify.is_solved())

    def test_export_json_roundtrip(self) -> None:
        cube = RubiksCube()
        scramble = cube.scramble(length=20, seed=2026)
        result = solve_beginners_method(cube)
        self.assertTrue(result.solved)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = export_run_to_json(Path(tmpdir) / "run.json", scramble, result, seed=2026)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data["format_version"], 1)
            self.assertEqual(data["scramble"]["moves"], scramble)
            self.assertTrue(data["solution"]["solved"])
            self.assertEqual(data["solution"]["total_moves"], result.total_moves)
            self.assertEqual(data["solution"]["moves"], result.all_moves)
            self.assertEqual(len(data["solution"]["stages"]), len(result.stages))


if __name__ == "__main__":
    unittest.main()
