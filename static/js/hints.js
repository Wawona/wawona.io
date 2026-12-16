(function () {
    var PAD = 8;
    var GAP = 6;
    var probe = null;
    var active = null;

    function viewport() {
        var vv = window.visualViewport;
        if (vv) {
            return { w: vv.width, h: vv.height, ox: vv.offsetLeft, oy: vv.offsetTop };
        }
        return { w: window.innerWidth, h: window.innerHeight, ox: 0, oy: 0 };
    }

    function measure(text, wrap) {
        if (!probe) {
            probe = document.createElement("span");
            probe.setAttribute("aria-hidden", "true");
            probe.style.cssText =
                "position:fixed;left:-9999px;top:0;visibility:hidden;pointer-events:none;" +
                "font-size:0.75rem;font-weight:600;line-height:1.25;padding:0.25rem 0.6rem;" +
                "border:1px solid;box-sizing:border-box;border-radius:6px";
            document.body.appendChild(probe);
        }
        var vp = viewport();
        var maxW = Math.max(40, vp.w - PAD * 2);
        if (wrap) {
            probe.style.whiteSpace = "normal";
            probe.style.width = Math.min(352, maxW) + "px";
            probe.style.maxWidth = maxW + "px";
        } else {
            probe.style.whiteSpace = "nowrap";
            probe.style.width = "auto";
            probe.style.maxWidth = maxW + "px";
        }
        probe.textContent = text;
        return {
            w: Math.min(probe.offsetWidth, maxW),
            h: probe.offsetHeight
        };
    }

    function place(el) {
        var text = el.getAttribute("data-hint");
        if (!text) return;
        var host = el.getBoundingClientRect();
        var wrap = el.hasAttribute("data-hint-wrap");
        var vp = viewport();
        var vw = vp.w;
        var vh = vp.h;
        var size = measure(text, wrap);
        if (!wrap && size.w >= vw - PAD * 2) {
            wrap = true;
            size = measure(text, true);
            el.classList.add("hint-wrap");
        } else if (!el.hasAttribute("data-hint-wrap")) {
            el.classList.remove("hint-wrap");
        }

        /* Prefer below the control; flip above when needed; always clamp. */
        var below = host.bottom + GAP;
        var above = host.top - size.h - GAP;
        var top;
        if (below + size.h <= vh - PAD) {
            top = below;
            el.classList.remove("hint-above");
        } else if (above >= PAD) {
            top = above;
            el.classList.add("hint-above");
        } else {
            top = Math.min(Math.max(PAD, below), Math.max(PAD, vh - PAD - size.h));
            el.classList.toggle("hint-above", top + size.h / 2 < host.top + host.height / 2);
        }

        var left = host.left + host.width / 2 - size.w / 2;
        left = Math.min(Math.max(PAD, left), Math.max(PAD, vw - PAD - size.w));

        /* Fixed coords are viewport-relative; add visualViewport offset when present. */
        el.style.setProperty("--hint-x", left + vp.ox + "px");
        el.style.setProperty("--hint-y", top + vp.oy + "px");
        el.style.setProperty("--hint-max-w", Math.max(40, vw - PAD * 2) + "px");
        active = el;
    }

    function clear(el) {
        if (!el) return;
        el.style.removeProperty("--hint-x");
        el.style.removeProperty("--hint-y");
        el.style.removeProperty("--hint-max-w");
        el.style.removeProperty("--hint-dx");
        el.classList.remove("hint-above");
        if (!el.hasAttribute("data-hint-wrap")) el.classList.remove("hint-wrap");
        if (active === el) active = null;
    }

    function hostOf(node) {
        return node && node.closest ? node.closest("[data-hint]") : null;
    }

    function replaceActive() {
        if (active) place(active);
    }

    document.addEventListener("pointerover", function (event) {
        var next = hostOf(event.target);
        var prev = hostOf(event.relatedTarget);
        if (next && next !== prev) place(next);
    });

    document.addEventListener("pointerout", function (event) {
        var prev = hostOf(event.target);
        var next = hostOf(event.relatedTarget);
        if (prev && prev !== next) clear(prev);
    });

    document.addEventListener("focusin", function (event) {
        var el = hostOf(event.target);
        if (el) place(el);
    });

    document.addEventListener("focusout", function (event) {
        var el = hostOf(event.target);
        if (el) clear(el);
    });

    window.addEventListener("resize", replaceActive);
    window.addEventListener("scroll", replaceActive, true);
    if (window.visualViewport) {
        window.visualViewport.addEventListener("resize", replaceActive);
        window.visualViewport.addEventListener("scroll", replaceActive);
    }
})();
