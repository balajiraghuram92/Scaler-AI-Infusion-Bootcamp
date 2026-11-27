"""Fixed limits for one question. Change them here; the model cannot change them."""

from __future__ import annotations

from dataclasses import dataclass

# Arguments after the interpreter path. The runner adds sys.executable in front.
PYTEST_ARGV: tuple[str, ...] = ("-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider")


@dataclass(frozen=True)
class Limits:
    max_steps: int = 12  # model replies per question
    max_writes: int = 5  # approved write_file calls per question
    test_timeout_s: int = 60  # wall-clock limit for one pytest run
    command_timeout_s: int = 30  # wall-clock limit for one run_command call
    max_read_chars: int = 20_000  # longer files are cut and cannot be written back
    max_output_chars: int = 4_000  # tool output sent back to the model


DEFAULT_LIMITS = Limits()
