"""CI (DESIGN section 12, item 12): the workflow file installs the pinned ranges and runs the offline suite. GitHub reads
workflows only from the repository root; see code/README.md for moving it. The test reads the file as text."""
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"


def test_the_workflow_installs_requirements_and_runs_the_offline_suite():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "pip install -r requirements.txt" in text
    assert "python -m pytest" in text
    assert "OPENAI" not in text and "AZURE_API_KEY" not in text and "TAVILY_API_KEY" not in text
