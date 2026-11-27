"""Dependency waves: group tasks so that each wave runs after every wave before it. Plain Python, no model."""


def waves_of(deps_by_id: dict[int, list[int]]) -> list[list[int]]:
    """Kahn's algorithm. Wave 1 holds the tasks with no dependencies; each later wave holds the tasks whose
    dependencies all sit in earlier waves. Raises ValueError when the graph has a cycle."""
    remaining = {task_id: set(deps) for task_id, deps in deps_by_id.items()}
    done: set[int] = set()
    waves: list[list[int]] = []
    while remaining:
        ready = sorted(task_id for task_id, deps in remaining.items() if deps <= done)
        if not ready:
            raise ValueError(f"dependency cycle among tasks {sorted(remaining)}")
        waves.append(ready)
        done.update(ready)
        for task_id in ready:
            del remaining[task_id]
    return waves
