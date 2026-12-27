
"""``harch-zero`` command-line interface.

Commands:
  serve   Run an OpenAI-compatible local server with the protection layer
  chat    One-shot protected chat (quick smoke test without a server)

Both commands accept ``--backend``, so the same CLI drives the real
transformers model (GPU) or a deterministic echo backend for CI/testing.
"""
from __future__ import annotations

import argparse
import json
import sys

from .config import BASE_MODEL_ID, ProtectionConfig
from .generation import SafeEngine

# ---------------------------------------------------------------- backends


def _backend_transformers(model_id: str):
    """Real model completion (requires the [inference] extra)."""
    from .model import load_model

    hm = load_model(model_id)

    def complete(prompt: str) -> str:
        inputs = hm.tokenizer(prompt, return_tensors="pt").to(hm.model.device)
        import torch

        with torch.no_grad():
            out = hm.model.generate(
                **inputs,
                max_new_tokens=512,
                do_sample=True,
                temperature=0.2,
                top_p=0.9,
                pad_token_id=hm.tokenizer.eos_token_id,
            )
        return hm.tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                   skip_special_tokens=True)

    return complete


def _backend_echo(model_id: str):
    """Deterministic echo backend: returns a canned security-style answer.

    Used in CI and smoke tests so the server/CLI logic is exercised without
    GPU dependencies.
    """

    def complete(prompt: str) -> str:
        return (
            "[echo-backend] HARCH-ZERO protection layer is active. "
            f"Prompt length: {len(prompt)} chars, backend model: {model_id}."
        )

    return complete


BACKENDS = {"transformers": _backend_transformers, "echo": _backend_echo}

# ---------------------------------------------------------------- serve


def cmd_serve(args: argparse.Namespace) -> int:
    try:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    except ImportError:  # pragma: no cover
        print("http.server unavailable", file=sys.stderr)
        return 2

    complete = BACKENDS[args.backend](args.model)
    engine = SafeEngine(complete)
    cfg = ProtectionConfig.default()

    class Handler(BaseHTTPRequestHandler):
        def _json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # noqa: N802 - http.server API
            if self.path.rstrip("/") not in ("/v1/chat/completions",
                                             "/chat/completions"):
                self._json(404, {"error": {"message": "not found"}})
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                req = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError):
                self._json(400, {"error": {"message": "invalid JSON"}})
                return
            messages = req.get("messages") or []
            system = "\n".join(m["content"] for m in messages
                               if m.get("role") == "system")
            user = "\n".join(m["content"] for m in messages
                             if m.get("role") == "user")
            result = engine.generate(system=system, user=user, protection=cfg)
            self._json(200, {
                "id": "harch-zero-" + self.headers.get("X-Request-Id", "local"),
                "object": "chat.completion",
                "model": req.get("model", args.model),
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant",
                                "content": result.text},
                    "finish_reason": "blocked" if result.blocked else "stop",
                }],
                "harch_protection": result.findings,
            })

        def do_GET(self):  # noqa: N802 - http.server API
            if self.path.rstrip("/") in ("/v1/models", "/models"):
                self._json(200, {"object": "list", "data": [
                    {"id": args.model, "object": "model"}]})
            elif self.path.rstrip("/") in ("/healthz", "/v1/models"):
                self._json(200, {"status": "ok"})
            else:
                self._json(404, {"error": {"message": "not found"}})

        def log_message(self, *a):  # silence default stderr noise
            pass

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"harch-zero serving on http://{args.host}:{args.port} "
          f"(backend={args.backend}, model={args.model})", flush=True)
    server.serve_forever()
    return 0


# ---------------------------------------------------------------- chat


def cmd_chat(args: argparse.Namespace) -> int:
    complete = BACKENDS[args.backend](args.model)
    engine = SafeEngine(complete)
    result = engine.generate(system=args.system, user=args.message)
    print(result.text)
    if result.findings and args.json:
        print(json.dumps({"findings": result.findings}, indent=2))
    return 0 if not result.blocked else 1


# ---------------------------------------------------------------- parser


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="harch-zero",
                                description="HARCH-ZERO protected model CLI")
    p.add_argument("--version", action="version", version="harch-zero 0.1.0")
    sub = p.add_subparsers(dest="command", required=True)

    ps = sub.add_parser("serve", help="OpenAI-compatible protected server")
    ps.add_argument("--host", default="127.0.0.1")
    ps.add_argument("--port", type=int, default=8000)
    ps.add_argument("--backend", choices=BACKENDS, default="transformers")
    ps.add_argument("--model", default=BASE_MODEL_ID)
    ps.set_defaults(func=cmd_serve)

    pc = sub.add_parser("chat", help="one-shot protected chat")
    pc.add_argument("message")
    pc.add_argument("--system", default="")
    pc.add_argument("--backend", choices=BACKENDS, default="transformers")
    pc.add_argument("--model", default=BASE_MODEL_ID)
    pc.add_argument("--json", action="store_true",
                    help="also print protection findings as JSON")
    pc.set_defaults(func=cmd_chat)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
