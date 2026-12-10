#!/usr/bin/env python3
"""A scripted stand-in for an OpenAI-compatible chat endpoint.

There is no GPU on the grading host, so the harness is proven against this: a local HTTP
server that answers POST /v1/chat/completions by REPLAYING tool calls.  An "agent" is either
a list of steps or a callable `agent(payload, n) -> step`, registered under a model name;
`n` is the number of assistant messages already in the conversation, so the replay is
stateless and survives retries and interleaved runs.

A step is a dict:
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "docs/SPEC.md"}}, ...]}
    {"content": "final summary"}
optional keys
    content, reasoning          text beside the calls / reasoning returned in a separate field
    reasoning_field             name of that field: reasoning_content (llama.cpp) | reasoning (Ollama)
    think_inline                reasoning text put INSIDE content as <think>..</think>
    dialect                     how tool calls are rendered, see DIALECTS
    tokens, prompt_tokens       usage numbers (defaults: 40 and len/4)
    no_usage                    omit the usage object
    finish_reason               override
    abort                       an engine abort: finish_reason null and a zero token count
    sleep                       seconds to wait before answering
    status, body                answer with this HTTP status and body instead

Stand-alone demo (serves the reference solutions and the wrong answers of the public
demonstration set from ref_public/; without --public: of the live set from ref/). What the
scripted agents write is the suite's own files, not model output - which is what the text given
to --accept-no-isolation below says:
    python mock_server.py --public --port 8099
    python harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own reference files" --base-url http://127.0.0.1:8099/v1 --model ref  --out demo.jsonl   # 6/6 pass
    python harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own reference files" --base-url http://127.0.0.1:8099/v1 --model noop --out demo.jsonl   # 0/6 pass
"""
import argparse
import json
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIALECTS = (
    "openai",          # tool_calls[], arguments as a JSON string            (OpenAI, llama.cpp, Ollama /v1)
    "args_object",     # tool_calls[], arguments as a JSON object            (Ollama native shape, some proxies)
    "no_id",           # tool_calls[] without ids
    "function_call",   # legacy single `function_call`
    "text_hermes",     # content: <tool_call>{"name":..,"arguments":..}</tool_call>
    "text_fenced",     # content: ```json {"name":..,"parameters":..} ```
    "text_toolcode",   # content: ```tool_code  read_file(path="..") ```
    "text_mistral",    # content: [TOOL_CALLS] [{"name":..,"arguments":..}]
    "text_bare",       # content: {"name":..,"arguments":..}
    "text_xml",        # content: <tool_call><function=NAME><parameter=KEY>VALUE</parameter></function></tool_call>
    "text_function",   # content: <function=NAME>{"path": ..}</function>
)


def render_step(step, payload):
    """step -> (status, body dict)"""
    if step.get("status"):
        body = step.get("body")
        if body is None:
            body = {"error": {"message": "mock error", "type": "mock"}}
        return step["status"], body
    calls = step.get("tool_calls") or []
    dialect = step.get("dialect", "openai")
    content = step.get("content", "")
    message = {"role": "assistant", "content": content}
    if calls:
        if dialect in ("openai", "args_object", "no_id"):
            tcs = []
            for c in calls:
                args = c.get("arguments", {})
                if "raw_arguments" in c:
                    args = c["raw_arguments"]
                elif dialect != "args_object":
                    args = json.dumps(args)
                tc = {"type": "function", "function": {"name": c["name"], "arguments": args}}
                if dialect != "no_id":
                    tc["id"] = "call_" + uuid.uuid4().hex[:8]
                tcs.append(tc)
            message["tool_calls"] = tcs
            if not content:
                message["content"] = None
        elif dialect == "function_call":
            message["function_call"] = {"name": calls[0]["name"],
                                        "arguments": json.dumps(calls[0].get("arguments", {}))}
            message["content"] = None
        elif dialect == "text_hermes":
            message["content"] = content + "".join(
                "\n<tool_call>\n%s\n</tool_call>" % json.dumps(
                    {"name": c["name"], "arguments": c.get("arguments", {})}) for c in calls)
        elif dialect == "text_fenced":
            message["content"] = content + "".join(
                "\n```json\n%s\n```" % json.dumps(
                    {"name": c["name"], "parameters": c.get("arguments", {})}, indent=1) for c in calls)
        elif dialect == "text_toolcode":
            message["content"] = content + "\n```tool_code\n%s\n```" % "\n".join(
                "%s(%s)" % (c["name"], ", ".join("%s=%r" % kv for kv in c.get("arguments", {}).items()))
                for c in calls)
        elif dialect == "text_mistral":
            message["content"] = content + "[TOOL_CALLS] " + json.dumps(
                [{"name": c["name"], "arguments": c.get("arguments", {})} for c in calls])
        elif dialect == "text_bare":
            message["content"] = json.dumps({"name": calls[0]["name"],
                                             "arguments": calls[0].get("arguments", {})})
        elif dialect == "text_xml":
            message["content"] = content + "".join(
                "\n<tool_call>\n<function=%s>\n%s</function>\n</tool_call>" % (c["name"], "".join(
                    "<parameter=%s>\n%s\n</parameter>\n" % kv for kv in c.get("arguments", {}).items()))
                for c in calls)
        elif dialect == "text_function":
            message["content"] = content + "".join(
                "\n<function=%s>%s</function>" % (c["name"], json.dumps(c.get("arguments", {}))) for c in calls)
        else:
            raise ValueError("unknown dialect %r" % dialect)
    if step.get("think_inline"):
        message["content"] = "<think>\n%s\n</think>\n\n%s" % (step["think_inline"], message.get("content") or "")
    if step.get("reasoning"):
        message[step.get("reasoning_field", "reasoning_content")] = step["reasoning"]
    finish = step.get("finish_reason") or ("tool_calls" if message.get("tool_calls") else "stop")
    if step.get("abort"):
        finish = None                     # the shape harness.py takes for a generation the engine aborted
    body = {"id": "chatcmpl-" + uuid.uuid4().hex[:10], "object": "chat.completion",
            "created": int(time.time()), "model": payload.get("model"),
            "choices": [{"index": 0, "message": message, "finish_reason": finish}]}
    if step.get("no_usage"):
        pass
    elif step.get("abort"):
        body["usage"] = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    else:
        pt = step.get("prompt_tokens")
        if pt is None:
            pt = len(json.dumps(payload.get("messages", []))) // 4
        ct = step.get("tokens", 40)
        body["usage"] = {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}
    return 200, body


class MockLLM:
    """with MockLLM() as mock: mock.add("name", steps); ... mock.base_url"""

    def __init__(self, host="127.0.0.1", port=0):
        self.agents = {}
        self.requests = []                # every request body, in arrival order
        self._lock = threading.Lock()
        mock = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def _send(self, status, body):
                raw = json.dumps(body).encode("utf-8") if not isinstance(body, (bytes, str)) else (
                    body.encode("utf-8") if isinstance(body, str) else body)
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                except (BrokenPipeError, ConnectionError, OSError):
                    pass                                    # the client gave up (timeout test)

            def do_GET(self):
                if self.path.rstrip("/").endswith("/models"):
                    self._send(200, {"object": "list", "data": [{"id": m, "object": "model"} for m in mock.agents]})
                else:
                    self._send(404, {"error": {"message": "not found"}})

            def do_POST(self):
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    payload = json.loads(self.rfile.read(n).decode("utf-8"))
                except Exception as e:
                    return self._send(400, {"error": {"message": "bad request: %s" % e}})
                if not self.path.rstrip("/").endswith("/chat/completions"):
                    return self._send(404, {"error": {"message": "unknown path %s" % self.path}})
                with mock._lock:
                    mock.requests.append(payload)
                agent = mock.agents.get(payload.get("model"))
                if agent is None:
                    return self._send(404, {"error": {"message": "model %r not found" % payload.get("model")}})
                n_asst = sum(1 for m in payload.get("messages", []) if m.get("role") == "assistant")
                try:
                    if callable(agent):
                        step = agent(payload, n_asst)
                    else:
                        step = agent[n_asst] if n_asst < len(agent) else {"content": "Done."}
                    if step.get("sleep"):
                        time.sleep(step["sleep"])
                    status, body = render_step(step, payload)
                except Exception as e:                      # a broken script is a 500, visibly
                    status, body = 500, {"error": {"message": "mock agent failed: %s: %s" % (type(e).__name__, e)}}
                self._send(status, body)

        self.httpd = ThreadingHTTPServer((host, port), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def base_url(self):
        return "http://%s:%d/v1" % self.httpd.server_address[:2]

    def add(self, model, agent):
        self.agents[model] = agent
        return model

    def requests_for(self, model):
        with self._lock:
            return [r for r in self.requests if r.get("model") == model]

    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()


# ---- ready-made scripts -------------------------------------------------------------------
def call(name, **arguments):
    return {"name": name, "arguments": arguments}


def edit_script(files, read=("docs/SPEC.md",), run_tests=True, summary="Done: applied the changes.",
                dialect="openai", parallel=False):
    """list_files, read `read`, write every file of `files`, run the tests, summarise."""
    steps = [{"tool_calls": [call("list_files", path=".")]}]
    steps += [{"tool_calls": [call("read_file", path=p)]} for p in read]
    writes = [call("write_file", path=p, content=c) for p, c in files.items()]
    if parallel and writes:
        steps.append({"tool_calls": writes})
    else:
        steps += [{"tool_calls": [w]} for w in writes]
    if run_tests:
        steps.append({"tool_calls": [call("run_tests")]})
    steps.append({"content": summary})
    for s in steps:
        s.setdefault("dialect", dialect)
    return steps


def by_task(tests, per_task):
    """An agent that recognises the task from the first user message and replays per_task[id]."""
    prompts = [(t["prompt"], t["id"]) for t in tests]

    def agent(payload, n):
        first = payload["messages"][0]["content"]
        for prompt, tid in prompts:
            if first.startswith(prompt):
                steps = per_task[tid]
                return steps[n] if n < len(steps) else {"content": "Done."}
        return {"status": 400, "body": {"error": {"message": "mock: unknown task prompt"}}}

    return agent


def load_ref(ref_dir, task_id, kind="solution"):
    """Files of a reference answer: kind = "solution", "alt/<name>" or "wrong/<name>"."""
    base = os.path.join(ref_dir, task_id, *kind.split("/"))
    out = {}
    for root, _, names in os.walk(base):
        for n in names:
            full = os.path.join(root, n)
            with open(full, encoding="utf-8", newline="") as f:
                out[os.path.relpath(full, base).replace(os.sep, "/")] = f.read()
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Scripted mock endpoint serving the reference answers")
    ap.add_argument("--port", type=int, default=8099)
    ap.add_argument("--public", action="store_true",
                    help="serve the public demonstration set (tests_public.json, ref_public/) instead of the live one")
    ap.add_argument("--tests", default=None, help="default: tests.json (the live set), or tests_public.json with --public")
    ap.add_argument("--ref", default=None, help="default: ref/, or ref_public/ with --public")
    a = ap.parse_args()
    a.tests = a.tests or os.path.join(here, "tests_public.json" if a.public else "tests.json")
    a.ref = a.ref or os.path.join(here, "ref_public" if a.public else "ref")
    with open(a.tests, encoding="utf-8") as f:
        doc = json.load(f)
    tests = doc["tests"]
    with open(os.path.join(a.ref, "index.json"), encoding="utf-8") as f:
        index = json.load(f)
    mock = MockLLM(port=a.port)
    mock.add("ref", by_task(tests, {t["id"]: edit_script(load_ref(a.ref, t["id"])) for t in tests}))
    mock.add("noop", by_task(tests, {t["id"]: edit_script({}) for t in tests}))
    wrong_names = sorted({w for e in index["tasks"].values() for w in e["wrong"]})
    for w in wrong_names:
        mock.add("wrong:" + w, by_task(tests, {
            t["id"]: edit_script(load_ref(a.ref, t["id"], "wrong/" + w) if w in index["tasks"][t["id"]]["wrong"] else {})
            for t in tests}))
    mock.start()
    if doc.get("set") == "live":
        # the names of the live set's wrong answers say which defect the live seed planted
        # (gen.py --live prints only their number for the same reason)
        models = "%d models named wrong:<name> (the names are the keys of \"wrong\" in %s; not shown for the live set)" % (
            len(wrong_names), os.path.join(a.ref, "index.json"))
    else:
        models = ", ".join("wrong:" + w for w in wrong_names)
    print("mock endpoint on %s   instance set: %s   models: ref, noop, %s" % (mock.base_url, doc.get("set") or "not recorded",
                                                                           models), flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        mock.stop()


if __name__ == "__main__":
    main()
