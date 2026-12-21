"""CLI entry point: scramble a Rubik's Cube, solve it step by step, and optionally export JSON."""

from __future__ import annotations

import argparse
from typing import Optional, Sequence

from .cube import RubiksCube
from .export import export_run_to_json
from .solver import solve_beginners_method


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scramble a 3x3 Rubik's Cube and solve it with the Beginner's Method."
    )
    parser.add_argument(
        "--scramble-length",
        type=int,
        default=20,
        help="Number of random face turns in the scramble (default: 20).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible scrambles.",
    )
    parser.add_argument(
        "--colors-only",
        action="store_true",
        help="Print single-letter color codes instead of numbered stickers (W1..W9).",
    )
    parser.add_argument(
        "--simplify",
        action="store_true",
        help="Collapse redundant consecutive same-axis moves within each stage (cleaner for animation).",
    )
    parser.add_argument(
        "--export-json",
        type=str,
        default=None,
        help="Optional path to save the full scramble + solve run as JSON (for Blender).",
    )
    args = parser.parse_args(argv)

    cube = RubiksCube()
    scramble = cube.scramble(length=args.scramble_length, seed=args.seed)

    print("=== SCRAMBLE ===")
    print(f"Seed: {args.seed if args.seed is not None else 'random'}")
    print(f"Moves ({len(scramble)}): {' '.join(scramble)}")
    print()
    print(cube.format_net(colors_only=args.colors_only))
    print()

    result = solve_beginners_method(
        cube,
        colors_only_nets=args.colors_only,
        simplify=args.simplify,
    )

    print("=== SOLUTION (BEGINNER'S METHOD) ===")
    for idx, stage in enumerate(result.stages, start=1):
        print(f"\n--- Step {idx}: {stage.stage} ({stage.move_count} moves) ---")
        print(f"Moves: {' '.join(stage.moves)}")
        print()
        print(stage.state_net)

    print("\n=== SUMMARY ===")
    for idx, stage in enumerate(result.stages, start=1):
        print(f"  {idx}. {stage.stage:<32} {stage.move_count:>3} moves")
    print(f"  Total solution moves: {result.total_moves}")
    print(f"  Solved: {result.solved}")

    # Independent replay verification from a fresh solved cube
    verify = RubiksCube()
    verify.apply_moves(scramble)
    verify.apply_moves(result.all_moves)
    print(f"  Replay verified: {verify.is_solved()}")

    if args.export_json:
        out_path = export_run_to_json(args.export_json, scramble, result, seed=args.seed)
        print(f"  Exported JSON: {out_path}")

    return 0 if (result.solved and verify.is_solved()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
