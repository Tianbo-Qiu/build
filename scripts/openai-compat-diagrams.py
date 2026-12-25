"""Draws the figures in content/ai/llm/openai-compatible-apis:
architecture.svg, streaming-wire.svg, and chat-vs-responses.svg.

Usage: python3 scripts/openai-compat-diagrams.py content/ai/llm/openai-compatible-apis

Plain SVG in the site's greys and link blue (#0645ad / #8ab4f8), with
dark-mode styles.
"""
import html
import os
import sys
import xml.etree.ElementTree as ET

out = sys.argv[1] if len(sys.argv) > 1 else 'content/ai/llm/openai-compatible-apis'
os.makedirs(out, exist_ok=True)

MONO = '"JetBrains Mono",Menlo,Consolas,monospace'
SANS = '"Libre Franklin",-apple-system,"Helvetica Neue",Arial,sans-serif'

BASE_STYLE = f'''
.ink{{fill:#222}} .muted{{fill:#666}} .accent{{fill:#0645ad}}
.paper{{fill:#fff}} .band{{fill:#f7f7f7}} .band-hi{{fill:#f2f6fc}}
.band-box{{fill:#f7f7f7;stroke:#ccc;stroke-width:1}}
.band-hi-box{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.2}}
.band-hi-dash{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.1;stroke-dasharray:4 3}}
.panel{{fill:#f6f6f6;stroke:#ccc;stroke-width:1.3}}
.panel-hi{{fill:#f2f6fc;stroke:#0645ad;stroke-width:1.5}}
.card{{fill:#fff;stroke:#bbb;stroke-width:1.3}}
.card-hi{{fill:#fff;stroke:#0645ad;stroke-width:1.7}}
.card-dash{{fill:#fff;stroke:#999;stroke-width:1.2;stroke-dasharray:5 4}}
.box-hi{{fill:#dce8fb;stroke:#0645ad;stroke-width:1.3}}
.pill-hi{{fill:#0645ad}} .pill-sub{{fill:#eee;stroke:#bbb;stroke-width:1.1}}
.line{{fill:none;stroke:#666;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
.line-hi{{fill:none;stroke:#0645ad;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
.line-dash{{fill:none;stroke:#0645ad;stroke-width:1.6;stroke-dasharray:5 4;stroke-linecap:round}}
.wall{{fill:none;stroke:#999;stroke-width:1.3;stroke-dasharray:6 4}}
.arrow{{fill:#666}} .arrow-hi{{fill:#0645ad}}
text{{font-family:{SANS};font-size:14px}}
.title{{font-size:19.5px;font-weight:600}}
.subtitle{{font-size:13.5px}}
.sec{{font-size:11.5px;font-weight:600;letter-spacing:0.05em}}
.hdr{{font-size:14.5px;font-weight:600}}
.node-t{{font-size:13.5px;font-weight:600}}
.node-s{{font-size:12px}}
.mono{{font-family:{MONO};font-size:11.4px}}
.mono-sm{{font-family:{MONO};font-size:10.5px}}
.step-num{{font-family:{MONO};font-size:11.5px;font-weight:700;fill:#fff}}
@media (prefers-color-scheme: dark){{
  .ink{{fill:#ddd}} .muted{{fill:#aaa}} .accent{{fill:#8ab4f8}}
  .paper{{fill:#111}} .band{{fill:#181818}} .band-hi{{fill:#151d2b}}
  .band-box{{fill:#181818;stroke:#444}}
  .band-hi-box{{fill:#151d2b;stroke:#8ab4f8}}
  .band-hi-dash{{fill:#151d2b;stroke:#8ab4f8}}
  .panel{{fill:#1a1a1a;stroke:#444}}
  .panel-hi{{fill:#151d2b;stroke:#8ab4f8}}
  .card{{fill:#161616;stroke:#555}} .card-hi{{fill:#161616;stroke:#8ab4f8}}
  .card-dash{{fill:#161616;stroke:#666}}
  .box-hi{{fill:#1a2b49;stroke:#8ab4f8}}
  .pill-hi{{fill:#8ab4f8}} .pill-sub{{fill:#222;stroke:#555}}
  .line{{stroke:#aaa}} .line-hi{{stroke:#8ab4f8}} .line-dash{{stroke:#8ab4f8}}
  .wall{{stroke:#555}}
  .arrow{{fill:#aaa}} .arrow-hi{{fill:#8ab4f8}}
  .step-num{{fill:#111}}
}}
'''


def esc(s):
    return html.escape(s)


def write_svg(name, w, h, label, body):
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{esc(label)}">',
        f'<style>{BASE_STYLE}</style>',
        *body,
        '</svg>',
    ]
    svg_text = '\n'.join(doc) + '\n'
    ET.fromstring(svg_text)
    path = os.path.join(out, f'{name}.svg')
    with open(path, 'w') as f:
        f.write(svg_text)
    print(f'wrote {path} ({w}x{h})')


def arrow_head(x, y, direction='right', cls='arrow'):
    if direction == 'down':
        pts = f'{x - 5},{y - 8} {x + 5},{y - 8} {x},{y}'
    elif direction == 'up':
        pts = f'{x - 5},{y + 8} {x + 5},{y + 8} {x},{y}'
    elif direction == 'right':
        pts = f'{x - 8},{y - 5} {x - 8},{y + 5} {x},{y}'
    else:
        pts = f'{x + 8},{y - 5} {x + 8},{y + 5} {x},{y}'
    return f'<polygon class="{cls}" points="{pts}"/>'


def step_badge(cx, cy, num):
    return (
        f'<circle class="pill-hi" cx="{cx}" cy="{cy}" r="10.5"/>'
        f'<text class="step-num" x="{cx}" y="{cy + 4}" text-anchor="middle">{num}</text>'
    )


def draw_architecture():
    """One client contract switching across four backend classes by swapping
    base_url, api_key, and model."""
    w, h = 860, 442
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">One HTTP contract, four kinds of LLM backend</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Swap base_url, api_key, and model to point one client at clouds, routers, or local engines.</text>')

    # Left: Client application + SDK
    b.append('<rect class="panel" x="20" y="74" width="236" height="348" rx="8"/>')
    b.append('<text class="muted sec" x="34" y="96">CLIENT APPLICATION</text>')

    b.append('<rect class="card" x="34" y="110" width="208" height="84" rx="6"/>')
    b.append('<text class="ink hdr" x="138" y="135" text-anchor="middle">App, editor, or agent</text>')
    b.append('<text class="muted node-s" x="138" y="156" text-anchor="middle">OpenAI SDK or plain HTTP</text>')
    b.append('<text class="muted node-s" x="138" y="176" text-anchor="middle">Sends messages[], tools[]</text>')

    b.append('<rect class="card-hi" x="34" y="210" width="208" height="106" rx="6"/>')
    b.append('<text class="accent node-t" x="48" y="233">3 values swap backend:</text>')
    b.append('<text class="ink mono" x="48" y="257">base_url = "…/v1"</text>')
    b.append('<text class="ink mono" x="48" y="278">api_key  = "sk-…"</text>')
    b.append('<text class="ink mono" x="48" y="299">model    = "…"</text>')

    b.append('<rect class="band-box" x="34" y="330" width="208" height="78" rx="6"/>')
    b.append('<text class="ink node-s" x="48" y="352" style="font-weight:600">Shared wire endpoints</text>')
    b.append('<text class="muted mono-sm" x="48" y="372">POST /v1/chat/completions</text>')
    b.append('<text class="muted mono-sm" x="48" y="391">GET  /v1/models</text>')

    # Center routing rail (x=256..418)
    b.append('<line class="line-hi" x1="256" y1="248" x2="374" y2="248"/>')
    b.append('<rect class="box-hi" x="268" y="218" width="96" height="60" rx="6"/>')
    b.append('<text class="accent mono-sm" x="316" y="242" text-anchor="middle">Bearer auth</text>')
    b.append('<text class="accent mono-sm" x="316" y="260" text-anchor="middle">JSON + SSE</text>')

    ys = [116, 204, 292, 380]
    b.append(f'<line class="line-hi" x1="374" y1="{ys[0]}" x2="374" y2="{ys[-1]}"/>')

    # Right: Four backend cards (x=420..840, width=420, height=74)
    backends = [
        (ys[0], True, '1. OpenAI (reference API)', 'https://api.openai.com/v1',
         'Defines Chat Completions and the newer Responses API.'),
        (ys[1], False, '2. Cloud provider compatibility layers', '…googleapis.com/v1beta/openai/ · api.anthropic.com/v1/',
         'Translate OpenAI requests onto Gemini or Claude backends.'),
        (ys[2], False, '3. Multi-provider gateways & routers', 'openrouter.ai/api/v1 · self-hosted LiteLLM proxy',
         'Route one key across many models with fallback and billing.'),
        (ys[3], True, '4. Local & self-hosted inference engines', 'vLLM (:8000) · Ollama (:11434) · llama-server · oMLX',
         'Render chat templates and parse tool calls and <think> tags.'),
    ]
    for cy, hi, title, url, desc in backends:
        top = cy - 37
        lcls = 'line-hi' if hi else 'line'
        acls = 'arrow-hi' if hi else 'arrow'
        ccls = 'card-hi' if hi else 'card'
        tcls = 'accent hdr' if hi else 'ink hdr'
        b.append(f'<line class="{lcls}" x1="374" y1="{cy}" x2="418" y2="{cy}"/>')
        b.append(arrow_head(420, cy, 'right', acls))
        b.append(f'<rect class="{ccls}" x="420" y="{top}" width="420" height="74" rx="6"/>')
        b.append(f'<text class="{tcls}" x="434" y="{top + 22}">{esc(title)}</text>')
        b.append(f'<text class="ink mono-sm" x="434" y="{top + 42}">{esc(url)}</text>')
        b.append(f'<text class="muted node-s" x="434" y="{top + 61}">{esc(desc)}</text>')

    write_svg(
        'architecture', w, h,
        'Architecture diagram showing one client application connecting over Bearer auth, JSON, and SSE to four kinds of OpenAI-compatible backends by changing base_url, api_key, and model: 1. OpenAI reference API, 2. Cloud provider compatibility layers such as Gemini and Anthropic, 3. Multi-provider gateways and routers such as OpenRouter and LiteLLM, and 4. Local and self-hosted inference engines such as vLLM, Ollama, llama-server, and oMLX.',
        b,
    )


def draw_streaming_wire():
    """Step-by-step streamed POST /v1/chat/completions SSE payload showing
    tool-call delta stitching, finish_reason, empty-choices usage chunk, and [DONE]."""
    w, h = 860, 502
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Anatomy of a streamed Chat Completions response (SSE)</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Each SSE event is a JSON chunk; tool args stream in parts, usage has choices: [], and [DONE] ends it.</text>')

    b.append('<rect class="panel" x="20" y="72" width="474" height="360" rx="8"/>')
    b.append('<text class="muted sec" x="36" y="94">STREAMED SSE EVENTS (TEXT/EVENT-STREAM)</text>')

    b.append('<rect class="panel" x="518" y="72" width="322" height="360" rx="8"/>')
    b.append('<text class="muted sec" x="534" y="94">CLIENT PARSER ACTION</text>')

    steps = [
        (108, 54, False, '1',
         'data: {"choices":[{"delta":{"role":"assistant","tool_calls":[',
         '  {"index":0,"id":"call_9","function":{"name":"weather"}}]}}]}',
         'Open tool slot 0',
         'Record id="call_9", name="weather"'),
        (172, 54, True, '2',
         'data: {"choices":[{"delta":{"tool_calls":[{"index":0,',
         '  "function":{"arguments":"{\\"city\\":"}}]}}]}  …  "\\"Tokyo\\"}"',
         'Append fragments by index',
         'Buffer raw strings; do not parse yet'),
        (236, 46, False, '3',
         'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}]}',
         '',
         'Finish and parse arguments',
         'JSON.parse("{\\"city\\":\\"Tokyo\\"}")'),
        (292, 54, True, '4',
         'data: {"choices":[],"usage":{"prompt_tokens":48,',
         '  "completion_tokens":16,"total_tokens":64}}',
         'Read final usage chunk',
         'Guard choices.length > 0 (choices is [])'),
        (356, 46, True, '5',
         'data: [DONE]',
         '',
         'Stop stream before JSON.parse',
         'OpenAI sentinel (not valid JSON)'),
    ]

    for y, bh, hi, num, l1, l2, pt, ps in steps:
        ccls = 'card-hi' if hi else 'card'
        lcls = 'line-hi' if hi else 'line'
        acls = 'arrow-hi' if hi else 'arrow'
        tcls = 'accent node-t' if hi else 'ink node-t'
        cy = y + bh / 2

        b.append(f'<rect class="{ccls}" x="44" y="{y}" width="438" height="{bh}" rx="6"/>')
        b.append(step_badge(34, cy, num))
        if l2:
            b.append(f'<text class="ink mono-sm" x="54" y="{y + 21}">{esc(l1)}</text>')
            b.append(f'<text class="muted mono-sm" x="54" y="{y + 40}">{esc(l2)}</text>')
        else:
            b.append(f'<text class="{"accent" if num == "5" else "ink"} mono-sm" x="54" y="{cy + 4}">{esc(l1)}</text>')

        b.append(f'<line class="{lcls}" x1="482" y1="{cy}" x2="530" y2="{cy}"/>')
        b.append(arrow_head(532, cy, 'right', acls))

        b.append(f'<rect class="{ccls}" x="532" y="{y}" width="294" height="{bh}" rx="6"/>')
        b.append(f'<text class="{tcls}" x="544" y="{y + 20}">{esc(pt)}</text>')
        b.append(f'<text class="muted node-s" x="544" y="{y + (39 if bh >= 50 else 36)}">{esc(ps)}</text>')

    # Footer bar
    b.append('<rect class="band-hi-box" x="20" y="446" width="820" height="40" rx="6"/>')
    b.append('<text class="ink node-s" x="430" y="471" text-anchor="middle">Step 4 requires stream_options: {"include_usage": true}; plain text replies stream delta.content the same way.</text>')

    write_svg(
        'streaming-wire', w, h,
        'Five-step diagram of a streamed Chat Completions SSE response. Step 1 opens tool slot 0 with id and function name. Step 2 streams partial JSON arguments across chunks that the client appends by index before parsing. Step 3 sends finish_reason tool_calls so the client parses the completed arguments string. Step 4 sends the final token usage chunk with an empty choices array when include_usage is true. Step 5 ends the stream with the literal data [DONE] sentinel, which is not valid JSON.',
        b,
    )


def draw_chat_vs_responses():
    """Side-by-side comparison of Chat Completions (/v1/chat/completions)
    and Responses API / Open Responses (/v1/responses)."""
    w, h = 860, 444
    b = []
    b.append(f'<rect class="paper" x="0" y="0" width="{w}" height="{h}"/>')
    b.append('<text class="ink title" x="20" y="32">Two contracts: Chat Completions vs. Responses API</text>')
    b.append('<text class="muted subtitle" x="20" y="54">Chat Completions is the common baseline; /v1/responses standardizes typed items and reasoning.</text>')

    # Left panel: Chat Completions
    b.append('<rect class="panel" x="20" y="72" width="400" height="354" rx="8"/>')
    b.append('<text class="ink hdr" x="34" y="98">Chat Completions</text>')
    b.append('<text class="muted mono-sm" x="406" y="98" text-anchor="end">POST /v1/chat/completions</text>')

    left_cards = [
        (114, 68, 'Input: stateless messages[] array',
         'Client resends full transcript every turn:',
         '[{role:"system"}, {role:"user"}, {role:"tool"}]', True),
        (194, 68, 'Output: choices[0].message',
         'Flat text + tool_calls[]; reasoning traces sit in',
         'non-standard reasoning_content or reasoning fields', False),
        (274, 68, 'Streaming: unnamed SSE data chunks',
         'Every event is chat.completion.chunk;',
         'ends with literal data: [DONE] sentinel', True),
        (354, 58, 'Ecosystem role',
         'Universal baseline across cloud compat layers,',
         'routers, vLLM, Ollama, llama.cpp, and oMLX', False),
    ]
    for y, ch, t, s1, s2, is_mono in left_cards:
        b.append(f'<rect class="card" x="34" y="{y}" width="372" height="{ch}" rx="6"/>')
        b.append(f'<text class="ink node-t" x="46" y="{y + 20}">{esc(t)}</text>')
        b.append(f'<text class="muted node-s" x="46" y="{y + 39}">{esc(s1)}</text>')
        s2_cls = 'muted mono-sm' if is_mono else 'muted node-s'
        b.append(f'<text class="{s2_cls}" x="46" y="{y + (56 if ch > 60 else 52)}">{esc(s2)}</text>')

    # Right panel: Responses API / Open Responses
    b.append('<rect class="panel-hi" x="440" y="72" width="400" height="354" rx="8"/>')
    b.append('<text class="accent hdr" x="454" y="98">Responses / Open Responses</text>')
    b.append('<text class="accent mono-sm" x="826" y="98" text-anchor="end">POST /v1/responses</text>')

    right_cards = [
        (114, 68, 'Input: typed items (+ optional state)',
         'Accepts instructions + typed input items, or',
         'previous_response_id for server-side history', True),
        (194, 68, 'Output: typed output[] items',
         'First-class items for text, tool calls, and',
         'reasoning blocks (summary or encrypted)', False),
        (274, 68, 'Streaming: named semantic SSE events',
         'Uses explicit SSE event: names:',
         'response.output_text.delta · response.completed', True),
        (354, 58, 'Ecosystem role',
         'OpenAI default; openresponses.org brings a',
         'shared schema to Hugging Face, vLLM, and Ollama', False),
    ]
    for y, ch, t, s1, s2, is_mono in right_cards:
        b.append(f'<rect class="card-hi" x="454" y="{y}" width="372" height="{ch}" rx="6"/>')
        b.append(f'<text class="accent node-t" x="466" y="{y + 20}">{esc(t)}</text>')
        b.append(f'<text class="muted node-s" x="466" y="{y + 39}">{esc(s1)}</text>')
        s2_cls = 'ink mono-sm' if is_mono else 'muted node-s'
        b.append(f'<text class="{s2_cls}" x="466" y="{y + (56 if ch > 60 else 52)}">{esc(s2)}</text>')

    write_svg(
        'chat-vs-responses', w, h,
        'Side-by-side comparison of Chat Completions (POST /v1/chat/completions) and Responses API / Open Responses (POST /v1/responses). Chat Completions uses a stateless messages array, flat choices output with non-standard reasoning extensions, unnamed SSE chunks ending in data [DONE], and universal ecosystem support. Responses uses typed input and output items with optional previous_response_id state, first-class reasoning items, named semantic SSE events such as response.output_text.delta and response.completed, and growing open-source adoption via Open Responses.',
        b,
    )


if __name__ == '__main__':
    draw_architecture()
    draw_streaming_wire()
    draw_chat_vs_responses()
