# codex-sidecar

Node.js 20 + TypeScript HTTP service (Hono) that wraps the `@openai/codex` CLI for StockPilot's OpenAI/Codex-first skill invocation path.

## Overview

The sidecar accepts requests from the FastAPI backend, spawns a `codex exec` subprocess with the composed system prompt and tool catalog, forwards any tool-call events back to the backend, and returns the structured result.

```
FastAPI backend  ──POST /v1/chat──►  codex-sidecar (port 4001)
                                           │
                                           └─ spawn: codex exec --quiet --json
                                                      stdin: { system, messages, tools, ... }
                                                      stdout: JSON event stream
                                           │
                                    tool_call events
                                           └─ POST BACKEND_INTERNAL_URL/api/v1/internal/tools/invoke
```

## Environment Variables

| Variable              | Required | Description                                                      |
|-----------------------|----------|------------------------------------------------------------------|
| `SIDECAR_TOKEN`       | Yes      | Shared secret; sent as `X-Sidecar-Token` on all requests        |
| `BACKEND_INTERNAL_URL`| Yes      | Internal URL of the FastAPI backend, e.g. `http://backend:8000` |
| `PORT`                | No       | HTTP port (default: `4001`)                                      |
| `OPENAI_API_KEY`      | No       | Fallback API key (user tokens passed per-request override this) |

## API Endpoints

### `GET /health`
Health check. No auth required.

**Response:** `{ "status": "ok", "service": "codex-sidecar" }`

---

### `POST /v1/complete`
One-shot blocking completion.

**Headers:** `X-Sidecar-Token: <token>`

**Body:**
```json
{
  "system": "You are a financial analyst...",
  "messages": [{ "role": "user", "content": "Analyze AAPL" }],
  "tools": [],
  "user_token": "<openai-api-key>",
  "callback_url": "http://backend:8000/api/v1/internal/tools/invoke",
  "user_id": "uuid"
}
```

**Response:**
```json
{
  "text": "AAPL analysis...",
  "tool_calls": [],
  "usage": { "input_tokens": 120, "output_tokens": 80 }
}
```

---

### `POST /v1/chat`
Streaming SSE completion. Same body as `/v1/complete`.

**Response:** `text/event-stream`
Each event: `data: <JSON event from codex>`
Final event: `data: [DONE]`

---

### `POST /v1/auth/test`
Validate a user's OpenAI/Codex token.

**Headers:** `X-Sidecar-Token: <token>`

**Body:** `{ "codex_token": "<openai-api-key>" }`

This endpoint validates a **raw user OpenAI/Codex token**. The backend provider layer is responsible for:

- choosing the stored provider label / compatibility alias
- loading the decrypted user token from credential storage
- forwarding that token as `codex_token`

**Response:** `{ "valid": true }`

StockPilot's backend treats `openai` as the canonical credential label for V1 and accepts the legacy `codex` label via compatibility mapping. This endpoint only validates that OpenAI/Codex token lane; Claude credentials are stored separately and are not tested through `codex-sidecar`.

---

## Development

```bash
# Install dependencies
npm install

# Run in dev mode (no build needed)
npm run dev

# Build TypeScript
npm run build

# Run tests
npm test
```

## Docker

```bash
# Build image
docker build -t codex-sidecar .

# Run
docker run -p 4001:4001 \
  -e SIDECAR_TOKEN=mysecret \
  -e BACKEND_INTERNAL_URL=http://host.docker.internal:8000 \
  codex-sidecar
```

The Dockerfile uses a two-stage build:
1. **builder**: installs all deps, compiles TypeScript → `dist/`
2. **runtime**: installs `@openai/codex` globally, copies only prod deps + `dist/`

## Adding a Custom Tool

Tool callbacks flow through the backend. To add a new tool:
1. Register it with `@register_tool` in `backend/app/tools/`
2. Add it to the skill's `required_tools` frontmatter in `backend/agents/skills/`
3. The sidecar forwards any `tool_call` events automatically via `callback_url`

## Security Notes

- `X-Sidecar-Token` must match `SIDECAR_TOKEN` on every `/v1/*` request
- User API keys are written to a per-request temp dir under `/tmp/codex-{uuid}/` and deleted after the call
- Authorization headers are never logged
