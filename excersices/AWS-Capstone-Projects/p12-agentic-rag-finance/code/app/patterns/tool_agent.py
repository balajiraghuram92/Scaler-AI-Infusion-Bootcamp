"""Pattern 9, tool-using agent: each step the model picks one action (search one domain, calculate, or answer).
Code runs the tool, checks the domain name, counts the steps and enforces the cap.
At the cap (site 10.x, ADR-004): the best answer so far, labelled INCOMPLETE, if every figure in it is in the evidence;
otherwise INSUFFICIENT_EVIDENCE. One answer call is made after the cap, on top of the step budget."""

from langchain_core.language_models import BaseChatModel

from app.config import ABSTAIN_TOKEN, AGENT_MAX_STEPS
from app.evaluation.figures import unsupported_figures
from app.llm.outputs import AgentAction
from app.llm.prompts import answer_prompt
from app.llm.prompts_agent import agent_step_prompt
from app.patterns.agent_tools import calculation_chunk
from app.patterns.common import Run, dedupe, is_abstention

CAP_NOTE = "The step budget ran out. Say the answer is incomplete and name what is missing. Never estimate a figure."
from app.retrieval.base import Retriever
from app.schemas import Chunk, Result

PATTERN = "9-tool-agent"


def answer(
    question: str, retriever: Retriever, model: BaseChatModel, max_steps: int = AGENT_MAX_STEPS
) -> Result:
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    run = Run(PATTERN, question, retriever, model)
    known = retriever.domains()
    evidence: list[Chunk] = []
    calc_count = 0
    for step in range(1, max_steps + 1):  # the explicit step cap
        prompt = agent_step_prompt(question, known, evidence, steps_left=max_steps - step + 1)
        action = run.ask_json(prompt, AgentAction)
        if action is None:
            run.note(f"step {step}: unreadable action, stopping the loop")
            break
        if action.action == "answer":
            run.note(f"step {step}: agent chose to answer")
            break
        if action.action == "search":
            query = action.query.strip()
            if action.domain not in known or not query:
                run.note(f"step {step}: rejected search in {action.domain!r} (not a corpus domain, or empty query)")
                continue
            evidence = dedupe(evidence + run.search(query, domains={action.domain}))
        else:  # calculate
            calc_count += 1
            chunk, reason = calculation_chunk(action, calc_count)
            if chunk is None:
                run.note(f"step {step}: calculation rejected: {reason}")
            else:
                evidence.append(chunk)
                run.note(f"step {step}: {chunk.text}")
    else:  # the loop used every step without an answer: best answer so far, marked incomplete, or abstain
        run.note(f"step cap {max_steps} reached without an answer; writing the best answer so far")
        if not evidence:
            return run.finish(f"{ABSTAIN_TOKEN}: the agent used {max_steps} steps and found no evidence.", [])
        draft = run.ask(answer_prompt(question, evidence, notes=[CAP_NOTE]))
        if is_abstention(draft) or unsupported_figures(draft, [c.text for c in evidence]):
            run.note("draft abstained or had a figure the evidence does not contain; abstaining")
            figures = unsupported_figures(draft, [c.text for c in evidence])
            # finish() blanks figures on an abstention, so keep the gate's reason on the result (the CLI prints it)
            result = run.finish(f"{ABSTAIN_TOKEN}: the agent used {max_steps} steps without a complete answer.", evidence)
            return result.model_copy(update={"unsupported_figures": figures})
        return run.finish(f"INCOMPLETE: {draft}", evidence)
    if not evidence:
        return run.finish(f"{ABSTAIN_TOKEN}: the agent found no evidence.", [])
    return run.finish(run.ask(answer_prompt(question, evidence)), evidence)
