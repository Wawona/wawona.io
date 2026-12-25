#!/usr/bin/env python3
"""Repeatable Markdown editorial diagnostics for public Wawona.io pages."""
from __future__ import annotations

import argparse
import collections
import html
import json
import posixpath
import xml.etree.ElementTree as ET
import re
import sys
import tomllib
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "docs/doc-quality-policy.json"
BASELINE_PATH = ROOT / "docs/doc-quality-baseline.json"
URL = re.compile(r"(?i)(?:https?://|mailto:|www\.)[^\s<>]+")
LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\((<[^>]+>|(?:[^()\s]|\([^()]*\))+)(?:\s+[\"'][^\"']*[\"'])?\)")
IMAGE = re.compile(r"!\[([^\]\n]*)\]\((?:[^()]|\([^()]*\))*\)")
REF_DEF = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(\S+)")
REF_LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\[([^\]\n]*)\]")
WORD = re.compile(r"\b[\w]+(?:[-'][\w]+)*\b", re.UNICODE)
ACRONYM = re.compile(r"(?<![\w-])([A-Z][A-Z0-9]{1,11})(s)?(?![\w-])")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
LIST = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")
GENERIC_LINK = re.compile(r"^(?:click here|here|read more|learn more|this link|link|more|this)$", re.I)
PUNCT = re.compile(r"\u2014|(?<=\w)\s*\u2013\s*(?=\w)")
TERMINATOR = re.compile(r"(?<=[.!?])\s+(?=[\"'“‘(\[]*[A-Z0-9])")


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    group: str
    key: str
    message: str
    excerpt: str
    gate: bool = True
    excess: int = 1


@dataclass
class Segment:
    line: int
    text: str
    kind: str


def read_meta(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() not in {"+++", "---"}:
        return {}, 0
    marker = lines[0].strip()
    for i in range(1, len(lines)):
        if lines[i].strip() == marker:
            if marker == "+++":
                try:
                    return tomllib.loads("\n".join(lines[1:i])), i + 1
                except tomllib.TOMLDecodeError:
                    return {}, i + 1
            return {}, i + 1
    return {}, 0


def code_spans(line):
    """Ranges of matching backtick runs (one or more backticks)."""
    pos = 0
    for match in re.finditer(r"(?<!`)(`+)(?!`)", line):
        if match.start() < pos:
            continue
        closing = re.search(r"(?<!`)" + re.escape(match.group()) + r"(?!`)", line[match.end():])
        if closing:
            pos = match.end() + closing.end()
            yield match.start(), pos


def mask_inline_code(line):
    out, pos = [], 0
    for start, end in code_spans(line):
        out.extend((line[pos:start], " "))
        pos = end
    out.append(line[pos:])
    return "".join(out)


def html_visible(line):
    # Inline code/HTML attributes are identifiers, not human-facing prose.
    line = re.sub(r"(?is)<(code|script|style|pre|svg|button)\b[^>]*>.*?</\1>", " ", line)
    line = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", line)
    line = re.sub(r"<[^>]*>", " ", line)
    return html.unescape(line)


def prose(line):
    line = mask_inline_code(line)
    line = IMAGE.sub(lambda m: m.group(1), line)
    line = LINK.sub(lambda m: m.group(1), line)
    line = REF_LINK.sub(lambda m: m.group(1), line)
    line = URL.sub(" ", line)
    line = html_visible(line)
    line = re.sub(r"(?<![\\\w])[*_~]{1,3}|[*_~]{1,3}(?!\w)", "", line)
    line = re.sub(r"\\([\[\]()*_#])", r"\1", line)
    return " ".join(line.split())


def scan(text):
    """Return visible segments and Markdown links, preserving physical source lines."""
    _, meta = read_meta(text)
    lines = text.splitlines()
    fence = None
    comment = False
    raw_block = None
    in_summary = False
    links = []
    definitions = {}
    pending_refs = []
    segments = []
    for i, raw in enumerate(lines[meta:], meta + 1):
        line = raw
        # Multiline HTML comments are invisible.
        while True:
            if comment:
                end = line.find("-->")
                if end < 0:
                    line = ""
                    break
                line = line[end + 3:]
                comment = False
            start = line.find("<!--")
            if start < 0:
                break
            end = line.find("-->", start + 4)
            if end < 0:
                line = line[:start]
                comment = True
                break
            line = line[:start] + line[end + 3:]
        qline = re.sub(r"^(?: {0,3}>[ \t]?)+", "", line)
        if fence:
            if re.match(r"^\s*" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}\s*$", qline):
                fence = None
            continue
        f = FENCE.match(qline)
        if f:
            fence = (f.group(1)[0], len(f.group(1)))
            continue
        if raw_block:
            close = re.search(r"</" + raw_block + r"\s*>", qline, re.I)
            if not close:
                continue
            qline = qline[close.end():]
            raw_block = None
        raw_start = re.search(r"<(script|style|pre|code|svg|button)\b[^>]*>", qline, re.I)
        if raw_start and not re.search(r"</" + raw_start.group(1) + r"\s*>", qline[raw_start.end():], re.I):
            raw_block = raw_start.group(1).lower()
            qline = qline[:raw_start.start()]
        qline = re.sub(r"(?is)<(svg|button|script|style|pre|code)\b[^>]*>.*?</\1>", " ", qline)
        if not qline.strip():
            segments.append(Segment(i, "", "blank"))
            continue
        # Indented code starts after a blank line; list continuation is retained.
        if ((qline.startswith("    ") or qline.startswith("\t")) and segments
            and segments[-1].kind in {"blank", "code"}):
            segments.append(Segment(i, "", "code"))
            continue
        d = REF_DEF.match(qline)
        if d:
            definitions[d.group(1).casefold()] = d.group(2).strip("<>")
            continue
        for link in LINK.finditer(qline):
            # Link regex is run on the original text; ignore whole fenced/inline code,
            # but keep code-formatted link labels because they remain real links.
            if any(start <= link.start() < end for start, end in code_spans(qline)):
                continue
            links.append((i, prose(link.group(1)) or link.group(1).strip("`"), link.group(2).strip("<>")))
        for link in REF_LINK.finditer(qline):
            if any(start <= link.start() < end for start, end in code_spans(qline)):
                continue
            pending_refs.append((i, prose(link.group(1)) or link.group(1), (link.group(2) or link.group(1)).casefold()))
        for anchor in re.finditer(r"<a\b[^>]*\bhref=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", qline, re.I):
            links.append((i, prose(anchor.group(2)), anchor.group(1)))
        summary_open = bool(re.search(r"<summary\b", qline, re.I))
        if summary_open:
            in_summary = True
        is_question = in_summary
        if re.search(r"</summary\s*>", qline, re.I):
            in_summary = False
        heading = HEADING.match(qline)
        if is_question:
            segments.append(Segment(i, prose(qline), "question"))
        elif heading:
            segments.append(Segment(i, prose(heading.group(2)), "heading:" + str(len(heading.group(1)))))
        elif re.match(r"^\s*<h[1-6]\b", qline, re.I):
            level = re.search(r"<h([1-6])\b", qline, re.I).group(1)
            segments.append(Segment(i, prose(qline), "heading:" + level))
        elif re.match(r"^\s*\|", qline):
            if not re.match(r"^\s*\|[ :|-]+\|?\s*$", qline):
                segments.append(Segment(i, prose(qline.replace("|", " ")), "table"))
        elif LIST.match(qline):
            segments.append(Segment(i, prose(LIST.sub("", qline)), "list"))
        elif re.match(r"^\s*([-*_])(?:\s*\1){2,}\s*$", qline):
            segments.append(Segment(i, "", "blank"))
        else:
            segments.append(Segment(i, prose(qline), "prose"))
    for i, label, ref in pending_refs:
        if ref in definitions:
            links.append((i, label, definitions[ref]))
    return segments, links


def slug(value):
    value = unicodedata.normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


def pages(root):
    result = {}
    routes = {}
    for path in sorted((root / "content").rglob("*.md")):
        text = path.read_text()
        meta, _ = read_meta(text)
        segments, links = scan(text)
        relative = path.relative_to(root / "content")
        route = "/" + (relative.parent.as_posix().strip(".") if relative.name == "_index.md"
                       else (relative.parent / meta.get("slug", relative.stem)).as_posix().strip("."))
        route = "/" + str(meta.get("path", route)).strip("/") + "/"
        route = "/" if route == "//" else route
        anchors = set()
        counts = collections.Counter()
        for segment in segments:
            if segment.kind.startswith("heading"):
                name = slug(segment.text)
                if name:
                    suffix = counts[name]
                    anchors.add(name if suffix == 0 else f"{name}-{suffix}")
                    counts[name] += 1
        anchors.update(re.findall(r"\bid=[\"']([^\"']+)[\"']", text))
        raw = {"path": path.relative_to(root).as_posix(), "text": text, "meta": meta,
               "route": route, "segments": segments, "links": links, "anchors": anchors}
        result[relative.as_posix()] = raw
        routes[route] = raw
        for alias in meta.get("aliases", []):
            routes["/" + alias.strip("/") + "/"] = raw
    return result, routes


def normalize_phrase(value):
    value = unicodedata.normalize("NFKC", value.casefold()).replace("&", " and ")
    return " ".join(re.findall(r"[a-z0-9]+", value))


def defined(text, acronym, expansions):
    """Require first occurrence to be adjacent to its parenthetic definition."""
    match = re.search(r"(?<![\w-])" + re.escape(acronym) + r"s?(?![\w-])", text)
    if not match:
        return False
    before, after = text[:match.start()].rstrip(), text[match.end():].lstrip()
    for expansion in expansions:
        phrase = normalize_phrase(expansion)
        if before.endswith("(") and after.startswith(")"):
            preceding = normalize_phrase(before[:-1])
            if re.search(r"(?:^| )" + re.escape(phrase) + r"s?$", preceding):
                return True
        parenthetical = re.match(r"\(([^)]+)\)", after)
        if parenthetical and normalize_phrase(parenthetical.group(1)) in {phrase, phrase + "s"}:
            return True
    return False


def current_bundling_claim(text):
    """Owner-confirmed no bundled Weston/Niri rule; only assertive present wording."""
    if re.search(r"\b(?:not|never|formerly|previously|historically|planned|would|could|optional|remote|external)\b", text, re.I):
        return False
    return bool(re.search(
        r"\b(?:Wawona|the app|Wawona (?:builds?|release))\s+(?:currently\s+)?(?:ships? with|bundles?|includes?|comes? with)\b[^.!?]{0,110}\b(?:Weston|Niri)\b"
        r"|\b(?:Weston|Niri)(?:\s+and\s+(?:Weston|Niri))?\s+(?:is|are)\s+(?:bundled|included|shipped)\s+(?:in|with)\s+Wawona\b",
        text, re.I))


def audience(path):
    return "contributor" if "/docs/contributor/" in path else "user" if "/docs/user/" in path else "public"


def sentences(text):
    # Protect common abbreviations and decimal/version separators; the result
    # is a heuristic rather than linguistic parsing.
    protected = re.sub(r"\b(?:e\.g\.|i\.e\.|etc\.|vs\.|Mr\.|Dr\.)", lambda m: m.group().replace(".", "\u2024"), text, flags=re.I)
    chunks = TERMINATOR.split(protected)
    return [s.replace("\u2024", ".").strip() for s in chunks if s.strip()]


def local_destination(link, page, inventory, routes, root):
    if link.startswith("//"):
        return None, None
    parsed = urlsplit(link)
    if parsed.scheme or parsed.netloc:
        if parsed.netloc.lower() != "wawona.io":
            return None, None
        path = parsed.path or "/"
    else:
        path = parsed.path
    anchor = unquote(parsed.fragment)
    if not path:
        return page, anchor
    if path.startswith("@/"):
        return inventory.get(unquote(path[2:])), anchor
    if path.endswith(".md"):
        rel = Path(page["path"]).relative_to("content").parent / unquote(path)
        return inventory.get(posixpath.normpath(rel.as_posix())), anchor
    if not path.startswith("/"):
        # Purely relative links/shortcodes can have Zola-specific behavior.
        return None, None
    normalized = "/" + path.strip("/") + "/"
    if normalized == "//":
        normalized = "/"
    if normalized in routes:
        return routes[normalized], anchor
    static = root / "static" / unquote(path).lstrip("/")
    if static.is_file():
        return None, None
    # Zola-generated feeds/search data or template routes are out of scope.
    if re.search(r"\.(?:xml|json|js|css|rss|atom)$", path):
        return None, None
    return False, anchor


def excerpt(text, limit=100):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def grade(page, policy, inventory, routes, root, built_anchors=None):
    path = page["path"]
    segments = page["segments"]
    findings = []
    def add(segment, rule, group, key, message, gate=True, excess=1):
        findings.append(Finding(path, segment.line, rule, group, key, message, excerpt(segment.text), gate, excess))

    profile = policy["audiences"][audience(path)]
    glossary = policy["acronyms"]
    seen = set()
    prev_heading = 1
    raw_paragraphs = []
    shipping_question = False
    block = []
    def flush():
        nonlocal block
        if block:
            raw_paragraphs.append(block)
            block = []
    for index, s in enumerate(segments):
        if s.kind in {"prose", "list"} and s.text:
            if s.kind == "list":
                flush()
                raw_paragraphs.append([s])
            else:
                block.append(s)
        else:
            flush()
        if s.kind.startswith("heading:"):
            level = int(s.kind.split(":")[1])
            if level == 1:
                add(s, "body-h1", "structure", "h1", "Zola renders the page title; use level-two headings in its body.")
            if level > prev_heading + 1:
                add(s, "heading-skip", "structure", f"{prev_heading}:{level}", "Heading level skips a parent; use a logical hierarchy.")
            prev_heading = level
        if not s.text:
            continue
        for m in PUNCT.finditer(s.text):
            key = "em-dash" if "\u2014" in m.group() else "en-dash"
            add(s, key, "punctuation", key, "Replace the dash with a period, comma, colon, parentheses, or a hyphen for a range.")
        for term in policy["banned_voice"]:
            for _ in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", s.text, re.I):
                add(s, "voice", "voice", term.casefold(), f"Repository voice rule: replace '{term}' with concrete wording.")
        for kind, patterns in policy["editorial_cues"].items():
            for term in patterns:
                if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", s.text, re.I):
                    add(s, "review-" + kind.replace("_", "-"), "review", term.casefold(), "Human review cue: check context, audience, date and evidence; this is not a factual or authorship verdict.", False)
        if s.kind == "question" and s.text:
            shipping_question = bool(re.search(r"\bwhat\b[^?]{0,50}\bcompositors?\b[^?]{0,30}\bship\b", s.text, re.I))
        context_blocker = False
        if shipping_question and s.kind in {"prose", "list"} and s.text:
            end = index + 1
            while end < len(segments) and segments[end].kind == "prose" and segments[end].text:
                end += 1
            answer = " ".join(x.text for x in segments[index:end])
            context_blocker = bool(re.search(r"\b(?:Weston|Niri)\b", answer, re.I)
                and re.search(r"\bWawona can run\b[^.!?]{0,120}\b(?:Weston|Niri)\b", answer, re.I)
                and not re.search(r"\b(?:remote|SSH|not|never|external|optional|guest|not bundled)\b", answer, re.I))
            shipping_question = False
        if context_blocker:
            add(s, "owner-fact-blocker", "fact-review", "faq-shipping-context",
                "The FAQ asks what compositors ship, then names Weston/Niri as an unqualified Wawona capability. Owner confirms neither is bundled; clarify the remote SSH/Wawona Bridge or actual native path.")
        elif current_bundling_claim(s.text):
            add(s, "owner-fact-blocker", "fact-review", "bundled-weston-niri", "Owner confirms Wawona does not ship Weston/Niri in the app. Distinguish remote SSH/Wawona Bridge and native clients where supported.")
        elif re.search(r"\b(?:Weston|Niri)\b", s.text, re.I) and re.search(r"\b(?:Wawona (?:can run|can host)|start from Machines|bundled|ships?)\b", s.text, re.I):
            add(s, "review-compositor-delivery", "review", "weston-niri", "Clarify where Weston/Niri runs and how it attaches. Owner confirms they are not bundled in Wawona; verify current remote/native path rather than assuming local availability.", False)
        if re.search(r"\b20\d{2}-\d{2}-\d{2}\b", s.text):
            add(s, "review-dated-claim", "review", "dated", "Dated material may be historical by design. Check the date and pinned source before judging current applicability.", False)
        for m in ACRONYM.finditer(s.text):
            acr = m.group(1)
            if acr in seen or acr in policy["exceptions"] or any(re.fullmatch(p, acr) for p in policy["exception_patterns"]):
                continue
            seen.add(acr)
            if acr not in glossary:
                add(s, "acronym-unclassified", "terminology", acr, f"Classify uppercase term '{acr}' in glossary with its expansion or document a precise name/identifier exception.")
                continue
            # For a heading first-use, defer to the first following substantive
            # block. For body, allow continuation lines of the same paragraph.
            start = index
            if not (s.kind.startswith("heading:") or s.kind == "question"):
                while start > 0 and segments[start - 1].kind == s.kind and s.kind == "prose":
                    start -= 1
            end = index + 1
            if s.kind.startswith("heading:") or s.kind == "question":
                while end < len(segments) and not segments[end].text:
                    end += 1
                if end < len(segments):
                    end += 1
                    while end < len(segments) and segments[end].kind == "prose":
                        end += 1
            else:
                while end < len(segments) and segments[end].kind == "prose" and s.kind == "prose":
                    end += 1
            if s.kind.startswith("heading:") or s.kind == "question":
                start = index + 1
            text = " ".join(x.text for x in segments[start:end])
            if not defined(text, acr, glossary[acr]):
                add(s, "acronym-first-use", "terminology", acr, f"Define '{acr}' on first use: {glossary[acr][0]} ({acr}).")
    flush()
    word_count = 0
    sentence_count = 0
    long_sentence = 0
    max_sentence = 0
    for paragraph in raw_paragraphs:
        text = " ".join(s.text for s in paragraph)
        words = len(WORD.findall(text))
        word_count += words
        if words > profile["paragraph_words"]:
            add(paragraph[0], "paragraph-long", "paragraph", "long", f"Paragraph/list item has {words} words; threshold {profile['paragraph_words']}. Split by topic or action.", excess=words - profile["paragraph_words"])
        for sentence in sentences(text):
            count = len(WORD.findall(sentence))
            if not count:
                continue
            sentence_count += 1
            max_sentence = max(max_sentence, count)
            if count > profile["sentence_words"]:
                long_sentence += 1
                # Map wrapped sentence start back to the physical line.
                line = paragraph[0]
                start = text.find(sentence)
                if start >= 0:
                    offset = 0
                    for candidate in paragraph:
                        if start < offset + len(candidate.text) + 1:
                            line = candidate
                            break
                        offset += len(candidate.text) + 1
                add(Segment(line.line, sentence, "prose"), "sentence-long", "sentence", "long", f"Sentence has {count} words; threshold {profile['sentence_words']}. Split or shorten without losing detail.", excess=count - profile["sentence_words"])
    for line, label, link in page["links"]:
        seg = Segment(line, f"{label} ({link})", "link")
        if GENERIC_LINK.fullmatch(label.strip()):
            add(seg, "link-text", "links", label.casefold(), "Use descriptive link text that identifies the destination.")
        target, anchor = local_destination(link, page, inventory, routes, root)
        if target is False or (link.startswith("@/") and target is None):
            add(seg, "local-link", "links", link, "Local target is not found in public page inventory or static files.")
        elif isinstance(target, dict) and anchor:
            actual = built_anchors.get(target["route"]) if built_anchors is not None else None
            if actual is not None and anchor not in actual:
                add(seg, "local-anchor", "links", link, "Anchor is absent from the generated Zola destination HTML.")
            elif actual is None and anchor not in target["anchors"]:
                add(seg, "review-anchor", "review", link, "Anchor not found by the Markdown slug heuristic; confirm against generated Zola HTML.", False)
    # A score is editorial lint hygiene, not human comprehension or factual truth.
    group_counts = collections.Counter(f.group for f in findings if f.gate)
    penalties = {g: min(int(cap), int(cost) * group_counts[g]) for g, (cap, cost) in policy["score_weights"].items()}
    generated = "AUTO-GENERATED" in page["text"] or "Generated from" in page["text"]
    rendered = page["meta"].get("render", True) and not page["meta"].get("draft", False)
    score_scope = "scored" if rendered and not generated and word_count else "generated catalog" if generated else "not rendered" if not rendered else "template/no Markdown prose"
    return {"path": path, "audience": audience(path), "rendered": rendered, "score_scope": score_scope, "title": page["meta"].get("title", ""),
            "generated": generated,
            "score": max(0, 100 - sum(penalties.values())) if score_scope == "scored" else None, "penalties": penalties,
            "metrics": {"prose_words": word_count, "sentences": sentence_count, "mean_sentence_words": round(word_count / sentence_count, 1) if sentence_count else None,
                        "max_sentence_words": max_sentence, "long_sentences": long_sentence},
            "findings": [asdict(f) for f in sorted(findings, key=lambda f: (f.line, f.rule, f.key))]}


def baseline(report):
    result = {}
    for page in report:
        counts = collections.Counter()
        excess = collections.defaultdict(list)
        for f in page["findings"]:
            if not f["gate"]:
                continue
            key = f["rule"] + "|" + f["key"]
            counts[key] += 1
            if f["rule"] in {"sentence-long", "paragraph-long"}:
                excess[key].append(f["excess"])
        result[page["path"]] = {"counts": dict(sorted(counts.items())),
                                "excess": {k: sorted(v, reverse=True) for k, v in sorted(excess.items())}}
    return {"schema": 1, "pages": result}


def regressions(previous, current):
    problems = []
    for path, row in current["pages"].items():
        old = previous["pages"].get(path, {"counts": {}, "excess": {}})
        for key, count in row["counts"].items():
            if count > old["counts"].get(key, 0):
                problems.append(f"{path}: {key}: {old['counts'].get(key, 0)} -> {count}")
        for key, values in row["excess"].items():
            before = old["excess"].get(key, [])
            for i, value in enumerate(values):
                if i < len(before) and value > before[i]:
                    problems.append(f"{path}: {key}: excess {before[i]} -> {value} words at severity rank {i + 1}")
    return problems


def report_markdown(report, sitemap_count=None):
    counts = collections.Counter(f["rule"] for page in report for f in page["findings"] if f["gate"])
    scores = [p["score"] for p in report if p["score"] is not None]
    rows = ["# Documentation quality baseline", "", "Machine editorial hygiene, not human comprehension, factual accuracy, or AI authorship. Scores range from 0 to 100. See the rubric and source links in [Documentation quality grader](doc-quality.md).", "",
            f"Markdown source inventory: **{len(report)}** pages ({sum(p['rendered'] for p in report)} render-enabled; {len(scores)} with scored prose). Mean machine score (scored pages only): **{sum(scores)/max(1,len(scores)):.1f}/100**. Objective findings across source pages: **{sum(counts.values())}**.",
            f"Built sitemap: **{sitemap_count}** URLs (includes generated routes where applicable)." if sitemap_count is not None else "Built sitemap not inspected in this run.", "",
            "| Rule | Findings |", "| --- | ---: |"]
    rows.extend(f"| {key} | {value} |" for key, value in counts.most_common())
    docs = [p for p in report if p["path"].startswith("content/docs/") and p["score"] is not None]
    if docs:
        rows.extend(["", f"Docs-only scored pages: **{len(docs)}**, mean **{sum(p['score'] for p in docs)/len(docs):.1f}/100**. "
                     f"Objective findings: **{sum(f['gate'] for p in docs for f in p['findings'])}**."])
        for kind in ("user", "contributor"):
            subset = [p for p in docs if p["audience"] == kind]
            if subset:
                rows.append(f"- {kind.capitalize()} docs: {len(subset)} scored pages, {sum(p['score'] for p in subset)/len(subset):.1f}/100.")

    rows.extend(["", "## Every Markdown source page", "", "| Page | Audience | Score / scope | Prose words | Objective | Review cues |", "| --- | --- | --- | ---: | ---: | ---: |"])
    for page in sorted(report, key=lambda p: (p["score"] is None, p["score"] or 0, -sum(f["gate"] for f in p["findings"]), p["path"])):
        objective = sum(f["gate"] for f in page["findings"])
        review = len(page["findings"]) - objective
        rows.append(f"| [{page['path']}](../{page['path']}) | {page['audience']} | {page['score'] if page['score'] is not None else page['score_scope']} | {page['metrics']['prose_words']} | {objective} | {review} |")
    rows.extend(["", "## Priority findings", "", "Lowest machine scores first; path and physical line identify the copy. Run the grader for the complete list (including advisory cues).", ""])
    for page in sorted(report, key=lambda p: (p["score"] is None, p["score"] or 0, -sum(f["gate"] for f in p["findings"]), p["path"]))[:10]:
        rows.append(f"### {page['path']}")
        for f in [f for f in page["findings"] if f["gate"]][:8]:
            rows.append(f"- Line {f['line']}: {f['rule']}. {f['message']}")
        rows.append("")
    return "\n".join(rows).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", type=Path, help="write every page and path:line diagnostic as JSON")
    parser.add_argument("--markdown", type=Path, help="write ranked page scores and priority findings")
    parser.add_argument("--write-baseline", action="store_true", help="record current objective counts for an intentional baseline decrease")
    parser.add_argument("--check-baseline", action="store_true", help="verify tracked baseline matches actual current counts")
    parser.add_argument("--against", type=Path, help="fail when current objective violations exceed a reviewed baseline")
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--built-dir", type=Path, help="inspect exact output anchor IDs and sitemap after Zola build")
    args = parser.parse_args()
    root = args.root.resolve()
    policy = json.loads((root / "docs/doc-quality-policy.json").read_text())
    inventory, routes = pages(root)
    built_anchors = None
    sitemap_count = None
    if args.built_dir:
        class Anchors(HTMLParser):
            def __init__(self, text):
                super().__init__()
                self.ids = set()
                self.feed(text)
            def handle_starttag(self, tag, attrs):
                value = dict(attrs).get("id")
                if value:
                    self.ids.add(value)
        built_anchors = {}
        for route in routes:
            built = args.built_dir / route.strip("/") / "index.html"
            if built.is_file():
                built_anchors[route] = Anchors(built.read_text()).ids
        sitemap = args.built_dir / "sitemap.xml"
        if sitemap.is_file():
            sitemap_count = len(ET.parse(sitemap).getroot().findall(".//{*}loc"))
    report = [grade(page, policy, inventory, routes, root, built_anchors) for page in inventory.values()]
    current = baseline(report)
    tracked = root / "docs/doc-quality-baseline.json"
    if args.json:
        args.json.write_text(json.dumps({"schema": 1, "pages": report}, indent=2, ensure_ascii=False) + "\n")
    if args.markdown:
        args.markdown.write_text(report_markdown(report, sitemap_count))
    if args.write_baseline:
        tracked.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n")
    problems = []
    if args.check_baseline and json.loads(tracked.read_text()) != current:
        problems.append("Tracked baseline does not match current objective findings. Run --write-baseline after fixing or reviewing changes; CI still compares against the base branch.")
    if args.against:
        problems.extend(regressions(json.loads(args.against.read_text()), current))
    if not args.quiet:
        for page in sorted(report, key=lambda p: (p["score"] is None, p["score"] or 0, -sum(f["gate"] for f in p["findings"]), p["path"])):
            print(f"{str(page['score']) + '/100' if page['score'] is not None else page['score_scope']} {page['path']} ({page['audience']})")
            for f in page["findings"]:
                print(f"  {f['path']}:{f['line']}: {f['rule']}{'' if f['gate'] else ' [review]'}: {f['message']} | {f['excerpt']}")
    print(f"{len(report)} pages; mean machine score {sum(p['score'] for p in report if p['score'] is not None) / max(1, sum(p['score'] is not None for p in report)):.1f}/100; "
          f"{sum(f['gate'] for p in report for f in p['findings'])} objective findings; {sum(not f['gate'] for p in report for f in p['findings'])} review cues")
    for message in problems:
        print("REGRESSION:", message, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
