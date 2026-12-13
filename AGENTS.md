# Project report conventions

## Presentation composition (user instruction, 2026-12-10)

- Apply these rules to PowerPoint presentations and HTML presentation slides, including their generators. They refine the composition defaults of presentation skills used in this project.
- Use the user's narration draft as the basis for the presentation's order and emphasis. Do not turn each paragraph into one text-heavy slide or copy the full narration onto the screen.
- Give each slide one main point, expressed in roughly one or two short, essential sentences. Chart labels, necessary units, sample sizes and concise source notes may accompany that point; do not use them to fit the full explanation onto the slide.
- Prefer more slides with clear, separate messages over fewer crowded slides. Split observations, hypotheses, implementation changes, results and interpretations into separate slides when each needs attention. Split content before reducing font size.
- Put only what the audience needs to see at that moment on the slide. Keep extended explanation and delivery guidance in a separate narration file, not visible slide content or audience-facing HTML panels. Avoid repeating the same conclusion in a title, paragraph and bottom takeaway.
- Prefer visual presentation of numbers: prominent values for a key result, before/after comparisons for changes, charts for trends or method comparisons, and diagrams for processes or examples.
- Use tables only when precise row-and-column lookup or comparison is genuinely the clearest representation. Do not default to tables simply because the source data is tabular. Move comprehensive numeric reference tables to an appendix or separate detailed report when needed.
- Preserve scientific context when simplifying: distinguish question sets, units, evidence retention versus answer accuracy, measurement boundaries and uncertainty. Keep necessary context beside the visual or on a dedicated methodology slide; do not imply incomparable results are directly comparable.
- Keep the required fixed baselines, token-bracketing controls and quality-cost evidence available across the deck or appendix. The one-message-per-slide rule changes how evidence is presented, not which evidence is retained.
- When a new narration draft is supplied, map its intended messages to slides and build the necessary pages under these rules. Do not assume the current deck's page count or table-based layouts must be retained.

## General report rules

- All generated `index.html` reports are audience-facing materials that the user presents directly to their professor.
- Do not include private presenter coaching, suggested oral scripts, “교수님께는 이렇게 설명”, or instructions addressed only to the user in these reports. If specifically requested, keep presenter notes in a separate file, not in the visible report or its expandable panels.
- Apply this rule to report generators as well as rendered HTML so regeneration preserves it.
- Distinguish independent paper-based implementations from author-provided official code, and distinguish the baseline from our modifications.
- When aggregates look identical, check per-question outcomes and show enough precision to avoid hiding differences through rounding. Equal totals do not imply identical successful-question sets.
- Use accessible Korean and distinguish comparisons with the original paper from tests of our own modification hypotheses.

## Shared tradeoff evaluation (user instruction, 2026-10-07)

- For frozen Top-40 experiments, always show fixed Top-40, Top-20, Top-10, Top-5 and fixed k nearest each adaptive method's observed mean output count. Preserve floor/ceil and actual token-bracketing controls when counts/tokens differ. Show full fixed-k trend when already available.
- Judge tradeoffs jointly: prompt tokens, all-gold retention, mean fact recall, and mean/p95 selector time. Do not label an adaptive method bad solely because Top-40 preserves more evidence, or good solely because it saves tokens.
- State both Top-40 token saving/evidence loss and the comparison to similar-size/similar-token fixed baselines. Separate compression benefit from an advantage of adaptive selection.
- Report measured quality-cost tradeoffs and uncertainty; do not invent a universal utility score or silently assume an acceptable quality loss. Any quality target used for sensitivity analysis is an illustrative scenario until the user adopts it.
- Evidence retention is not answer accuracy. Fixed prefix evidence retention is monotonic in k; actual LLM answer quality need not be.
- Use matching timing samples and boundaries for comparative claims; distinguish selector time, prompt packing, offline preprocessing, retrieval, and LLM generation. Never count unmeasured stages as zero.
- Apply the same principle to RECOMP, DPS, LongLLMLingua, and Adaptive-RAG. Do not equate sentences with chunks, or force routing algorithms into a misleading fixed-pool comparison; use actual token/call budgets and explain unit differences.

## Audience-facing prose (user clarification, 2026-10-07)

- Keep editing history and assistant-to-user explanations out of report HTML, including expandable panels: no “추가했습니다”, “반영했습니다”, “소수점을 표시했습니다”, instructions about where files were placed, or how the user should read the report. Communicate those only in chat.
- Describe the experiment directly. Retain necessary methodology, metric definitions, limitations, source citations and provenance; rewrite meta explanations as standalone research statements instead of deleting scientific context.
- Apply this to overview pages, planned-method placeholders and report generators so rebuilding does not reintroduce conversational prose.

## Dataset and reproduction scope

- Link the dated overview to a separate audience-facing 공통기준 page. Keep private Q&A explanations in chat unless requested for reports.
- Do not imply all paper-native experiments were rerun before the common benchmark. CDP is not our local dataset; MultiHop-RAG is the common dataset, not a metric. Distinguish dataset, candidate count, and metrics.
- Deferred answer generation is a staged causal diagnosis, not solely cost saving. Local Ollama can avoid external API charges; final quality and end-to-end efficiency still require controlled answer evaluation.
- Adaptive-RAG cached-answer replay uses author-provided historical answers and is not newly generated answers or common MultiHop-RAG end-to-end evaluation.
