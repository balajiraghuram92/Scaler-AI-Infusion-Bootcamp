"""Model router: which tier a task uses, and which providers to try, in order.

Three rules, from the site's router table:
1. simple task      -> small model first (LLM_SMALL_MODEL), then the primary, then the backup
2. complex task     -> primary model, then the backup
3. premium feature  -> primary, then the backup. No separate top-tier model is configured yet, so
                       the premium rule is recorded but uses the same models as rule 2 (ADR-005).
"""

TASK_TIER = {
    "feedback": "simple",
    "generation": "standard",
    "sequencing": "standard",
    "premium_explanation": "premium",
}

TIER_PROVIDERS = {
    "simple": ("small", "primary", "backup"),
    "standard": ("primary", "backup"),
    "premium": ("primary", "backup"),
}


def tier_for(task: str) -> str:
    try:
        return TASK_TIER[task]
    except KeyError as exc:
        raise ValueError(f"unknown task {task!r}; add it to TASK_TIER") from exc


def providers_for(task: str) -> tuple[str, ...]:
    return TIER_PROVIDERS[tier_for(task)]
