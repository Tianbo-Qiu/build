+++
title = 'OpenAI-compatible APIs'
date = '2026-12-25T20:27:00Z'
weight = 4
+++

Dozens of cloud {{< term llm "LLM" >}} providers, multi-model routers, and local inference servers—such as vLLM, Ollama, llama.cpp, and oMLX—expose language models over HTTP. Without a shared wire format, every chat app, editor, and coding agent would need separate request builders, stream parsers, and SDKs for each backend. An OpenAI-compatible API solves this by implementing OpenAI's HTTP and JSON specification, centered on `POST /v1/chat/completions`. A client written once against that specification switches between OpenAI, Gemini, Claude, OpenRouter, or a local server on `127.0.0.1` by changing only three values: `base_url`, `api_key`, and `model`.

The mental model: OpenAI-compatible APIs play the same role for LLM inference that Amazon's S3 API plays for object storage—one vendor's HTTP schema became the de facto industry contract. The analogy stops at stability. Object storage verbs (`PUT`, `GET`, `DELETE`) barely change over decades, whereas LLM features—reasoning traces, structured JSON schemas, prompt caching, and stateful agent loops—evolve fast enough that "compatible" holds firmly on core chat and tool calling and frays on newer extensions.

The key ideas:

- Three settings swap backends: one HTTP client (or the official `openai` SDK) targets any compatible server by replacing `base_url`, `Authorization: Bearer <key>`, and `model`.
- Stateless JSON requests with {{< term sse "SSE" >}} streaming: the client sends the entire `messages` history on every `POST /v1/chat/completions` call and receives either one `chat.completion` JSON object or a stream of `chat.completion.chunk` SSE events terminated by `data: [DONE]`.
- Exact field contracts matter: tool arguments travel as JSON-encoded strings (streamed in fragments indexed by `index`), structured outputs enforce strict JSON Schema rules, and errors share one `{"error": ...}` envelope.
- The baseline is evolving toward `/v1/responses`: OpenAI's [Responses API](https://platform.openai.com/docs/api-reference/responses) and the community-backed [Open Responses](https://www.openresponses.org/) specification replace flat `messages` and `data: [DONE]` chunks with typed items (`message`, `reasoning`, `function_call`) and named SSE events.

![Architecture diagram showing one client application connecting over Bearer auth, JSON, and SSE to four kinds of OpenAI-compatible backends by changing base_url, api_key, and model: 1. OpenAI reference API, 2. Cloud provider compatibility layers such as Gemini and Anthropic, 3. Multi-provider gateways and routers such as OpenRouter and LiteLLM, and 4. Local and self-hosted inference engines such as vLLM, Ollama, llama-server, and oMLX.](architecture.svg)

This note builds on [Large language models]({{< ref "/ai/llm/overview" >}}), [Tool use]({{< ref "/ai/agentic/tool-use" >}}), and [Server-Sent Events (SSE)]({{< ref "/networking/sse" >}}).

## Endpoints and authentication

Every OpenAI-compatible server mounts a small set of JSON endpoints under a `/v1` path prefix and authenticates requests with an HTTP header: `Authorization: Bearer <api_key>`. Local servers with authentication disabled usually still require the header format when called through the OpenAI SDK, so clients pass a placeholder such as `"EMPTY"` or `"ollama"`.

| Endpoint | Purpose | Ecosystem coverage |
| --- | --- | --- |
| `POST /v1/chat/completions` | Stateless multi-turn chat, {{< term tool-use "tool use" >}}, structured JSON outputs, and SSE streaming | Universal baseline across cloud layers, routers, and local servers |
| `GET /v1/models` | Returns available `model` IDs for dynamic discovery in UIs and coding agents | Widely supported; metadata fields beyond `id` vary |
| `POST /v1/embeddings` | Converts input text strings into float vectors for search and retrieval | Common in cloud APIs, vLLM, Ollama, and llama.cpp |
| `POST /v1/responses` | Item-based API with native reasoning blocks, named SSE events, and optional state | OpenAI's current default; growing adoption via Open Responses |
| `POST /v1/completions` | Legacy raw prompt continuation without chat roles | Deprecated by OpenAI; kept by local engines for code fill-in-the-middle |

A client discovers which `model` strings a server hosts by calling `GET /v1/models`:

```jsonc
{
  "object": "list",           // Always "list" for paginated or collection endpoints.
  "data": [
    {
      "id": "qwen3-32b",      // Exact string to send in the "model" request field.
      "object": "model",      // Resource type tag.
      "created": 1798230420,  // Unix timestamp in seconds when the model was registered.
      "owned_by": "local"     // Provider or org label (often "openai", "vllm", or "library").
    }
  ]
}
```

## Chat Completions request and response

The core specification is `POST /v1/chat/completions`. Because the endpoint is stateless, the server stores no conversation memory between requests; the client sends the full conversation in `messages` every turn, relying on prefix {{< term kv-cache "KV caching" >}} on the server to avoid recomputing unchanged prompt prefixes.

Below is a concrete request using `messages` (including a multimodal content array), generation controls, and a strict JSON Schema `response_format` for structured outputs:

```jsonc
// POST /v1/chat/completions
// Authorization: Bearer sk-...
// Content-Type: application/json
{
  "model": "qwen3-32b",                 // Target model ID from GET /v1/models.
  "messages": [
    {
      "role": "system",                 // Instructions; newer OpenAI models also accept "developer".
      "content": "Extract the server host and port as JSON."
    },
    {
      "role": "user",                   // User turn; content can be a plain string or an array of parts.
      "content": [
        {"type": "text", "text": "Read the endpoint from this screenshot."},
        {
          "type": "image_url",          // Standard multimodal image part (HTTPS URL or data: URI).
          "image_url": {"url": "https://example.com/status.png"}
        }
      ]
    }
  ],
  "temperature": 0.2,                   // Sampling randomness in [0, 2]; lower is more deterministic.
  "max_completion_tokens": 128,         // Upper bound on generated tokens (reasoning + visible output).
  "stop": ["\n\n"],                     // Optional strings (up to 4) that halt generation on match.
  "stream": false,                      // false returns one JSON object; true switches to SSE chunks.
  "response_format": {                  // Constrains output text to match a JSON Schema.
    "type": "json_schema",
    "json_schema": {
      "name": "endpoint",               // Schema identifier (letters, digits, underscores, hyphens).
      "strict": true,                   // Enforces exact schema adherence; requires additionalProperties: false.
      "schema": {
        "type": "object",
        "properties": {
          "host": {"type": "string"},
          "port": {"type": "integer"}
        },
        "required": ["host", "port"],   // strict: true requires every property to be listed here.
        "additionalProperties": false   // strict: true requires rejecting undeclared keys.
      }
    }
  }
}
```

With `"stream": false`, the server returns HTTP `200 OK` and one `chat.completion` JSON object:

```jsonc
{
  "id": "chatcmpl-9a2f",                // Unique completion ID for logs and tracing.
  "object": "chat.completion",          // Fixed type tag for non-streaming chat responses.
  "created": 1798230420,                // Unix creation timestamp in seconds.
  "model": "qwen3-32b",                 // Actual model snapshot that served the request.
  "choices": [                          // Array because optional request field n can request >1 replies.
    {
      "index": 0,                       // Position in choices (0 when n is omitted or 1).
      "message": {
        "role": "assistant",            // Always "assistant" on model output.
        "content": "{\"host\":\"db.internal\",\"port\":5432}", // Model text (JSON string when structured).
        "refusal": null                 // Non-null explanation if a safety filter refused the request.
      },
      "finish_reason": "stop"           // Why generation stopped: stop, length, tool_calls, or content_filter.
    }
  ],
  "usage": {                            // Token accounting for billing and context-window tracking.
    "prompt_tokens": 312,               // Input tokens (text + image tokens).
    "completion_tokens": 14,            // Output tokens generated by the model.
    "total_tokens": 326,                // prompt_tokens + completion_tokens.
    "prompt_tokens_details": {
      "cached_tokens": 256              // Input tokens served from prefix cache at lower cost/latency.
    },
    "completion_tokens_details": {
      "reasoning_tokens": 0             // Hidden or thinking tokens counted inside completion_tokens.
    }
  }
}
```

Notice two subtle contract details in that response. First, `choices[0].message.content` is always a string even when `response_format` is `json_schema`, so the client still parses that string as JSON. Second, when a request fails before streaming starts (HTTP `400`, `401`, `404`, `429`, or `5xx`), compliant servers return one standard error envelope so clients can branch on HTTP status and `error.type` or `error.code`:

```jsonc
// HTTP/1.1 400 Bad Request
{
  "error": {
    "message": "Invalid schema for response_format 'endpoint': 'additionalProperties' must be false.",
    "type": "invalid_request_error",    // Broad class: invalid_request_error, authentication_error, rate_limit_error.
    "param": "response_format",         // Offending request field, or null when not tied to one parameter.
    "code": "invalid_json_schema"       // Machine-readable reason (or null); used for retry/handling logic.
  }
}
```

## Tool calling wire cycle

Tool calling works across two stateless HTTP requests: the server never runs the client's function. In turn 1, the client sends JSON Schema definitions in `tools` and the model returns `tool_calls` with `finish_reason: "tool_calls"`. In turn 2, the client runs the function locally, appends both the assistant's `tool_calls` message and a `role: "tool"` result message to `messages`, and sends the whole transcript again.

Turn 1 request declares the available functions:

```jsonc
{
  "model": "qwen3-32b",
  "messages": [
    {"role": "user", "content": "What is the weather in Tokyo?"}
  ],
  "tools": [
    {
      "type": "function",               // Standard tool wrapper type in Chat Completions.
      "function": {
        "name": "get_weather",          // Function name the model emits when calling this tool.
        "description": "Return current temperature and conditions for a city.",
        "strict": true,                 // Requests schema-constrained arguments where supported.
        "parameters": {                 // JSON Schema describing the function's arguments object.
          "type": "object",
          "properties": {
            "city": {"type": "string"}
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    }
  ],
  "tool_choice": "auto"                 // "auto" (model decides), "none", "required", or a specific function.
}
```

Turn 1 response pauses generation and hands a structured call request to the client:

```jsonc
{
  "id": "chatcmpl-9a30",
  "object": "chat.completion",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": null,                // Often null when the model emits only tool calls.
        "tool_calls": [                 // Array because the model can invoke multiple tools in parallel.
          {
            "id": "call_9",             // Server-generated ID; turn 2 must echo it in tool_call_id.
            "type": "function",
            "function": {
              "name": "get_weather",
              "arguments": "{\"city\":\"Tokyo\"}" // JSON-encoded string, NOT a nested JSON object.
            }
          }
        ]
      },
      "finish_reason": "tool_calls"     // Signals the client to execute tools and call back.
    }
  ]
}
```

Turn 2 request echoes the assistant's `tool_calls` message verbatim and appends one `role: "tool"` message per call ID:

```jsonc
{
  "model": "qwen3-32b",
  "messages": [
    {"role": "user", "content": "What is the weather in Tokyo?"},
    {
      "role": "assistant",              // Must preserve the assistant tool_calls turn in history.
      "content": null,
      "tool_calls": [
        {
          "id": "call_9",
          "type": "function",
          "function": {"name": "get_weather", "arguments": "{\"city\":\"Tokyo\"}"}
        }
      ]
    },
    {
      "role": "tool",                   // Tool output role.
      "tool_call_id": "call_9",         // Matches the exact id from assistant.tool_calls[0].id.
      "content": "{\"temp_c\":14,\"sky\":\"clear\"}" // Tool output serialized as a string.
    }
  ]
}
```

The model reads the `tool` message, writes a final natural-language answer, and stops with `finish_reason: "stop"`. Because `function.arguments` is a JSON-encoded string rather than an inline object, clients must validate and parse it defensively before calling local code—especially on smaller local models that occasionally emit malformed JSON when `strict: true` is unavailable.

## Streaming over SSE

Generating a full reply can take seconds, so interactive clients add `"stream": true` (and `"stream_options": {"include_usage": true}` when they also want {{< term token >}} totals). The server responds with HTTP `200 OK` and `Content-Type: text/event-stream`, flushing one unnamed SSE `data:` event per `chat.completion.chunk` JSON object. Instead of `choices[0].message`, every chunk carries `choices[0].delta` with only the incremental bytes produced since the previous chunk.

![Five-step diagram of a streamed Chat Completions SSE response. Step 1 opens tool slot 0 with id and function name. Step 2 streams partial JSON arguments across chunks that the client appends by index before parsing. Step 3 sends finish_reason tool_calls so the client parses the completed arguments string. Step 4 sends the final token usage chunk with an empty choices array when include_usage is true. Step 5 ends the stream with the literal data [DONE] sentinel, which is not valid JSON.](streaming-wire.svg)

Below is the exact wire sequence for a streamed tool call with `include_usage: true`:

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Transfer-Encoding: chunked

: 1. First chunk sets assistant role and opens tool_calls slot index 0 with id and name.
data: {"id":"chatcmpl-9a31","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"role":"assistant","content":null,"tool_calls":[{"index":0,"id":"call_9","type":"function","function":{"name":"get_weather","arguments":""}}]},"finish_reason":null}],"usage":null}

: 2. Subsequent chunks stream raw slices of arguments keyed by tool_calls[i].index.
data: {"id":"chatcmpl-9a31","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"function":{"arguments":"{\"city\":"}}]},"finish_reason":null}],"usage":null}

data: {"id":"chatcmpl-9a31","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\"Tokyo\"}"}}]},"finish_reason":null}],"usage":null}

: 3. Finish chunk sends empty delta and finish_reason; client can now JSON.parse arguments.
data: {"id":"chatcmpl-9a31","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"tool_calls"}],"usage":null}

: 4. Usage chunk (only when stream_options.include_usage is true): choices is empty [].
data: {"id":"chatcmpl-9a31","object":"chat.completion.chunk","choices":[],"usage":{"prompt_tokens":48,"completion_tokens":16,"total_tokens":64}}

: 5. Stream terminator: OpenAI convention on top of SSE (not valid JSON).
data: [DONE]

```

1. Plain text replies follow the exact same sequence, populating `delta.content` with short token strings instead of `delta.tool_calls`.
2. Tool arguments stream as arbitrary string slices—`{"city":` in one chunk and `"Tokyo"}` in the next—and parallel calls interleave across `index: 0`, `index: 1`, and so on. Clients must append each `arguments` slice into a string buffer keyed by `index` and parse JSON only after `finish_reason` arrives.
3. With `stream_options.include_usage: true`, intermediate chunks carry `"usage": null` and the final JSON chunk arrives with `"choices": []` and populated `usage`. Code that reads `chunk.choices[0]` without checking length crashes on that chunk.
4. `data: [DONE]` is an OpenAI wire convention, not part of the WHATWG SSE specification, and is not valid JSON. Parsers must match `[DONE]` before calling a JSON decoder.

## Where compatibility breaks across servers

Single-turn text chat works identically almost everywhere. Divergence shows up as soon as an application uses reasoning models, strict schemas, streaming usage, or local inference engines.

| Area | OpenAI Chat Completions | Cloud compat layers and local servers |
| --- | --- | --- |
| Instruction role | Accepts `developer` and `system` | Some open-weight chat templates reject `developer`, require one `system` message first, or enforce strictly alternating `user` and `assistant` turns |
| Output token cap | `max_completion_tokens` (covers reasoning + visible tokens; `max_tokens` deprecated and rejected on reasoning models) | Older local servers and gateways still expect `max_tokens` and may ignore `max_completion_tokens` |
| Reasoning traces | Raw {{< term chain-of-thought "chain of thought" >}} is hidden in Chat Completions | DeepSeek, SGLang, and llama.cpp return `message.reasoning_content` / `delta.reasoning_content`; newer vLLM uses `reasoning`; misconfigured servers leak raw `<think>...</think>` inside `content` |
| Tool calling and schemas | Enforces `strict: true` (`additionalProperties: false`, every property in `required`), `parallel_tool_calls`, and `tool_choice: "required"` | Structured output subsets vary; some providers restrict `tool_call_id` length or characters, omit `index` on streamed tool deltas, or reject advanced JSON Schema keywords |
| Streaming usage and errors | `stream_options.include_usage` emits a final `choices: []` chunk | Some servers ignore `stream_options` or place `usage` on the `finish_reason` chunk; mid-stream failures after `200 OK` headers arrive as JSON error payloads inside the SSE body rather than HTTP 5xx responses |
| Caching and engine knobs | Automatic prefix caching; fixed OpenAI request schema | Anthropic's native caching uses explicit breakpoints; vLLM, SGLang, and llama.cpp expose sampling and template knobs (`top_k`, `min_p`, `chat_template_kwargs`) via SDK `extra_body` |

On local servers, most compatibility bugs happen behind the HTTP layer rather than inside it. An open-weight engine such as vLLM or `llama-server` first renders `messages` and `tools` into one flat token string using the model's Jinja chat template (inserting delimiters such as `<|im_start|>`). It then runs a model-specific output parser (`--tool-call-parser`, `--reasoning-parser`) to turn raw output tokens back into `tool_calls` and `reasoning_content` JSON fields. If the server uses the wrong template or parser for a checkpoint, tool JSON or `<think>` tags spill into plain `content` even though the HTTP request was valid.

| Provider or server | Typical base URL | Primary role and caveats |
| --- | --- | --- |
| [OpenAI](https://platform.openai.com/docs/api-reference/chat) | `https://api.openai.com/v1` | Reference API; Chat Completions remains supported while new capabilities target `/v1/responses` |
| [Google Gemini](https://ai.google.dev/gemini-api/docs/openai) | `https://generativelanguage.googleapis.com/v1beta/openai/` | Official compatibility layer over Gemini models; Gemini-only features need the native API or `extra_body` |
| [Anthropic](https://platform.claude.com/docs/en/api/openai-sdk) | `https://api.anthropic.com/v1/` | Compatibility layer aimed mainly at testing and comparison; native Messages API exposes full caching, thinking, and tool controls |
| OpenRouter / LiteLLM | `https://openrouter.ai/api/v1` or self-hosted proxy | Translates one OpenAI-shaped client request into each upstream provider's native API with fallback and unified billing |
| [vLLM](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html) / SGLang | `http://localhost:8000/v1` | Production GPU servers supporting `extra_body` controls and explicit reasoning and tool-call parsers |
| [Ollama](https://ollama.com/blog/openai-compatibility) | `http://localhost:11434/v1` | Single-binary local runner; serves `/v1/chat/completions` and `/v1/responses` alongside its native `/api/chat` |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) (`llama-server`) | `http://localhost:8080/v1` | Lightweight C++ server for GGUF models with grammar-constrained JSON output |
| oMLX | `http://127.0.0.1:8000/v1` | Apple Silicon MLX server with prefix KV caching; used in [Qwen4-35B on M5 Pro]({{< ref "/ai/local-inference/qwen4-35b-a3b" >}}) |

## Chat Completions vs. the Responses API

Chat Completions was designed in 2023 for turn-based chat, before reasoning models, built-in server tools, and multi-step agent loops became common. To represent those primitives without bolting non-standard fields onto `messages`, OpenAI introduced the [Responses API](https://platform.openai.com/docs/api-reference/responses) (`POST /v1/responses`), and an industry consortium—including OpenAI, Hugging Face, Ollama, and vLLM contributors—published the [Open Responses](https://www.openresponses.org/) specification to standardize `/v1/responses` across open and closed backends.

![Side-by-side comparison of Chat Completions (POST /v1/chat/completions) and Responses API / Open Responses (POST /v1/responses). Chat Completions uses a stateless messages array, flat choices output with non-standard reasoning extensions, unnamed SSE chunks ending in data [DONE], and universal ecosystem support. Responses uses typed input and output items with optional previous_response_id state, first-class reasoning items, named semantic SSE events such as response.output_text.delta and response.completed, and growing open-source adoption via Open Responses.](chat-vs-responses.svg)

Comparing the wire format directly shows what changed. A `POST /v1/responses` request separates `instructions` from typed `input` items, and can optionally chain turns on the server via `previous_response_id`:

```jsonc
// POST /v1/responses
{
  "model": "gpt-6",
  "instructions": "Answer in one short sentence.", // Replaces the system/developer message.
  "previous_response_id": "resp_886a",             // Optional server-side turn pointer (omit for stateless calls).
  "input": "What port does HTTPS use?",            // Shorthand string or an array of typed input items.
  "stream": true
}
```

Instead of unnamed `chat.completion.chunk` deltas ending in `data: [DONE]`, `/v1/responses` streams named SSE `event:` types:

```text
: Named SSE events replace unnamed data-only chunks.
event: response.output_text.delta
data: {"type":"response.output_text.delta","output_index":0,"content_index":0,"delta":"HTTPS uses TCP port 443."}

: Final lifecycle event delivers the completed response object on a single data: line.
event: response.completed
data: {"type":"response.completed","response":{"id":"resp_886b","status":"completed", ...}}
```

Inside that `response` object (or in a non-streaming `200 OK` reply), `reasoning`, `function_call`, and `message` appear as sibling items in `output[]`:

```jsonc
{
  "id": "resp_886b",                    // Reusable as previous_response_id on the next turn.
  "object": "response",                 // Resource type tag for Responses API replies.
  "status": "completed",                // Lifecycle status: in_progress, completed, incomplete, or failed.
  "output": [                           // Typed sibling items instead of flat choices[0].message.
    {
      "type": "reasoning",              // First-class reasoning item (optional summary or encrypted state).
      "id": "rs_1",
      "summary": []
    },
    {
      "type": "message",
      "id": "msg_1",
      "role": "assistant",
      "content": [
        {"type": "output_text", "text": "HTTPS uses TCP port 443."}
      ]
    }
  ],
  "usage": {
    "input_tokens": 18,                 // Renamed from prompt_tokens.
    "output_tokens": 7,                 // Renamed from completion_tokens.
    "total_tokens": 25
  }
}
```

| Property | Chat Completions (`/v1/chat/completions`) | Responses / Open Responses (`/v1/responses`) |
| --- | --- | --- |
| Conversation state | Stateless; client resends full `messages[]` every turn | Stateless item array or optional server-side `previous_response_id` |
| Data model | `messages[]` in; `choices[0].message` out | Typed `input` and `output` items (`message`, `reasoning`, `function_call`) |
| Usage field names | `prompt_tokens` / `completion_tokens` | `input_tokens` / `output_tokens` |
| Reasoning traces | No standard field (`reasoning_content`, `reasoning`, or hidden) | First-class `reasoning` item with summary or encrypted opaque state |
| Streaming SSE format | Unnamed `data:` chunks ending in `data: [DONE]` | Named semantic SSE events (`response.output_text.delta`, `response.completed`) |
| Multi-provider portability | Near-universal across clouds, routers, and local servers | Growing via Open Responses; stateful features stay provider-specific |

When an application must route across many cloud APIs and local engines—such as a coding agent pairing {{< term mcp "MCP" >}} tools with a local MLX server—Chat Completions remains the most portable baseline. When an application targets OpenAI or an Open Responses server and relies on typed reasoning items or server-side tool loops, `/v1/responses` eliminates the ad hoc workarounds that Chat Completions requires.

## In a program

With the official `openai` Python SDK, redirecting a client from OpenAI to a local vLLM, Ollama, or oMLX server changes only the constructor arguments, and `extra_body` passes engine-specific fields without failing SDK type validation:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",  # Swap for OpenAI, Gemini, OpenRouter, or Ollama.
    api_key="EMPTY",                      # Real provider key for cloud endpoints.
)

resp = client.chat.completions.create(
    model="qwen3-32b",
    messages=[{"role": "user", "content": "What port does HTTPS use?"}],
    extra_body={                          # Passed straight into the top-level JSON request body.
        "top_k": 40,
        "chat_template_kwargs": {"enable_thinking": True},
    },
)
msg = resp.choices[0].message
# SDK models do not declare non-standard reasoning keys, so read them dynamically.
thinking = getattr(msg, "reasoning_content", None) or getattr(msg, "reasoning", None)
```

Reading the raw SSE response without an SDK makes every wire rule explicit. The standard-library Python function below parses the byte lines returned by `urllib.request.urlopen` for any OpenAI-compatible `POST /v1/chat/completions` stream:

```python
import json


def consume_chat_stream(raw_lines):
    text_parts, reasoning_parts = [], []
    tool_calls, usage = {}, None

    for raw in raw_lines:
        line = raw.decode("utf-8").rstrip("\r\n")
        # Ignore blank event delimiters, ":" keepalive comments, and non-data lines.
        if not line or line.startswith(":") or not line.startswith("data:"):
            continue

        # SSE strips at most one leading space after "data:".
        payload = line[5:].removeprefix(" ")
        # Check the OpenAI "[DONE]" sentinel before parsing JSON.
        if payload == "[DONE]":
            break

        chunk = json.loads(payload)
        if chunk.get("usage"):
            usage = chunk["usage"]

        # The trailing include_usage chunk has choices: []; guard before indexing [0].
        choices = chunk.get("choices") or []
        if not choices:
            continue

        delta = choices[0].get("delta") or {}
        if delta.get("content"):
            text_parts.append(delta["content"])

        # Handle both DeepSeek/SGLang/llama.cpp ("reasoning_content") and vLLM ("reasoning").
        thinking = delta.get("reasoning_content") or delta.get("reasoning")
        if thinking:
            reasoning_parts.append(thinking)

        # Accumulate partial tool-call name and JSON argument slices per index.
        for tc in delta.get("tool_calls") or []:
            idx = tc.get("index", 0)
            slot = tool_calls.setdefault(idx, {"id": "", "name": "", "arguments": ""})
            if tc.get("id"):
                slot["id"] = tc["id"]
            fn = tc.get("function") or {}
            if fn.get("name"):
                slot["name"] += fn["name"]
            if fn.get("arguments"):
                slot["arguments"] += fn["arguments"]

    return {
        "reasoning": "".join(reasoning_parts),
        "content": "".join(text_parts),
        "tool_calls": [
            # Parse each tool's assembled JSON string once streaming finishes.
            {**slot, "arguments": json.loads(slot["arguments"] or "{}")}
            for _, slot in sorted(tool_calls.items())
        ],
        "usage": usage,
    }
```

Pass the HTTP response from `urllib.request.urlopen(req)` directly as `raw_lines`, with `"stream": true` and `"stream_options": {"include_usage": true}` in the JSON body. Checking `payload == "[DONE]"` before `json.loads` prevents a decode error when the stream ends, guarding `if not choices` handles the trailing usage chunk without an index error, and buffering `arguments` per `index` lets fragmented JSON assemble cleanly before `json.loads` runs once at the end.

References: [OpenAI API Reference: Chat Completions](https://platform.openai.com/docs/api-reference/chat), [OpenAI API Reference: Responses](https://platform.openai.com/docs/api-reference/responses), [Open Responses specification](https://www.openresponses.org/), [Google Gemini OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai), [Anthropic OpenAI SDK compatibility](https://platform.claude.com/docs/en/api/openai-sdk), [vLLM OpenAI-compatible server](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html), [Ollama OpenAI compatibility](https://ollama.com/blog/openai-compatibility), [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server).
