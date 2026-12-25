"""Persistent REPL workers for trusted theorem headers and indented proof bodies."""
import json
import os
from pathlib import Path
from queue import Queue
import re
import signal
import subprocess
from threading import Timer

from parsing import inspect

ROOT = Path(__file__).resolve().parent / "runtime"


class Worker:
    process = None

    def kill(self):
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def close(self):
        if self.process:
            self.kill()
            self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def request(self, data, timeout):
        p = self.process
        timer = Timer(timeout, self.kill)
        timer.start()
        try:
            p.stdin.write(json.dumps(data, ensure_ascii=False) + "\n\n")
            p.stdin.flush()
            lines = []
            for line in p.stdout:
                if not line.strip():
                    if lines:
                        return json.loads("".join(lines))
                else:
                    lines.append(line)
            raise RuntimeError("Lean worker exited or timed out")
        finally:
            timer.cancel()
            timer.join()

    def run(self, source, timeout, name):
        try:
            if self.process is None:
                prefix = subprocess.check_output(["lean", "--print-prefix"], cwd=ROOT,
                                                 text=True, timeout=10).strip()
                paths = [ROOT / ".lake/build/lib", *ROOT.glob(".lake/packages/*/.lake/build/lib"),
                         Path(prefix) / "lib/lean"]
                env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, paths)))
                self.process = subprocess.Popen(
                    ["stdbuf", "-oL", "./repl"], cwd=ROOT, env=env, start_new_session=True,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf8")
                init = self.request({"cmd": "import Mathlib"}, 60)
                if init.get("env") != 0 or init.get("messages"):
                    raise RuntimeError(init)
            reply = self.request({"cmd": source, "env": 0}, timeout)
            if "env" not in reply:
                raise RuntimeError(f"Missing Lean environment: {reply}")
            if not any(m["severity"] == "error" for m in reply.get("messages", [])):
                # A second command cannot change EOF diagnostics on incomplete proofs.
                audit = self.request({"cmd": "#print axioms " + name, "env": reply["env"]}, timeout)
                reply["audit"] = audit.get("messages", [])
            if reply["env"] >= 128:
                self.close()  # REPL retains each previous environment until shutdown.
            return reply
        except BaseException:
            self.close()
            raise


class Pool:
    def __init__(self, size=1):
        if size < 1:
            raise ValueError("need at least one worker")
        self.free = Queue()
        self.workers = [Worker() for _ in range(size)]
        for worker in self.workers:
            self.free.put(worker)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        for worker in self.workers:
            worker.close()

    def check(self, statement, body, timeout=20):
        if not statement.rstrip().endswith(":= by") or not re.search(r"\btheorem\b", statement):
            raise ValueError("Expected a theorem statement ending in := by")
        statement = re.sub(r"(?m)^[ \t]*import\s+[^\n]+$", "", statement).strip()
        source = statement + "\n" + body
        name = re.search(r"\btheorem\s+(\w+)\b", statement)[1]
        try:
            inspect(body)
        except ValueError:
            return dict(ok=False, rejected=True)
        worker = self.free.get()
        try:
            reply = worker.run(source, timeout, name)
        finally:
            self.free.put(worker)
        messages = reply.get("messages", [])
        errors = [m for m in messages if m["severity"] == "error"]
        # Failed elaborations often have a synthetic sorryAx. Keep these as failures.
        if not errors:
            reports = [m["data"] for m in reply["audit"] if m["severity"] == "info"]
            if len(reports) != 1 or "env" not in reply:
                raise RuntimeError(f"Missing declaration audit: {reply}")
            report = reports[0]
            match = re.fullmatch(rf"'{re.escape(name)}' depends on axioms: \[(.*)\]", report, re.S)
            safe = report == f"'{name}' does not depend on any axioms" or (
                match and set(re.split(r",\s*", match[1])) <= {"propext","Classical.choice","Quot.sound"})
            if not safe or reply.get("sorries"):
                return dict(ok=False, rejected=True, messages=messages)
        # The import lives in env 0. REPL positions refer to this command alone.
        offset = statement.count("\n") + 1
        steps = [i for i, line in enumerate(body.splitlines(), 1)
                 if line.strip() and not line.lstrip().startswith("--")]
        line = errors[0]["pos"]["line"] - offset if errors else None
        step = steps.index(line) + 1 if line in steps else None
        return dict(ok="env" in reply and not (errors or reply.get("sorries")),
                    messages=messages, error_step=step, error_line=line, audit=reply.get("audit"))
