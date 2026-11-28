"""The nine desk paradigms. Each module exposes NAME and run(task, model) -> Result. LATS runs on its own task (app/lats)."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel

from app.core.schemas import Result, Task
from app.paradigms import (
    chain_of_thought,
    critic,
    direct,
    plan_execute,
    react,
    reflexion,
    self_consistency,
    self_refine,
    tree_of_thoughts,
)

RunFn = Callable[[Task, BaseChatModel], Result]

PARADIGMS: dict[str, RunFn] = {
    direct.NAME: direct.run,
    chain_of_thought.NAME: chain_of_thought.run,
    self_refine.NAME: self_refine.run,
    self_consistency.NAME: self_consistency.run,
    react.NAME: react.run,
    critic.NAME: critic.run,
    reflexion.NAME: reflexion.run,
    tree_of_thoughts.NAME: tree_of_thoughts.run,
    plan_execute.NAME: plan_execute.run,
}
