import argparse
import sys
from pathlib import Path
from typing import Dict, Tuple, List, Set

# Ensure we can import arena and related modules from src/
ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from arena import Arena  # type: ignore


def run_single_game(pacman_id: str, ghost_id: str) -> Tuple[int, bool]:
    """Run a single arena game and return (steps, loaded_ok).

    - steps: total steps as reported by Arena (>=1 if started, 0 if load failed).
    - loaded_ok: False if agent loading failed (SystemExit from load_agents).
    """
    # Configure arena with fixed parameters requested by the user
    arena = Arena(
        pacman_id=pacman_id,
        ghost_id=ghost_id,
        submissions_dir=str(ROOT / "submissions"),
        max_steps=200,
        visualize=False,
        delay=0.1,
        step_timeout=1.0,
        deterministic_starts=True,
        capture_distance_threshold=2,
        pacman_speed=2,
        pacman_obs_radius=5,
        ghost_obs_radius=5,
    )

    try:
        arena.load_agents()
    except SystemExit:
        # Agent load failed; record as error
        return 0, False

    result, stats = arena.run_game()
    steps = int(stats.get("total_steps", 0))
    return steps, True


def run_tournament(role: str, student_id: str,
                   min_id: int = 1, max_id: int = 25):
    """Run a tournament for a given student ID.

    Args:
        role: 'seek' (student plays Pacman) or 'hide' (student plays Ghost).
        student_id: the ID of the student agent under evaluation.
        min_id, max_id: range of opponent IDs (inclusive).
    """
    ids = [str(i) for i in range(min_id, max_id + 1)]

    total_steps_pacman = 0
    good_games_pacman = 0
    total_steps_ghost = 0
    good_games_ghost = 0

    buggy_agents: Set[str] = set()
    # Detailed per-match error logs (load failure or 1-step game)
    # Each line also encodes an error_id = id được quy là gây lỗi.
    error_logs: List[str] = []

    for opp_id in ids:
        # Pacman / Ghost assignment based on role
        if role == "seek":
            pacman_id = student_id
            ghost_id = opp_id
        else:  # role == "hide"
            pacman_id = opp_id
            ghost_id = student_id

        print(f"\n=== Match: Pacman={pacman_id} vs Ghost={ghost_id} ===")

        steps, loaded_ok = run_single_game(pacman_id, ghost_id)

        # Xác định error_id: id nào được quy là gây lỗi trong cặp này.
        if pacman_id == ghost_id:
            error_id = pacman_id
        elif student_id == pacman_id:
            error_id = ghost_id
        elif student_id == ghost_id:
            error_id = pacman_id
        else:
            # Trường hợp lý thuyết không xảy ra, fallback chọn Pacman.
            error_id = pacman_id

        if not loaded_ok:
            msg = (
                f"error_id={error_id} | LOAD-FAIL: role={role}, match Pacman={pacman_id} vs Ghost={ghost_id}"
            )
            print(f"  ! {msg}")
            error_logs.append(msg)
            buggy_agents.add(pacman_id)
            buggy_agents.add(ghost_id)
            continue

        print(f"  -> Total steps: {steps}")

        # A "non-error" game is defined as not ending in 1 step
        if steps <= 1:
            msg = (
                f"error_id={error_id} | GAME-ERROR(1-step): role={role}, match Pacman={pacman_id} vs Ghost={ghost_id}"
            )
            print(f"  ! {msg}")
            error_logs.append(msg)
            buggy_agents.add(pacman_id)
            buggy_agents.add(ghost_id)
            continue

        # Accumulate statistics for averages A (Pacman) and B (Ghost)
        if role == "seek":
            # student_id is Pacman
            total_steps_pacman += steps
            good_games_pacman += 1
        else:
            # student_id is Ghost
            total_steps_ghost += steps
            good_games_ghost += 1

    # Compute averages
    A = (total_steps_pacman / good_games_pacman) if good_games_pacman > 0 else 0.0
    B = (total_steps_ghost / good_games_ghost) if good_games_ghost > 0 else 0.0

    print("\n===== TOURNAMENT SUMMARY =====")
    print(f"Student ID: {student_id}")
    print(f"Role evaluated this run: {role}")
    print(f"Pacman games counted: {good_games_pacman}")
    print(f"Ghost games counted:  {good_games_ghost}")
    print(f"A (Pacman avg steps) = {A:.3f}")
    print(f"B (Ghost  avg steps) = {B:.3f}")
    print(f"A - B = {A - B:.3f}")

    if buggy_agents:
        bug_list = ", ".join(sorted(buggy_agents))
        print(f"\nBuggy agents detected (load failure or 1-step games): {bug_list}")
    else:
        print("\nNo buggy agents detected.")

    if error_logs:
        print("\nDetailed error log:")
        for line in error_logs:
            print(f"  - {line}")

    # Return stats so callers (e.g., combined 'both' role) can reuse them
    return A, B, buggy_agents, good_games_pacman, good_games_ghost, error_logs


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run a tournament where one student ID plays against all IDs in "
            "[1..25], as either seeker (Pacman) or hider (Ghost)."
        )
    )

    parser.add_argument(
        "--role",
        choices=["seek", "hide", "both"],
        default="both",
        help=(
            "Role of the evaluated agent: 'seek' (Pacman), 'hide' (Ghost), "
            "or 'both' (run as both seeker and hider; default)."
        ),
    )

    parser.add_argument(
        "--id",
        required=True,
        help="Student ID of the agent being evaluated (e.g., '7')",
    )

    parser.add_argument(
        "--min-id",
        type=int,
        default=1,
        help="Minimum opponent ID (inclusive, default=1)",
    )

    parser.add_argument(
        "--max-id",
        type=int,
        default=25,
        help="Maximum opponent ID (inclusive, default=25)",
    )

    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help=(
            "Number of times to repeat the tournament for averaging "
            "(default=1; if >1, a repeat summary is shown)"
        ),
    )

    args = parser.parse_args(argv)

    # Sanitize repeat to be at least 1
    repeat = args.repeat if args.repeat and args.repeat > 0 else 1

    if args.min_id > args.max_id:
        print("Error: --min-id must be <= --max-id")
        return 1

    # Single-role evaluation
    if args.role in ("seek", "hide"):
        A_values: List[float] = []
        B_values: List[float] = []

        for r in range(1, repeat + 1):
            if repeat > 1:
                print(f"\n######## TOURNAMENT RUN {r}/{repeat} ########")

            A, B, *_ = run_tournament(
                role=args.role,
                student_id=args.id,
                min_id=args.min_id,
                max_id=args.max_id,
            )
            A_values.append(A)
            B_values.append(B)

        # Repeat summary only when user requests repeat > 1
        if repeat > 1:
            A_avg = sum(A_values) / len(A_values) if A_values else 0.0
            B_avg = sum(B_values) / len(B_values) if B_values else 0.0

            print("\n===== REPEAT SUMMARY =====")
            print(f"Repeat count: {repeat}")
            print(f"Average A (Pacman avg steps) over repeats = {A_avg:.3f}")
            print(f"Average B (Ghost  avg steps) over repeats = {B_avg:.3f}")

        return 0

    # Combined evaluation: run both as Pacman (seek) and as Ghost (hide)
    A_repeats: List[float] = []
    B_repeats: List[float] = []

    print("\n######## COMBINED TOURNAMENT (BOTH ROLES) ########")
    print(f"Student ID: {args.id}")

    for r in range(1, repeat + 1):
        if repeat > 1:
            print(f"\n====== REPEAT {r}/{repeat} ======")

        print("\n--- Running as SEEK (Pacman vs all Ghosts) ---")
        A_seek, B_seek, bugs_seek, gp_seek, gg_seek, logs_seek = run_tournament(
            role="seek",
            student_id=args.id,
            min_id=args.min_id,
            max_id=args.max_id,
        )

        print("\n--- Running as HIDE (Ghost vs all Pacmen) ---")
        A_hide, B_hide, bugs_hide, gp_hide, gg_hide, logs_hide = run_tournament(
            role="hide",
            student_id=args.id,
            min_id=args.min_id,
            max_id=args.max_id,
        )

        # By definition: A is Pacman avg when student plays Pacman (seek run),
        # B is Ghost avg when student plays Ghost (hide run).
        A = A_seek
        B = B_hide

        print("\n===== COMBINED SUMMARY (BOTH ROLES) =====")
        print(f"A (Pacman avg steps as seeker) = {A:.3f}")
        print(f"B (Ghost  avg steps as hider)  = {B:.3f}")
        print(f"A - B = {A - B:.3f}")

        all_buggy = set(bugs_seek) | set(bugs_hide)
        if all_buggy:
            bug_list = ", ".join(sorted(all_buggy))
            print(f"\nBuggy agents detected across both roles: {bug_list}")
        else:
            print("\nNo buggy agents detected across both roles.")

        all_logs = list(logs_seek) + list(logs_hide)
        if all_logs:
            print("\nDetailed error log across both roles:")
            for line in all_logs:
                print(f"  - {line}")

        A_repeats.append(A)
        B_repeats.append(B)

    # Final repeat summary only if repeat > 1
    if repeat > 1:
        A_repeat_avg = sum(A_repeats) / len(A_repeats) if A_repeats else 0.0
        B_repeat_avg = sum(B_repeats) / len(B_repeats) if B_repeats else 0.0

        print("\n===== REPEAT SUMMARY (BOTH ROLES) =====")
        print(f"Repeat count: {repeat}")
        print(f"Average A (Pacman avg steps) across repeats = {A_repeat_avg:.3f}")
        print(f"Average B (Ghost  avg steps) across repeats  = {B_repeat_avg:.3f}")
        print(f"A - B = {A_repeat_avg - B_repeat_avg:.3f}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
