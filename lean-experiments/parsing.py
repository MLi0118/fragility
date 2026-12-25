"""Goedel is prefilled through the theorem and plan marker. Never replace that target."""
import re

EOS = ("<|im_end|>", "<|endoftext|>")
BLOCKED = re.compile(
    r"\b(?:sorry|sorryAx|admit|native_decide|ofReduceBool|ofReduceNat|run_tac|"
    r"unsafe|elab|macro|syntax|initialize|set_option|axiom|theorem|lemma|example|"
    r"def|instance|import|namespace|section|end|open|attribute|inductive|structure|"
    r"opaque|abbrev|partial|mutual|local|noncomputable|command_elab|run_cmd)\b|#|<\|")


def visible(body):
    """Remove Lean comments for line classification only. Preserve all text for Lean."""
    depth = 0
    for line in body.split("\n"):
        code = []
        quoted = False
        i = 0
        while i < len(line):
            pair = line[i:i+2]
            if not quoted and pair == "/-":
                depth += 1
                i += 2
            elif depth and pair == "-/":
                depth -= 1
                i += 2
            elif depth:
                i += 1
            elif not quoted and pair == "--":
                break
            elif quoted and line[i] == "\\":
                code.extend(line[i:i+2])
                i += 2
            else:
                if line[i] == '"':
                    quoted = not quoted
                code.append(line[i])
                i += 1
        if quoted:
            raise ValueError("multiline_or_incomplete_string")
        yield "".join(code).rstrip(), depth
    if depth:
        raise ValueError("unterminated_comment")


def inspect(body):
    if any(ord(c) < 32 and c != "\n" for c in body):
        raise ValueError("control_character")
    lines = list(visible(body))
    rows = []
    for i, (line, depth) in enumerate(lines):
        if not line:
            continue
        if not line.startswith(" "):
            raise ValueError("dedent_or_rewrite")
        if BLOCKED.search(line):
            raise ValueError("prohibited")
        rows.append((i, len(line)-len(line.lstrip()), line.strip()))
    if not rows:
        raise ValueError("empty")
    # Keep nested have proofs, calc blocks and bullet subgoals with their parent.
    # Comments between tactics belong to the following step, not the previous one.
    base = rows[0][1]
    starts = [0]
    for pos, (i, indent, code) in enumerate(rows[1:], 1):
        prev = rows[pos-1][0]
        if indent < base:
            raise ValueError("inconsistent_indent")
        if indent == base and not code.startswith(("<;>", "|", "·", ".", "_ ", "else")):
            cut = prev + 1
            while cut < i and lines[cut-1][1]:
                cut += 1
            if not lines[cut-1][1]:
                starts.append(cut)
    raw = body.split("\n")
    ends = starts[1:] + [len(raw)]
    return [dict(start=a+1, end=b, text="\n".join(raw[a:b]) + ("\n" if b<len(raw) else ""))
            for a,b in zip(starts, ends)]


def parse(row, prefix=""):
    """Never search the response for a more favorable candidate or edit tactics."""
    raw = row["raw"]
    eos = next((s for s in EOS if raw.endswith(s)), "")
    if bool(eos) != row["stopped"]:
        return dict(status="bad_stop", body=None)
    if eos:
        raw = raw[:-len(eos)]
    fence = re.search(r"(?m)^[ ]*```[ ]*$", raw)
    if fence:
        if raw[fence.end():].strip():
            return dict(status="extra_response", body=None)
        raw = raw[:fence.start()]
    if "```" in raw or "<|" in raw or "\ufffd" in raw:
        return dict(status="malformed", body=None)
    body = (prefix or "  -- Plan:") + raw
    truncated = not (fence or eos)
    try:
        steps = inspect(body)
    except ValueError as exc:
        return dict(status=str(exc), body=body, truncated=truncated)
    return dict(status="parsed", body=body, steps=steps, truncated=truncated)


def evaluate(pool, statement, draw, prefix=""):
    parsed = parse(draw, prefix)
    if parsed["status"] != "parsed":
        return parsed
    verdict = pool.check(statement, parsed["body"])
    if verdict.get("rejected"):
        status = "rejected"
    elif any(re.search(r"maximum (?:number of heartbeats|recursion depth)|"
                       r"deterministic timeout|out of memory|stack overflow", m["data"], re.I)
             for m in verdict["messages"] if m["severity"] == "error"):
        status = "resource_failure"
    elif verdict["ok"]:
        status = "solved"
    elif parsed["truncated"]:
        status = "censored"
    else:
        status = "failed"
    line = verdict.get("error_line")
    macro = next((i for i,s in enumerate(parsed["steps"], 1)
                  if line and s["start"] <= line <= s["end"]), None)
    return dict(parsed, status=status, macro_error_step=macro, verification=verdict)
