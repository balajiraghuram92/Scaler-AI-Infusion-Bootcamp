"""Finance contracts: the dependency-graph plan, one company's metrics form, and the validator's report card.
Money and ratios are Decimal. An unknown value is None, never 0."""
from decimal import Decimal
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.fin.waves import waves_of

MAX_TASKS = 7  # the site's plan for the NVIDIA, AMD and Intel question has seven tasks


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


DataSource = Literal["financial_api", "sec_filing", "web_search"]


class SubTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(ge=1)
    description: str = Field(min_length=1, max_length=300)
    data_sources: list[DataSource] = Field(default_factory=list)
    dependencies: list[int] = Field(default_factory=list)  # ids that must be COMPLETED first
    ticker: str | None = Field(default=None, pattern=r"^[A-Z]{1,5}$")  # set when the task is about one company
    status: TaskStatus = TaskStatus.PENDING  # only our code moves this


class PlanReply(BaseModel):
    """What the planner model returns: the tasks. The graph rules are checked here, once."""

    model_config = ConfigDict(extra="forbid")

    sub_tasks: list[SubTask] = Field(min_length=1, max_length=MAX_TASKS)

    @model_validator(mode="after")
    def _check_graph(self) -> "PlanReply":
        ids = [task.id for task in self.sub_tasks]
        if len(set(ids)) != len(ids):
            raise ValueError("task ids must be unique")
        known = set(ids)
        for task in self.sub_tasks:
            if task.id in task.dependencies:
                raise ValueError(f"task {task.id} depends on itself")
            unknown = [dep for dep in task.dependencies if dep not in known]
            if unknown:
                raise ValueError(f"task {task.id} depends on unknown task(s) {unknown}")
        waves_of({task.id: task.dependencies for task in self.sub_tasks})  # raises on a cycle
        return self


class FinancePlan(PlanReply):
    question: str


class CompanyMetrics(BaseModel):
    """One company's clean numbers: revenue in $ millions, ratios in percent, P/E in times. Unknown is None."""

    model_config = ConfigDict(extra="forbid")

    ticker: str
    fiscal_year: int = Field(ge=1990, le=2100)  # named by the calendar year the fiscal year ends in
    year_end_month: int = Field(ge=1, le=12)
    revenue: Decimal | None = None
    revenue_growth: Decimal | None = None  # % versus the prior fiscal year
    eps: Decimal | None = None
    gross_margin: Decimal | None = None
    operating_margin: Decimal | None = None
    pe_ratio: Decimal | None = None
    market_cap: Decimal | None = None  # $ millions


class ValidationResult(BaseModel):
    """The checker's report card: errors block the memo, warnings travel into it, gaps trigger a re-plan."""

    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
