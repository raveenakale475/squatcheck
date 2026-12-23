"""The embedded agent. It explains verdicts using the skill; it cannot change them.

With ANTHROPIC_API_KEY set, a Claude tool-use loop writes the summary and feedback.
Without it (or if its output fails validation) a template writer is used and the UI says so.
"""
import json, os, re

TOOLS = [
    {"name": "read_skill", "description": "Read the assessment instructions and criteria.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "get_evidence", "description": "Get all findings for one repetition.",
     "input_schema": {"type": "object", "properties": {"rep": {"type": "integer"}}, "required": ["rep"]}},
    {"name": "submit_report", "description": "Submit the final report.",
     "input_schema": {"type": "object", "required": ["summary", "feedback"], "properties": {
         "summary": {"type": "string"},
         "feedback": {"type": "object", "additionalProperties": {"type": "string"},
                      "description": "keys 'rep:criterion_id' for does_not_meet findings only"}}}},
]


def template_report(findings, n_reps):
    bad = [f for f in findings if f["result"] == "does_not_meet"]
    good = sum(f["result"] == "meets" for f in findings)
    unknown = sum(f["result"] == "cannot_assess" for f in findings)
    summary = (f"{n_reps} repetition(s) found. {good} checks met the standard, {len(bad)} did not, "
               f"and {unknown} could not be assessed.")
    if bad:
        names = [f["name"] for f in bad]
        summary += f" Work on this first: {max(set(names), key=names.count)}."
    elif not good:
        summary += " Nothing could be judged reliably; re-record using the tips shown."
    return {"summary": summary, "feedback": {f"{f['rep']}:{f['criterion']}": f["cue"] for f in bad}}


def validate(report, findings, skill):
    """Reject invented findings or numbers."""
    allowed_keys = {f"{f['rep']}:{f['criterion']}" for f in findings if f["result"] == "does_not_meet"}
    if set(report.get("feedback", {})) - allowed_keys:
        raise ValueError("feedback for a finding that did not fail")
    corpus = json.dumps([findings, skill["criteria"]])
    known = set(re.findall(r"\d+(?:\.\d+)?", corpus))
    reps = {f["rep"] for f in findings}
    known |= {str(sum(f["result"] == r for f in findings)) for r in ("meets", "does_not_meet", "cannot_assess")}
    known |= {str(n) for n in range(0, len(reps) + 1)}
    text = report["summary"] + " ".join(report["feedback"].values())
    unknown = set(re.findall(r"\d+(?:\.\d+)?", text)) - known
    if unknown:
        raise ValueError(f"numbers not present in evidence: {sorted(unknown)}")


def run(findings, n_reps, skill, client=None):
    base = template_report(findings, n_reps)
    if client is None and not os.getenv("ANTHROPIC_API_KEY"):
        return {**base, "mode": "template (no API key; no language model used)"}
    try:
        if client is None:
            import anthropic
            client = anthropic.Anthropic(timeout=60, max_retries=1)
        model = os.getenv("SQUAT_MODEL", "claude-sonnet-5-6")
        messages = [{"role": "user", "content": f"Report on {n_reps} repetitions. Read the skill, fetch evidence, then submit."}]
        for _ in range(n_reps + 4):
            res = client.messages.create(model=model, max_tokens=4000, system=skill["instructions"],
                                         tools=TOOLS, messages=messages)
            messages.append({"role": "assistant", "content": res.content})
            results = []
            for block in res.content:
                if block.type != "tool_use":
                    continue
                if block.name == "submit_report":
                    validate(block.input, findings, skill)
                    return {**block.input, "mode": f"agent ({model})"}
                data = ({k: skill[k] for k in ("criteria", "not_assessable")} if block.name == "read_skill"
                        else [f for f in findings if f["rep"] == block.input.get("rep")])
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(data)})
            if not results:
                break
            messages.append({"role": "user", "content": results})
        raise ValueError("agent did not submit a report")
    except Exception as e:  # never lose a finished analysis because the model call failed
        return {**base, "mode": f"template (agent failed: {type(e).__name__}: {str(e)[:120]})"}
