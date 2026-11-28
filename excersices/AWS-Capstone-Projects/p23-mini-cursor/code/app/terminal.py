"""Terminal display: live steps, coloured diffs and the approval prompt. Colours are for the human only; the model never sees them."""

from __future__ import annotations

GREEN, CYAN, YELLOW, RED, DIM, BOLD, RESET = (
    "\033[32m", "\033[36m", "\033[33m", "\033[31m", "\033[2m", "\033[1m", "\033[0m",
)
REFUSAL_MARKERS = ("refused", "error", "REJECTED")


def show_step(line: str) -> None:
    """Print one live step: '-> tool(args)' in cyan, '<- result' in dim, red when a guard or tool said no."""
    if line.startswith("->"):
        print(f"{CYAN} {line}{RESET}")
    elif line.startswith("<-"):
        colour = RED if any(marker in line for marker in REFUSAL_MARKERS) else DIM
        print(f"{colour} {line}{RESET}")
    else:
        print(line)


def ask_approval(request: str) -> bool:
    """Show what is about to happen (a diff for a write, the command for pytest) and wait for y. Anything else is no."""
    title, _, body = request.partition("\n")
    print(f"\n{YELLOW}{BOLD} Approval needed: {title}{RESET}")
    for line in body.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            colour = GREEN
        elif line.startswith("-") and not line.startswith("---"):
            colour = RED
        else:
            colour = DIM
        print(f" {colour}{line}{RESET}")
    try:
        answer = input(f"{YELLOW} Allow? [y/N] {RESET}")
    except (EOFError, KeyboardInterrupt):
        return False
    return answer.strip().lower() in ("y", "yes")
