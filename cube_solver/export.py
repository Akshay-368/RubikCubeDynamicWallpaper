"""JSON exporter for sharing scramble & solve runs with Blender."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union

from .cube import FACE_NAMES
from .solver import SolveResult


def build_run_payload(
    scramble_moves: Sequence[str],
    result: SolveResult,
    seed: Optional[int] = None,
) -> Dict[str, object]:
    """Build a JSON-serializable dictionary describing a full scramble + solve run."""
    return {
        "format_version": 1,
        "face_order": list(FACE_NAMES),
        "seed": seed,
        "scramble": {
            "move_count": len(scramble_moves),
            "moves": list(scramble_moves),
        },
        "solution": {
            "solved": result.solved,
            "total_moves": result.total_moves,
            "moves": result.all_moves,
            "stages": [stage.to_dict() for stage in result.stages],
        },
        "initial_state": result.initial_state,
        "solved_state": result.solved_state,
    }


def export_run_to_json(
    output_path: Union[str, Path],
    scramble_moves: Sequence[str],
    result: SolveResult,
    seed: Optional[int] = None,
) -> Path:
    """Write a scramble + solve run to a formatted JSON file and return its path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_run_payload(scramble_moves, result, seed=seed)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path
