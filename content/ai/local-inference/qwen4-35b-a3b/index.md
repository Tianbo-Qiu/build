+++
title = 'Qwen4-35B-A3B-oQ4e-mtp on M5 Pro'
linkTitle = 'Qwen4-35B on M5 Pro'
date = '2026-12-11T17:15:00Z'
weight = 1
+++

Running a 35-billion-parameter {{< term llm "language model" >}} on a MacBook Pro is mostly a memory problem, not a compute problem. On an Apple M5 Pro with 48 GB of unified memory, `mlx-community/Qwen4-35B-A3B-oQ4e-mtp` failed to load under oMLX because its full 34.44 GB footprint did not fit into the 19.33 GB left free by macOS and open apps. Moving two parts of the model to the SSD dropped resident memory to 17.70 GB and delivered about 50 {{< term token "tokens" >}} per second, smooth enough for daily local chat and small edits without closing other software.

The short version:

- Real budget is free RAM, not the spec sheet. Chrome, VS Code, and a Linux VM already held ~27 GB of the 48 GB, leaving oMLX ~19 GB.
- This 4-bit model asks for 34.44 GB because it carries a ~12.5 GB N-gram lookup table on top of its 35B weights.
- Offloading that table plus 20% of the {{< term mixture-of-experts "mixture-of-experts" >}} layers to SSD cuts memory to 17.70 GB while keeping {{< term speculative-decoding "speculative decoding" >}} active.
- Offloading roughly halves decode speed compared with running wholly in RAM on the same chip, trading peak speed for keeping everyday apps open.
- In real OpenCode runs, it handled codebase tracing, a Go race fix, and a multi-file Python feature with self-corrected tests cleanly, trading slower turnaround (~1–4 min per task) for privacy and zero API cost.

![Architecture of the local setup. OpenCode CLI connects to the oMLX server on 127.0.0.1:8000 over the OpenAI-compatible /v1 API. oMLX splits work across the MacBook Pro: 17.7 GB stays in unified memory for GPU compute (backbone, MTP head, and 80 percent of experts), while the PLE table, 20 percent cold experts, and prefix KV cache are read on demand from the NVMe SSD with 652 GiB free.](stack.svg)

## The machine

This test ran on a normal workday desktop, not a wiped benchmark box.

| Item | State during the test |
| --- | --- |
| Hardware | Apple M5 Pro, 48 GB unified memory, 1 TB SSD (652 GiB free) |
| OS and tools | macOS 26.5.1, oMLX 0.8.6rc1 (`127.0.0.1:8000`), OpenCode 2.5.1 |
| Model | `mlx-community/Qwen4-35B-A3B-oQ4e-mtp` (33 GiB on disk) |
| Free RAM for oMLX | 18.6–19.6 GB (~27 GB held by macOS, Chrome, VS Code, and a Linux VM) |

Installed RAM is only half the story on a laptop. Before oMLX loaded anything, `vm_stat` showed most of the 48 GB already spoken for by open apps and compressed memory, leaving ~19 GB of dynamic headroom even with oMLX's memory guard set to `aggressive`. The NVMe SSD had 652 GiB free, leaving plenty of room for offloaded weights and cached prompts.

## Inside the name: Qwen4-35B-A3B-oQ4e-mtp

The checkpoint name encodes three tricks that keep a 35B model fast on a laptop, plus a fourth hidden inside `config.json`.

### 35B-A3B: 256 specialists, 8 awake at a time

A dense 35B model reads all 35 billion weights to produce every word, which hits laptop memory bandwidth hard. A mixture-of-experts layer splits its weights into 256 small specialists, and a tiny router wakes only 8 of them for each token (~3B active parameters). Because 248 specialists sit idle on any token, oMLX can keep 80% in unified memory and leave 20% on SSD, streaming a cold specialist only when the router asks for it.

![Animated illustration of Mixture of Experts routing with SSD offload. As tokens def, http, and sort arrive, the router wakes only a small subset of experts in blue while most stay idle. Eighty percent of experts stay in unified memory and twenty percent live on SSD, streamed only when selected.](moe-routing.svg)

### The 12.5 GB lookup table (PLE)

A plain 4-bit 35B model normally needs about 19–21 GB, so seeing 34.44 GB in oMLX is a surprise at first. Checking `config.json` explains the gap: Qwen4 attaches a 10-million-row phrase table (Per-Layer N-gram Embeddings, split across 128 shards) that adds about 12.5 GB in 4-bit. Like a reference book on a desk, each 3-token phrase hashes to one tiny row, so keeping all 128 shards on the NVMe SSD drops RAM from 34.44 GB to 21.92 GB immediately.

![Animated illustration of PLE N-gram SSD offload. A 3-token phrase hashes to one row ID inside a 128-shard 12.5 GB table on NVMe SSD, pulling only a single small embedding vector into unified memory instead of loading all 12.5 GB into RAM.](ple-lookup.svg)

### MTP: guess ahead, verify in one pass

During generation, reading weights from memory is the bottleneck, not arithmetic. Checking three candidate tokens through the 40-layer model takes almost the same time as generating one. Qwen4's `mtp` suffix adds a single built-in prediction layer that drafts the next few tokens cheaply, and the main model verifies them together in one pass: matches stay and the first mismatch is corrected, giving the same output distribution while often doubling or tripling decode speed on predictable text such as code.

![Animated diagram comparing normal 1-token-per-pass decoding against Qwen4 Multi-Token Prediction. First a small 1-layer MTP head drafts 3 tokens, next the main 40-layer model verifies all 3 in one parallel pass accepting the matches and fixing the mismatch, and finally the accepted tokens emit together for roughly 2 to 3 times the decode speed with the same output.](mtp-speculative.svg)

### oQ4e quantization and hybrid attention

Two quieter tricks round out the checkpoint. First, `oQ4e` applies mixed 4-bit {{< term quantization >}} (group size 64 for main weights, 32 for N-gram shards) so weights fit in a quarter of their 16-bit footprint while keeping sensitive layers sharper. Second, only 10 of the 40 layers use full attention (2 key-value heads each) while the other 30 use linear attention, so the {{< term kv-cache "KV cache" >}} grows much more slowly across long prompts than in a standard 40-layer transformer.

## Getting it running

Getting from an out-of-memory error to a tuned load took four small steps:

1. Full RAM load (34.44 GB) failed with HTTP 507 against the 18.60 GB free ceiling.
2. Turning on SSD N-gram offload (`qwen4_ple_ssd_offload`) dropped the model to 21.92 GB, still 2.6 GB short.
3. Turning on MoE expert offload (`moe_expert_offload_enabled`) at 60% resident dropped it to 14.45 GB while keeping Lightning MTP active. The first load then hit HTTP 409 because `transformers` blocks the checkpoint's custom Python tokenizer files until `trust_remote_code` is enabled; enabling it and reloading brought the model up in 4.05 seconds.
4. Checking oMLX's `/admin/api/models/Qwen4-35B-A3B-oQ4e-mtp/moe-offload-fit` endpoint showed 80% resident experts fit with 4 GB reserved for prompts and KV cache. Raising resident experts to 80% and enabling A8 prefill (`a8_prefill_enabled`, used by top M5 Pro 48 GB runs on `omlx.ai`) gave the final daily-driver setup.

![Horizontal bar chart comparing Qwen4-35B-A3B-oQ4e-mtp memory footprints against the 19.33 GB oMLX dynamic ceiling on a busy 48 GB M5 Pro: full RAM takes 34.44 GB and fails, PLE SSD offload drops it to 21.92 GB and is still 2.6 GB short, adding MoE expert offload at 80 percent resident drops it to 17.70 GB at 49.7 tokens per second, and 60 percent resident uses 14.45 GB at 47.3 tokens per second.](memory.svg)

In the oMLX dashboard (`http://127.0.0.1:8000/admin`), these live under Settings → Model Settings, with the memory guard (`aggressive`) and SSD prefix cache (`hot_cache_max_size = 0`) under Settings → Global Settings.

![Mockup of the oMLX Model Settings panel for Qwen4-35B-A3B-oQ4e-mtp showing six active settings: SSD N-gram Offload on, MoE Expert Offload at 80 percent, Lightning MTP on, A8 Prefill on, Max Context Window at 65536, and Trust Remote Code on, with global Prefill Memory Guard set to aggressive.](settings-ui.svg)

The same model settings as JSON (`PUT /admin/api/models/Qwen4-35B-A3B-oQ4e-mtp/settings`):

```json
{
  "qwen4_ple_ssd_offload": true,
  "moe_expert_offload_enabled": true,
  "moe_expert_offload_resident_fraction": 0.8,
  "mtp_enabled": true,
  "a8_prefill_enabled": true,
  "a8_prefill_min_tokens": 128,
  "max_context_window": 65536,
  "trust_remote_code": true
}
```

The {{< term context-window "context window" >}} is capped at 65,536 tokens (~45,000–50,000 words, or 4,000–6,000 lines of code) as a safe starting limit on 48 GB. Even though the checkpoint supports 1M tokens natively, keeping local sessions under 64K–128K avoids memory pressure and slow prefills.

## Wiring OpenCode to oMLX

oMLX exposes an {{< term openai-compatible-api "OpenAI-compatible API" >}} at `http://127.0.0.1:8000/v1`, authenticated with the API key in `~/.omlx/settings.json`. Adding an `omlx` provider to `~/.config/opencode/opencode.json` (with `chmod 600`) points OpenCode at the local model:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "omlx": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "oMLX",
      "options": {
        "baseURL": "http://127.0.0.1:8000/v1",
        "apiKey": "<YOUR_OMLX_API_KEY>"
      },
      "models": {
        "Qwen4-35B-A3B-oQ4e-mtp": {
          "name": "Qwen4-35B-A3B-oQ4e-mtp",
          "modalities": { "input": ["text", "image"], "output": ["text"] },
          "attachment": true,
          "limit": { "context": 65536, "output": 32768 }
        }
      }
    }
  },
  "model": "omlx/Qwen4-35B-A3B-oQ4e-mtp"
}
```

One non-interactive command confirms the full path from OpenCode to oMLX:

{{< parts >}}
~/.opencode/bin/opencode | The OpenCode CLI binary.
run | Send one prompt and exit, without opening the terminal UI.
"Reply with one short sentence confirming you are running via oMLX." | A short check that exercises the default model without touching files.
{{< /parts >}}

The first run took 20 seconds end to end because OpenCode sends its full system prompt and tool definitions up front. Follow-up turns in the same session hit oMLX's SSD prefix cache and skip most of that wait.

## Measured results

All local runs below were measured while Chrome, VS Code, and the Linux VM stayed open (200–256 output tokens on short runs, 128 on the 5.5K code runs). The last row shows full-RAM runs of the same model on M5 Pro 48 GB machines from `omlx.ai`, so the cost of offloading is clear.

| Run | {{< term ttft "TTFT" >}} (s) | Prefill (tok/s) | Decode (tok/s) | RAM (GB) |
| --- | ---: | ---: | ---: | ---: |
| 60% resident, short (35 tok) | 0.67 | 52 | 47.3 | 14.45 |
| 80% + A8, short (40 tok) | 0.76 | 54 | 49.7 | 17.70 |
| 80% + A8, 5.5K cold | 6.25 | 890 | 43.2 | 17.70 |
| 80% + A8, 5.5K warm prefix | 3.82 | 1,455 | 51.4 | 17.70 |
| Full RAM (`omlx.ai`, 4K) | — | 2,375–3,344 | 88–139 | ~34.4 |

On 40-token prompts, fixed per-request overhead dominates prefill; the 5.5K runs show real prompt-processing throughput. Two broader takeaways follow from the table:

- 80% resident (17.70 GB, loading in 2.36 s) is the practical ceiling on a busy 48 GB desktop. After the 5.5K runs, `vm_stat` showed about 11 GB of background app memory swapped out to hold 22.6 GB of wired pages, so pushing resident experts higher without closing other apps would only trade speed for swap thrashing.
- Offloading—especially keeping the 12.5 GB N-gram table on SSD—accounts for almost the entire gap between ~50 tok/s here and ~88–139 tok/s on `omlx.ai`. Closing the VM and heavy browser windows to free 38+ GB lets both offload toggles turn off for roughly double the speed.

## Where this setup sits

Numbers like 50 tok/s and 64K tokens are easier to judge on two concrete rulers: how fast text arrives compared with reading and cloud APIs, and how much code fits in one conversation.

![Two log-scale rulers showing where this local setup sits. On decode speed, 50 tokens per second sits well above human reading speed at 5 tokens per second and usable chat at 15 to 20, roughly half of full-RAM M5 Pro speed at 90 to 139 and below fast cloud APIs at 150 to 250 plus. On working context, 64K tokens holds 4 to 6 thousand lines of code, above 8K and 32K single-task windows and below 200K cloud coding agents and the 1M native model maximum.](where-we-stand.svg)

A rough rule of thumb is one token per three-quarters of an English word:

- Decode speed: human reading speed is roughly 4–5 tok/s (~200–250 words per minute), and 15–20 tok/s already feels usable for plain chat. At ~50 tok/s (~37 words per second), a 150-word answer finishes in about 4 seconds—snappy for conversation, though still slower than full-RAM local runs (90–139 tok/s) or fast cloud endpoints (150–250+ tok/s) when a model writes long reasoning traces or large files.
- Context size: 8K tokens holds 1–2 source files, and 32K covers a focused bug fix. Our 64K cap holds roughly 150 pages of prose or 4,000–6,000 lines of code, which is generous for chat and small edits; inside a coding agent like OpenCode, the system prompt and tool schemas claim roughly 10K–15K of that budget before the first turn, whereas cloud agents routinely work in 200K+ windows.

## Hands-on with OpenCode

Speed benchmarks only show whether a model fits the hardware. To test actual usefulness, four concrete tasks were run against `Qwen4-35B-A3B-oQ4e-mtp` through oMLX and OpenCode 2.5.1 on the same busy desktop:

| Task | Wall time | Outcome | What stood out |
| --- | ---: | --- | --- |
| Technical Q&A in OpenCode (TLS 1.3 on UDP) | 16.4 s | Accurate (under 100 words) | 49.0 tok/s decode inside OpenCode's 15.4K prompt; direct oMLX chat hit 53.7–65.0 tok/s |
| Codebase trace on this repo (OpenCode TUI) | 76 s (34.7 s warm CLI) | Exact file & line citations | 64.6 tok/s decode at 30.4K context (46% of 64K cap); inspected 6 files cleanly |
| Go token-bucket race + refill bug (OpenCode TUI) | 107 s | `go test -race -count=5` passed | 61.2 tok/s decode; caught mutex, negative refill, and lazy `last` init |
| Python `TTLCache` LRU + stats + tests (`opencode run`) | ~240 s | 13/13 `unittest` passed | First pass missed `dict` order on `get()`; own test caught it and model self-fixed |

Three short screen recordings captured live from OpenCode inside `tmux` show how the local setup feels across those workflows (long spinner waits compressed; top-right clock shows real wall time):

### Direct technical Q&A

{{< video src="qa-demo.mp4" poster="qa-demo.jpg" caption="Interactive OpenCode session against oMLX (16.4 s, 49.0 tok/s, 15.4K context used) answering why plain TLS 1.3 stalls on raw UDP." >}}

### Codebase trace in OpenCode

{{< video src="trace-demo.mp4" poster="trace-demo.jpg" caption="Read-only OpenCode session tracing how this site wraps and styles Markdown tables and fenced code blocks (1m 16s, 64.6 tok/s, 30.4K context used). Every cited file path and line range matches the repository." >}}

### Small coding-agent bug fix

{{< video src="agent-demo.mp4" poster="agent-demo.jpg" caption="OpenCode fixing all three bugs in a Go token-bucket rate limiter (1m 47s, 61.2 tok/s, 15.9K context used): adding sync.Mutex, guarding forward-only refill, and initializing last lazily, verified with go vet and go test -race -count=5." >}}

## Is it actually useful?

It is noticeably more capable than a simple local chat model. On focused engineering tasks—exploring an unfamiliar repo, fixing a concurrency bug, or building a small feature with unit tests—it drove OpenCode's {{< term tool-use "tool use" >}} loop reliably, cited exact file paths and line numbers without fabricating them, and used failing test output to diagnose and patch its own Python `dict` ordering mistake.

Where it holds up well:

- Daily local chat, private Q&A, and codebase tracing. Model load takes ~2.4 s, decode runs at 43–65 tok/s, warm-prefix repo traces finish in ~35 s, and nothing leaves the laptop.
- Scoped coding-agent tasks inside a few files, especially when backed by a fast test suite (`go test -race`, `unittest`) that gives the model concrete feedback.

Where frontier cloud models still keep a clear edge:

- Turnaround time under thinking overhead and SSD offload. Because the model defaults to long reasoning traces (580–1,470 hidden tokens for a short reply) and 890 tok/s cold prefill, a 1-file fix takes about a minute and a 2-file feature with tests takes roughly four minutes—fine for offline or background work, slower than interactive cloud sessions.
- Edge-case consistency outside test assertions. Across three runs on the Go rate limiter, `go test -race` passed every time, yet two runs left `l.last = now` rewinding on past timestamps while one run initialized `last` lazily and guarded it cleanly; reviewing diffs still matters.
- Sprawling multi-directory refactors that outgrow a 64K local context budget or trigger heavy cold prefills.

References: [oMLX](https://github.com/jundot/omlx), [Qwen4-35B-A3B-oQ4e-mtp on Hugging Face](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp), [oMLX M5 Pro 48 GB performance benchmarks](https://omlx.ai/benchmarks/performance?device=%5B%22M5%22%2C+%22Pro%22%5D&model_exact=Qwen4-35B-A3B-oQ4e-mtp&context=4096&memory_max=48), [Apple MLX](https://github.com/ml-explore/mlx), [OpenCode documentation](https://opencode.ai/docs/).
