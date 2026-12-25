"""Frozen routing rule. Only the currently visible prefix is passed to features."""
import re
from statistics import mean
import numpy as np

from dataset import digest


def fold(pid):
    return int(digest("3c-fold/"+pid),16)%5


def features(text, losses, prompt_length, verdict):
    # Ignore unsolved goals attributable to the incomplete proof. An error well
    # before the end, such as a type mismatch, can be a signal to start over.
    nlines = text.count("\n")+1
    msgs = verdict.get("verification",{}).get("messages",[])
    errors = [m for m in msgs if m["severity"]=="error" and
              not m["data"].lower().startswith("unsolved goals")]
    early = any(m["pos"]["line"]-verdict["offset"]<=nlines-3 for m in errors)
    tail = text.splitlines()[-1] if text.splitlines() else ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        float(early), float(bool(errors)), float(verdict["status"]=="resource_failure"),
        prompt_length, nlines, len(verdict.get("steps",[])), len(tail)-len(tail.lstrip()),
        text.count("have "), text.count("exact "), text.count("--"),
        len(re.findall(r"\b(?:try|repeat|simp_all|aesop)\b",text)),
        1-len(set(lines))/max(1,len(lines)), mean(losses), mean(losses[-128:]),
        sum(v>2 for v in losses)/len(losses)
    ]


def fit(train):
    x = np.array([a["features"] for a in train],dtype=float)
    y = np.array([a["keep"]-a["new"] for a in train],dtype=float)
    center = x.mean(0)
    scale = x.std(0)
    scale[scale<1e-8] = 1
    z = (x-center)/scale
    # Fixed penalty. No fold-level hyperparameter or threshold search.
    coeff = np.linalg.solve(z.T@z + 25*np.eye(z.shape[1]),z.T@(y-y.mean()))
    return dict(center=center.tolist(),scale=scale.tolist(),coeff=coeff.tolist(),
                intercept=float(y.mean()),train_size=len(train))


def estimate(model,features):
    z = (np.array(features)-model["center"])/model["scale"]
    return float(z@model["coeff"]+model["intercept"])


def crossfit(records):
    estimates,models = {},{}
    live = [a for a in records if a["live"]]
    for group in range(5):
        train = [a for a in live if fold(a["pid"])!=group]
        test = [a for a in live if fold(a["pid"])==group]
        if not test:
            continue
        if not train or {a["pid"] for a in train}&{a["pid"] for a in test}:
            raise ValueError("Invalid split")
        model = fit(train)
        models[str(group)] = model
        for a in test:
            estimates[a["key"]] = estimate(model,a["features"])
    return estimates,models


def choose(a,policy,estimates):
    if policy=="long":
        return "long"
    if a["first"]:
        return "stop"
    if not a["live"] or policy=="two":
        return "new"
    if policy=="resume":
        return "keep"
    if policy=="error":
        return "new" if a["features"][0] else "keep"
    if policy=="adaptive":
        return "keep" if estimates[a["key"]]>0 else "new"
    if policy=="oracle":
        return "keep" if a["keep"]>a["new"] else "new"
    raise ValueError(policy)
