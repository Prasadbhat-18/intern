from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable

import config  # noqa: F401 - imported for startup validation

from stage1_ocean import CACHE as STAGE1_CACHE, run as run_stage1
from stage2_prospeo import CACHE as STAGE2_CACHE, run as run_stage2
from stage3_eazyreach import CACHE as STAGE3_CACHE, run as run_stage3
from stage4_brevo import run as run_stage4
from utils import file_exists, load_json


def _print_banner(stage_name: str) -> None:
    """Print a compact progress banner after each stage."""
    print(f"🚀 ===== {stage_name} =====")


def _load_or_run(cache_path: str, runner: Callable[..., Any], *args: Any) -> Any:
    """Load a stage result from cache when available, otherwise run it."""
    if file_exists(cache_path):
        print(f"⏭ Loading from cache: {cache_path}")
        return load_json(cache_path)
    return runner(*args)


def main(argv: list[str] | None = None) -> int:
    """Execute the full cold outreach pipeline."""
    arguments = sys.argv[1:] if argv is None else argv

    if not arguments:
        script_name = Path(sys.argv[0]).name or "main.py"
        print(f"⚠ Usage: python {script_name} <seed-domain>")
        print("⚠ Example: python main.py stripe.com")
        return 1

    seed_domain = arguments[0].strip()
    if not seed_domain:
        print("✗ Seed domain cannot be empty.")
        return 1

    print(f"🚀 Starting outreach pipeline for {seed_domain}")

    stage1_results = _load_or_run(STAGE1_CACHE, run_stage1, seed_domain)
    if not stage1_results:
        print("✗ Stage 1 returned no lookalike domains. Pipeline stopped.")
        return 1
    _print_banner("Stage 1 complete")

    stage2_results = _load_or_run(STAGE2_CACHE, run_stage2, stage1_results)
    if not stage2_results:
        print("✗ Stage 2 returned no contacts. Pipeline stopped.")
        return 1
    _print_banner("Stage 2 complete")

    stage3_results = _load_or_run(STAGE3_CACHE, run_stage3, stage2_results)
    _print_banner("Stage 3 complete")

    run_stage4(stage3_results)
    _print_banner("Stage 4 complete")
    print("✓ Pipeline complete!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
