# AGENTS.md

A personal knowledge base about building software, built with Hugo. Notes live in `content/`, grouped by topic (for example `content/k8s/container/namespace.md`).

## Writing notes

Notes explain how a thing really works, from first principles, the way Feynman would. The test: a person or an agent who knows nothing of the topic reads one note and comes away with both the big idea and the details, without needing another source.

The note forms described below (concept, overview, walkthrough, reference) are starting points, not rules. Choose or adapt whatever layout makes a topic clearest, such as a list of key ideas, a table that sets things side by side, a worked example, or a diagram, and update this file when a new form proves itself.

This guidance is a living record of what has made notes clearer, not a fixed spec, and it should get sharper over time rather than longer. When writing or reviewing a note turns up a better way to explain something, or a rule that got in the way:

1. Fix the note.
2. Decide whether the lesson is general or one-off. Only a general lesson changes this file.
3. Change the rule here, with the example that taught it, and merge, reword, or drop any rule it overlaps or contradicts.
4. Let older notes catch up when they're next edited, or in an occasional review pass.

Commit guidance changes on their own, with a message that says what was learned; the history of this file is the log of how the writing improved.

Structure:

- Start from why: the problem the thing solves, in terms the reader already has, and what people do without it. The Gradients note starts from a model's adjustable weights and a loss to lower.
- Put the whole picture first. The opening paragraph alone gives the main point, so a reader who stops there still has it. A short list of key ideas follows, and then sections that each add one layer of detail, each step following from the one before.
- Say what the note assumes, and link the note to read first when it builds on another.
- Introduce each term where it's first needed, not all up front, and go from a simple example to a harder one.
- Use headings only when a note has distinct parts. A heading says what its section shows ("Why right to left"), and every heading has text under it.

Explaining:

- New ideas, Feynman's way: a plain picture or a small experiment comes first, and the name after, such as nudging an input to see a derivative before the calculus rule.
- Compare with something the reader knows, such as a hillside for a gradient, and say where the comparison stops holding.
- Show the main idea from more than one angle: a number, a picture, an analogy, code.
- Make it concrete and worked: every rule has an example with real numbers, and no step is skipped. Arithmetic a reader might not know, such as a matrix times a vector, is written out once.
- Explain why things are the way they are, such as a design choice, a constraint, or history, and give the alternatives or counterexamples where they exist.
- If an idea won't explain simply, understand it better before writing, rather than writing around it.

Paragraphs:

- The first sentence states the paragraph's point. One topic per paragraph, 3–5 sentences. Several one-sentence paragraphs in a row should be a list.

Figures and code:

- Decide a figure's takeaway before drawing it, and put about one paragraph's worth of information in it. Show the big picture first, then one figure per part, and mark the part to look at in blue.
- Code is correct and has been run, short but never wrong for the sake of short, and goes from the simplest case to harder ones. Say how to run it.

Finally, read the finished note against its opening: it delivers what the first paragraph promises, and nothing else has crept in.

Style:

- Short sentences, one idea each, active voice.
- Pick one term for each idea and use it every time.
- Don't explain a term with another unexplained term.
- No bold for terms or emphasis.
- No filler headings.
- No shell commands or command output in concept notes. Walkthrough notes are the exception (see below).
- Use the serial (Oxford) comma.

Accuracy:

- Check every claim against a primary source (man pages, official docs, specs).
- Prefer precise words: "process", not "program"; "instance", not "copy" when it isn't one; "connection", not "session", for TCP. A session belongs to a layer above, such as a TLS session or a login, and can span several connections.
- Don't overgeneralize. If a detail holds only by default or only in one case, say so.

To show a short definition of a term on hover, tap, or keyboard focus, add it to `data/glossary.toml` and write `{{< term kubelet >}}` in the note, or `{{< term kubelet "Kubelet" >}}` to show different text. Mark the terms the note relies on but doesn't explain, and the key terms it explains, each only where it first appears; the term the note itself is about stays unmarked, as "Service" does in the Services note. Mark only the sense the entry defines: "loss" in a networking note is packet loss, not a model's loss. Glossary definitions follow the same accuracy rules as notes. Every entry is also listed on the Glossary page (`/glossary/`, `layouts/glossary.html`), sorted by name, each with its own anchor such as `/glossary/#kubelet`. Keep a definition to one or two sentences; a term that needs more gets a note, and the entry's `note` field links to it. Writing a note is when to check both ways. Mark each term it relies on without explaining, adding entries for any the glossary lacks. Add entries, with `note` set to the new note, for the key terms it explains, and mark those too where each first appears, so a reader sees the short definition before the full one, as `content/ai/deep-learning/autograd` does for computation graph, gradient, and loss. Then look through older notes for those terms used unexplained, as the LLM overview uses "loss".

The Tools page (`/tools/`, `layouts/tools.html`) lists tools and projects the owner has found useful. Each tool is one entry in `data/tools.toml`: a `name`; a `category`, which becomes a heading; a one-sentence `desc` that starts with what kind of thing it is ("A web UI for…"), with no marketing words; and whichever of `site`, `docs`, and `source` exist. An optional `org` names the company or foundation that runs the project now, checked on its site, repository, or license; leave it out when the organization has the tool's name or the project is run by its community. Add `org_url` with the organization's own page, and the name becomes a link. It shows muted, at the right end of the name's line. An optional `note` links to a note that uses the tool. A tool's icon is `static/tools/<id>.png`, named after its entry, 64px square, taken from the project's own favicon or logo mark. It shows at 20px beside the name, on a small white tile so dark logos stay visible in dark mode, and a tool without one shows just its name. Categories use common industry terms (AI, Kubernetes, Diagramming, Static site generators), and each tool has exactly one. Check each description against the project's own site or repository. Add only tools the owner asks for.

The Links page (`/links/`, `layouts/links.html`) lists pages the owner has collected that aren't tools: organizations, catalogs, and other references. Each link is one entry in `data/links.toml`: a `name`, which links to the page; a `category`, which becomes a heading (Organizations, Catalogs, Leaderboards, Blogs); a one-sentence `desc` that starts with what kind of thing it is ("A foundation that…", "A map of…"), with no marketing words; the `url`; and an optional `note` that uses it. A project the owner runs or uses goes on the Tools page instead, and its foundation can appear there as its `org`. A link's icon is `static/links/<id>.png`, made the same way as a tool's and shown the same way. Check each description against the page itself. Add only links the owner asks for.

Days are short, casual entries about the owner's day, one folder per day (`content/days/2026-11-16/index.md`) with any photo or diagram beside it. An entry is brief: its title says what happened ("Venti hot Caffè Americano, Starbucks"), its `date` gives the time, and the body is a photo, a diagram, and a line or two, with no references line. An optional `label` names a kind of day from `data/days.toml`, such as `good-coffee`, each with a `name` and a light and a dark color; new kinds get their own colors. Entries aren't pages of their own and aren't in the tree: `content/days/_index.md` sets them not to render, and the About page (`layouts/about.html`) shows them as a timeline: one vertical line, month names on it, newest first, and each entry a dot on the line in its label's color, or a tint of the link blue without a label. Only days with an entry appear, so nothing repeats from month to month. Each entry is a `<details>` that starts open and shows the date, time, and label; clicking its summary closes it, and following a link to it, such as `/about/#2026-12-03`, opens it again. A muted "Collapse all" button beside the Days heading closes every entry and becomes "Expand all" when all are closed. Without JavaScript the button is hidden and the entries stay open. The `date` carries the owner's local offset (`2026-11-16T09:20:00-08:00`), so the entry lands under the right day and month and shows local time. Photos in an entry show at most 16rem wide, or 24rem when wider than tall, so both kinds take about the same room. `layouts/_markup/render-image.html` gives every photo its width and height, so the page doesn't shift as it loads, and `loading="lazy"`, so a photo far down a long page waits until the reader scrolls near it. Chrome still fetches photos in closed entries near the top, so size matters more than lazy loading. Strip a photo's metadata (location, camera, time) before adding it, crop it to what's worth seeing, and keep it under about 1,000px, as JPEG.

An overview note introduces a whole field, as `content/ai/llm/overview/index.md` does for large language models. It opens with a definition and the field's components with one diagram, then defines the key terms in short grouped lists, one or two sentences each. History and comparisons come after: milestones with year, link, kind, and what changed; families or products grouped clearly; and tables of figures taken from primary sources such as papers and model cards. Keep the mechanism at the level of essentials; deeper detail belongs in its own note. Leave out benchmark scores and figures that makers report on different terms, and say why in one sentence.

A walkthrough note teaches a group of ideas by building them up and using them, as `content/k8s/deployment/index.md` does for containers, pods, ReplicaSets, and Deployments. It uses `##` headings, and it shows the commands a reader would run. Open with the definition, why the thing exists, and its parts as a few bullets with one diagram. Then give each part or mechanism its own short section, in the order the source teaches them, as `content/k8s/service/index.md` does. Keep sections flat and small rather than growing one long section; repeating a fact in two sections is fine. Write statements of fact, not advice or conversation: no "you should", no "that's enough for most uses", no lookup tables of options. Let components, diagrams, sequences, and tables carry the detail, and keep prose to how things work. Each command goes in a `parts` shortcode, one part per line as `text | explanation`, so the reader can point at a part and see what it does. Start a line with `+ ` for a default the reader can leave out; it stays hidden until they choose Show defaults. Use `{{< parts join="-" >}}` to split a generated name such as a pod name. Explain what each part means and what happens when it's left out, not every flag the command has. Show no command output; describe in prose what it shows.

A reference page packs a whole group of basics into one dense page, as `content/networking/basics/index.md` does for topologies, bandwidth and latency, layers, encapsulation, and addressing. It serves as a reminder and as the building blocks for later pages, so it keeps every important point and drops the gentle build-up. It opens with a short definition that names the parts, and right after it a one- or two-sentence mental model the rest of the page hangs on, such as "routing decides where a packet goes; NAT changes what the packet says about where it came from or where it's going." Then it gives each part a `##` section of short bullets and tables, with diagrams for structure. Things readers mix up get a table that sets them side by side, row by row, such as source and destination NAT, or NAT next to routing, firewalls, and proxies. Facts come from primary sources, and examples are real measurements, such as a packet capture or timings on a link shaped with `tc netem`, with the numbers in a table. It ends with how a program meets the topic, such as Go's `net` package. It reads as a page on the subject, never as notes on a book or chapter. The networking topic uses this form.

Diagrams are written in [D2](https://d2lang.com/). Some words are reserved D2 keywords and can't be shape names, such as `link`, `left`, `near`, and `layers`; a shape named `link` is dropped without an error. Dagre ignores `direction` on a container unless the container is a cell of a grid, so a row inside a container is drawn as a grid (`grid-rows: 1`) instead. Keep a diagram's height at its rendered width under about 1,000px: a long chain of boxes reads better as two columns or a grid than as one tall line. A note with a diagram is a folder (`content/k8s/architecture/index.md`) holding the `.d2` source and the rendered `.svg`, shown with a Markdown image whose alt text describes the diagram in words. Run `make diagrams` after changing a `.d2` file and commit both files; the site build doesn't need D2. `diagram.d2` at the repo root holds the shared style (dagre layout, the site's greys, light and dark) and is prepended to every source, so diagrams don't set colors. Diagrams render at their natural size and shrink to fit the column; its 22px text keeps large diagrams readable on phones, and small diagrams can set `**.style.font-size: 16` so they don't look heavier than the body text. D2's `**` glob styles shapes only, so arrow labels need `(* -> *)[*].style.font-size`. Diagrams wider than 900px, such as sequence diagrams, scroll sideways on phones instead of shrinking (`layouts/_markup/render-image.html`), so they can use larger text, around 30px. Add a diagram only when a picture shows structure that prose can't, and keep labels short. Show meaning with words in the labels, such as "orders UI + gift wrap", rather than with bold borders or other styling that needs a key. When a page shows variants of one mechanism, such as source NAT, destination NAT, and port translation, draw every variant in one fixed layout, so only the difference changes from one diagram to the next. Draw the packet itself, its fields as text (`src 192.168.50.10:59784`), as it looks before and after each step. The part that changes is in the site's link blue (`#0645ad`, `#8ab4f8` in dark mode), the one color diagrams use, and a label in words says what changed ("Request: the router changes the source address"), so the color is never the only cue. In a layout of boxes, such as header fields or the bytes of a packet, the box that changes gets a blue border as well as blue text, as `scripts/mtu-packets.py` draws the DF flag. D2 can't place fields precisely, so these are plain SVG from a script, as `scripts/nat-packets.py` draws for `content/networking/nat`. Data charts, which D2 can't draw, are plain SVG written by a script under `scripts/` (`scripts/llm-charts.py`), using the same greys and their own dark-mode colors; rerun the script after changing its data and commit the SVGs.

References go on the last line and point to primary sources only, never to the book or course being studied.

Guides followed: [Google Technical Writing One](https://developers.google.com/tech-writing/one) and [Two](https://developers.google.com/tech-writing/two), [Google developer documentation style guide](https://developers.google.com/style), [Microsoft Writing Style Guide](https://learn.microsoft.com/en-us/style-guide/welcome/), [Diátaxis explanation](https://diataxis.fr/explanation/), and [Research Debt](https://distill.pub/2017/research-debt/) (Olah and Carter) on why clear explanation is worth the work.

## Site

- `make serve` builds the search index, then previews at localhost:1313, including drafts. Rerun it to pick up new notes in search.
- `make new note=<topic>/<slug>` creates a draft note, e.g. `make new note=k8s/container/cgroups`.
- `make build` builds the site and search index into `public/`.
- `make diagrams` renders each changed `.d2` file under `content/` to an `.svg` beside it. It needs `d2` installed locally (`brew install d2`).
- `make run-image` builds the Docker image and serves it at localhost:8090. Change the port with `make run-image PORT=9000`.

The `Dockerfile` has two stages. The first runs `make build` with pinned Hugo and Node. The second serves `public/` with nginx (`nginx.conf`). The build copies `.git` on purpose, because "Updated" dates come from git history. Keep the Hugo version there in step with the one used locally.

Search uses [Pagefind](https://pagefind.app/) (pinned in the `Makefile`, run with npx). It indexes only the `<article data-pagefind-body>` of notes and section pages; section pages' child lists are excluded with `data-pagefind-ignore`. Cmd+K (Ctrl+K elsewhere) opens a search overlay, and Pagefind loads only on first use. The Search link goes to the `/search/` page (`content/search.md`, `layouts/search.html`). Both use Pagefind's Component UI, themed through `--pf-*` variables on `body` in `layouts/baseof.html`.

Each topic folder has an `_index.md` with its title.

Notes show "Created" from the `date` front matter, a UTC time that `make new` fills in. "Updated" comes from the file's last git commit (`enableGitInfo`) and appears only when it's a later UTC day than the created date. Pages render both in UTC, and a short script rewrites them in the reader's time zone.

In the tree and on section pages, subtopics sort by title and notes sort by created time, oldest first. A `weight` in front matter overrides that, lowest first, so a topic can read in order, as the AI topic does: Deep learning, then Large language models, then Agentic systems, each with its notes in reading order. Within one folder, give every page a weight or none, because a page without one sorts before the weighted ones. A `linkTitle` gives a shorter name for the tree and breadcrumbs, as "Overview" for the LLM overview, while the page keeps its full title. A moved note lists its old path in `aliases`, so old links still work.


Analytics are off unless the build sets `HUGO_ANALYTICS_SRC` to an analytics script URL, which is configured on the host, not in the repo. `layouts/_partials/analytics.html` loads it. Visiting any page with `?analytics=off` stops counting that browser, and `?analytics=on` restores it.

## Design

The UI is deliberately plain. Keep it that way: no toggles, menus, or JavaScript unless asked.

The exceptions are two 3D models: the home page robot, below, and the About page CyberBear.

The CyberBear (`layouts/_partials/cyberbear.html`, on the About page above Days) is a low-poly model of the stainless-steel bear sculpture outside Tesla's engineering headquarters in Palo Alto, shown on its concrete podium in a studio showroom rather than a made-up outdoor scene, so it never passes for the real site. Its caption says where the sculpture stands, what it is, and its size, links its name to the Palo Alto Online story, and ends by saying the shape is the owner's estimate from photos. `static/cyberbear/cyberbear3d.js` draws it with three.js. The showroom is a round seamless backdrop (a lathe whose floor curves up into the wall) in warm gallery grey, lit by a soft key light, a rim light, a wash that keeps a soft pool of light on the wall behind the bear from wherever the camera is, and `static/cyberbear/studio.hdr`, a 512×256 copy of the Poly Haven HDRI studio_small_09 (CC0) that also gives the steel its softbox reflections. LED strips with a soft glow run along the podium's top edges, and four uplights set into its top shine on the bear, as the city filing describes. The podium gets a cast-concrete texture and the steel a brushed grain, both drawn on canvases at load. Drag orbits the camera (OrbitControls, no panning). Pinch or Ctrl/⌘-scroll zooms, while plain scrolling still scrolls the page, and a vertical swipe on a phone scrolls too. Joined buttons under the caption set the lights (Bright, a warm gallery; Dim, a cool blue room where the LEDs lead but the bear stays readable) and the LEDs (Off, red, blue, and white as color dots, Cycle), one pressed in each; they start at Dim and Cycle. The view buttons (Side, Front ¾, Front, Back ¾) are one-shot moves with no pressed state. Turntable is a single toggle that starts on; a chosen view keeps turning from there, and dragging the bear turns it off. A muted hint after them says how to orbit and zoom. The row appears only once the scene is ready. The script loads when the figure nears the viewport and draws only while it is on screen. It shares the robot's vendored three.js through its own import map, plus `OrbitControls` and `RGBELoader` from the same version. `static/cyberbear/still.webp` shows until the scene is ready, and stays without JavaScript or WebGL; with reduced motion the turntable starts off.

The assets come from the sibling `cyberbear` project. `build_cyberbear.py -- --web <this repo>/static/cyberbear` builds the bear from Blender primitives, cuts the real 12 m podium tail to 6 m so the bear fills the column, and exports the glTF. `web_hdri.py` makes `studio.hdr` from the 1k HDRI. `web_still.sh <this repo>` renders the still from the live scene in headless Chrome, so it matches the first frame; rerun it after changing the scene. Re-export rather than editing the glTF by hand.

The home page robot (`layouts/_partials/robot.html`) appears only on the home page. Its head turns to follow the pointer. It is a real-time 3D model drawn with three.js: `static/robot/robot.glb` is a skinned glTF exported from the sibling `blender` project (`robot_web.blend`), with Body, Neck, and Head bones, Draco-compressed meshes, and WebP textures whose color, roughness, metalness, normals, and ambient occlusion were baked from the Cycles materials. `static/robot/robot3d.js` loads it when the figure nears the viewport, turns the bones toward the pointer with a spring (the body follows a little, the neck half, the head fully), and glances around on its own when the pointer is idle. The canvas is transparent, so the page background shows through in both color modes. `static/robot/still.webp` shows until the model is ready, and stays when JavaScript or WebGL is unavailable. With reduced motion the robot holds still. three.js 0.170.0 is self-hosted under `static/robot/vendor/three/` (MIT, license alongside) and mapped with an import map; the Draco decoder is in `static/robot/draco/`. Re-export the model from Blender rather than editing the glTF by hand, and keep the import map in step with the vendored version.

- Layout: a left sidebar shows the whole topic tree, always expanded, with the current page in bold. A breadcrumb sits above each title. The page stays left-aligned on wide screens.
- A "Search" link sits under the site title and opens the search page. A muted "⌘K" hint beside it points to the overlay shortcut.
- A muted "Theme: auto" button sits under the Search link (beside it on phones) and cycles auto, light, and dark. Auto follows the system. A choice is stored in `localStorage` and set as `data-theme` on `<html>` by a small script in `<head>`, before the page draws; colors switch through the `--` tokens, and `color-scheme` makes the diagrams, which carry their own dark styles, follow along. Without JavaScript the button is hidden and the system setting applies.
- Phones (under 48rem): the tree is hidden. Navigation is the site title, the Search link, the breadcrumb, and section pages that list their notes.
- Type: Libre Baskerville body at 16px with line height 1.75, Libre Franklin for headings and navigation, JetBrains Mono for code. Fonts are self-hosted in `static/fonts/` (Latin subset, OFL licenses alongside).
- The text column is 36rem, about 65 characters per line.
- Keep WCAG AA: text contrast at least 4.5:1, link targets at least 24px tall.

- Links inside notes are underlined, because color alone isn't enough to mark them. Navigation links aren't underlined.
- An email address is written `{{< email "address" >}}`: the word "email" with a small copy icon. Clicking it copies the address and shows "Copied"; without clipboard access or JavaScript it's a mailto link.
- Command parts (`parts` shortcode) show the command in a code block with each part's explanation listed below it, behind a thin left rule. Pointing at a part, in the command or the list, highlights both. Defaults are muted and hidden behind a Show defaults button; without JavaScript they stay visible.
- Glossary terms have a muted dashed underline. Their definition box is flat, with a border and no shadow, and stays inside the screen. Escape closes it.
- Math is LaTeX in the Markdown, `\(…\)` inline and `$$…$$` for display, rendered by KaTeX at build time: Hugo's passthrough extension (`hugo.toml`) hands it to `layouts/_markup/render-passthrough.html`, which calls `transform.ToMath` and writes HTML for the look plus MathML for screen readers. No JavaScript runs in the browser. Pages with math load `static/katex/katex.min.css` and its woff2 fonts, KaTeX 0.16.22, the version Hugo 0.161 bundles; update them together with Hugo. Display math is centered and scrolls sideways if it is too wide for a phone.
- Code uses JetBrains Mono with ligatures turned off, so text such as `<|im_end|>` or `->` shows exactly as typed.
- Code blocks use flat grey backgrounds. Syntax colors come from `assets/css/syntax.css`, generated with `hugo gen chromastyles` (`github` for light, `github-dark` for dark, each scoped to its color mode and to the matching `data-theme`, backgrounds removed). Hugo fingerprints the file, so a changed version gets a new URL.

- The site mark is a triangle of three blue scan-line pieces. `static/favicon.svg` is the source; `favicon.ico` (32px), `apple-touch-icon.png` (180px, white background), and `icon-512.png` (profile picture) are rendered from it.

All other styles live in `layouts/baseof.html`. After a UI change, check light mode, dark mode, and phone width.

## Git

- Never commit or push without asking first.
- Commit messages have no Co-Authored-By or other AI attribution lines.
- Keep every line of a commit message under 72 characters, subject and body.
