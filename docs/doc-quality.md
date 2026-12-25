# Documentation quality grader

The [checked-in baseline report](doc-quality-report.md) ranks every public-site Markdown source as of website master `596d9e9d14199c1449832285a8275cb40f6b557c`. It is an editorial hygiene check, not a claim that people understand the page, that a feature exists, or that software authored the prose.

## Reproduce

Use Python 3.11 or newer and Zola 0.22.1, the site's current CI pin. No Python package install or network lookup is needed for the grader itself.

```sh
python3 scripts/test-grade-docs.py
zola build --output-dir /tmp/wawona-doc-quality
python3 scripts/grade-docs.py --built-dir /tmp/wawona-doc-quality \
  --against docs/doc-quality-baseline.json \
  --json /tmp/doc-quality.json --markdown /tmp/doc-quality.md
```

The console and JSON report identify each source path, physical line, rule, excerpt, severity, and suggested action. Markdown shows all page scores and the first priority findings. CI uploads both reports even when the regression check fails.

When editing, improve the findings, then regenerate the tracked objective baseline and report:

```sh
python3 scripts/grade-docs.py --built-dir /tmp/wawona-doc-quality \
  --write-baseline --markdown docs/doc-quality-report.md
```

Rebuild Zola after editing the content before running this command. CI confirms the tracked baseline equals the actual current counts and separately compares with the base branch's baseline. Adding a new kind of objective finding, increasing its count, or increasing a ranked sentence/paragraph length excess fails. Existing historical findings do not block unrelated changes. Updating the baseline cannot make new regressions disappear from the base-branch comparison. Deleted findings and shortened long passages are allowed. Changes to the scoring policy or glossary deserve editorial review.

## What the machine checks

- **Scope.** All 57 Markdown sources under `content/`, including FAQ and gallery. The built sitemap contains 57 URLs. Two docs index sections declare `render=false`; those are reported as source records, not scored live pages. Template-only pages without body prose and the generated protocol catalog receive no readability score. Their visible source lint findings are still listed. Template-rendered copy, metadata title/description strings, and other languages need separate review.
- **Punctuation.** Literal and HTML-encoded em dash; an en dash between words or numeric range bounds. Use a period, comma, colon, parentheses, or the repository's hyphen range style. Only visible prose counts.
- **Terminology.** Each tracked initialism in a page must appear with its full term at first use, using a parenthetical definition. A title/heading or FAQ question may introduce it if the first following substantive body block defines it. Later expansion does not fix an earlier undefined first mention. Known variant/plural forms are recognized. Unknown uppercase tokens require glossary classification, rather than invented expansions. Named brands, protocol/API proper names, environment variables and function-key labels have documented exceptions in [the policy](doc-quality-policy.json); refine them as the project evolves. Introductory copy should explain even exempt technical names when their purpose is not obvious.
- **Voice.** Match the precise vocabulary rules already specified by AGENTS.md. An exact prohibited phrase is a concrete editorial finding. Ambiguous metaphors and time-relative phrases are human review cues, not AI authorship detection. No classifier guesses who wrote a page.
- **Structure.** Body H1 and skipped heading levels. Zola provides the page title; use logical subheadings. FAQ summary questions are preserved for terminology checks, not treated as code or repeated share controls.
- **Links.** Generic labels such as "here" or "click here" lack context. Check local Markdown references, Zola `@/` paths, route aliases, and static files. With `--built-dir`, exact generated anchor IDs are used. Without it, uncertain anchor findings are advisory only. Absolute external destinations, unknown generated routes and raw HTML without a recognized link pattern are not asserted broken.
- **Sentence and paragraph size.** User/public guidance above 28 words per sentence or 100 words per paragraph/list item; contributor reference above 35/140. These are intentionally forgiving editorial prompts, not universal grammar rules. A Markdown table contributes terminology and punctuation checks but not sentence count. Lists count as separate prose segments. The scanner ignores frontmatter, fenced code, recognized indented code, inline code, links' destination URLs, comments, style/script/pre blocks and FAQ button/SVG internals. It retains link labels, questions and visible answers. Markdown parsing is a focused standard-library heuristic; uncommon dialect extensions and arbitrarily nested HTML require human inspection.

## Score

Start at 100. Subtract each category's penalty up to its cap:

| Category | Per finding | Maximum |
| --- | ---: | ---: |
| Punctuation | 4 | 12 |
| Terminology | 5 | 25 |
| Voice | 3 | 13 |
| Structure | 5 | 10 |
| Links | 5 | 20 |
| Sentence length | 2 | 12 |
| Paragraph length | 2 | 8 |

The score is an intentionally transparent lint index. It is not a probability, a validated reading-grade level, a measure of factual accuracy, or a substitute for user testing. A short page with no lint findings can score 100 without being useful. Pages with generated catalogs, unpublished sections, or no Markdown prose are explicitly excluded from the mean. Report the objective finding count with the score. Longer pages have more opportunities for issues; the capped dimensions and per-rule counts help comparisons without claiming a statistically calibrated metric.

## Human editorial and factual review

For newcomers, evaluate actual purpose and task clarity, terminology, actionable specificity, natural concise language, and navigation/structure. Score each of these five criteria independently; assess intended reader and newcomer separately. A documentation tutorial should help a novice complete a real task. A how-to guide should solve a specific problem; reference should be precise and searchable; explanation should make the concept understandable. These different purposes must not be collapsed into a sentence-length score.

A separate manual audit of live website master `4edabfaa` identified 29 rendered documentation routes (28 articles and hub), with 7 P0, 18 P1 and 4 P2 priorities. Its intended-reader score was 54/100 and newcomer score 35/100; user docs scored 53/38 and contributor docs 54/28 respectively. The 28 FAQ answers had 6 P0, 13 P1 and 9 P2. These were human/editorial review judgments using the five criteria above; they are independent of the machine index.

Priority documentation for the manual audit: Desktop, Graphics, macOS, Mode A/B, Platforms, Settings, Which Build. Priority FAQ question IDs: `ios-supported-versions`, `platforms-gates`, `weston-and-niri`, `when-desktop`, `why-choose-wawona`, `desktop-replacement`. Review their wording against the pinned [North Star](https://github.com/Wawona/Wawona/blob/52c1aac476ed083049fb2110fd016da88915b2f0/NORTH_STAR.md), Wawona development `353ce5a0`, and the actual accepted [platform evidence atlas](https://wawona.io/compatibility/). The empty North Star ledger does not itself disprove older runtime evidence.

Owner-confirmed correction, 2026-12-24: Wawona does not bundle Weston or Niri as part of its app. Typically such clients or nested desktops connect from remote systems over SSH and Wawona Bridge, with platform-native Wayland clients where supported. The grader blocks newly assertive current "bundles/ships with/includes" claims and the narrowly scoped FAQ shipping question with an unqualified Weston/Niri availability answer, excluding historical, negative or remote descriptions. Owner-fact blockers do not alter the machine readability score. Ambiguous wording such as "can run Weston from Machines" is an advisory factual review cue; it needs a concrete host/transport explanation rather than an automatic rewrite. Other dates, future tense, "latest", current support and release claims are cues to check actual immutable code/CI evidence and dates. Do not call a statement stale solely because it is old, and do not infer that a platform ships because it compiles.

## Research basis

- [Google developer style: abbreviations](https://developers.google.com/style/abbreviations) and [technical writing: words](https://developers.google.com/tech-writing/one/words) explain terminology introduction and audience context. This project enforces a stricter per-page rule.
- [Microsoft Style Guide: acronyms](https://learn.microsoft.com/style-guide/acronyms) and [simple words and concise sentences](https://learn.microsoft.com/en-us/style-guide/word-choice/use-simple-words-concise-sentences) support direct explanations and short sentences.
- [Google: headings](https://developers.google.com/style/headings) and [cross-references](https://developers.google.com/style/cross-references) recommend hierarchical headings and meaningful link labels.
- [Diátaxis](https://diataxis.fr/) differentiates tutorials, how-to guides, reference and explanation. Audience and purpose remain human editorial judgments.
- [CDC Clear Communication Index: limits of readability formulas](https://www.cdc.gov/ccindex/tool/index-different.html) explains why mechanical sentence and syllable measures omit purpose and audience. The grader deliberately avoids declaring actual comprehension or using an automated authorship detector.
