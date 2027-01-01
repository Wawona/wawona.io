window.initTOC = () => {
  window._tocCleanup?.();
  window._tocCleanup = null;
  window.selectTOCHeading = null;

  const links = [...document.querySelectorAll(".toc a[href^='#']")];
  const headings = new Map();
  for (const link of links) {
    const row = link.closest("li");
    row?.classList.remove("selected", "parent");
    link.removeAttribute("aria-current");
    let id;
    try { id = decodeURIComponent(link.hash.slice(1)); }
    catch { continue; }
    const heading = document.getElementById(id);
    if (!heading || !row) continue;
    if (!headings.has(id)) headings.set(id, { heading, links: [] });
    headings.get(id).links.push(link);
  }
  const entries = [...headings.values()];
  if (!entries.length) return;

  let active = null, explicit = null, frame = 0;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  function ensureVisible(link) {
    if (!finePointer || !link.getClientRects().length) return;
    const toc = link.closest(".toc");
    const rail = link.closest(".post-reader-toc") ||
      (toc?.closest(".docs-toc-rail") ? toc : null);
    if (!rail || !["auto", "scroll"].includes(getComputedStyle(rail).overflowY)) return;
    const r = rail.getBoundingClientRect(), l = link.getBoundingClientRect();
    if (l.top < r.top) rail.scrollTop -= r.top - l.top + 8;
    else if (l.bottom > r.bottom) rail.scrollTop += l.bottom - r.bottom + 8;
  }

  function select(entry) {
    if (active === entry) return;
    for (const link of active?.links || []) {
      link.closest("li").classList.remove("selected");
      link.removeAttribute("aria-current");
    }
    active = entry;
    for (const link of active.links) {
      link.closest("li").classList.add("selected");
      link.setAttribute("aria-current", "location");
      ensureVisible(link);
    }
  }

  // The sticky chrome defines the reading line. Only the last heading above
  // that line is current, even if two sections share the visible viewport.
  function update() {
    frame = 0;
    if (explicit && (Math.abs(window.scrollY - explicit.y) <= 1 || performance.now() < explicit.until)) {
      explicit.y = window.scrollY;
      select(explicit.entry);
      return;
    }
    explicit = null;
    const line = (document.querySelector(".site-top")?.getBoundingClientRect().bottom || 0) + 16;
    let lo = 0, hi = entries.length;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (entries[mid].heading.getBoundingClientRect().top <= line) lo = mid + 1;
      else hi = mid;
    }
    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    select(entries[maxScroll > 1 && window.scrollY >= maxScroll - 1
      ? entries.length - 1 : Math.max(0, lo - 1)]);
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(update);
  }

  // Hash navigation may clamp near the end of a short article. Honor the
  // requested heading until the document moves again instead of guessing
  // which adjacent section happened to intersect.
  window.selectTOCHeading = id => {
    const entry = headings.get(id);
    if (!entry) return;
    explicit = { entry, y: window.scrollY, until: performance.now() + 500 };
    select(entry);
  };
  function interruptAnchor(event) {
    if (event.type === "keydown" && !["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "].includes(event.key)) return;
    explicit = null;
  }
  window.addEventListener("wheel", interruptAnchor, { passive: true });
  window.addEventListener("touchmove", interruptAnchor, { passive: true });
  window.addEventListener("keydown", interruptAnchor);
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  window._tocCleanup = () => {
    window.removeEventListener("wheel", interruptAnchor);
    window.removeEventListener("touchmove", interruptAnchor);
    window.removeEventListener("keydown", interruptAnchor);
    window.removeEventListener("scroll", schedule);
    window.removeEventListener("resize", schedule);
    if (frame) cancelAnimationFrame(frame);
  };
  update();
};

document.addEventListener("DOMContentLoaded", window.initTOC);
