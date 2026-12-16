+++
title = "FAQ"
description = "Answers about host Wayland, ExactUI, wawona-bridge, downloads, platforms, and getting started."
render = true
sort_by = "none"
template = "faq_section.html"
+++

<style>
/* Dense FAQ rows with a real gap between cards so radii and borders stay intact. */
.faq-content {
    width: min(100%, 52rem);
    max-width: 52rem;
    box-sizing: border-box;
}
.faq-content details {
    margin: 0 0 0.55rem;
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
    border: 1px solid var(--border-color, var(--border, #8f969f));
    border-radius: var(--r-2, 10px);
    background: var(--bg-1, var(--bg, #f5f9fe));
    overflow: visible;
    scroll-margin-top: var(--site-chrome-offset, 5.5rem);
}
.faq-content details:last-of-type,
.faq-content details:has(+ h3) {
    margin-bottom: 0;
}
.faq-content details:hover:not([open]),
.faq-content details[open] {
    border-color: var(--primary-color, var(--link, #306fb1));
    box-shadow: none;
}
.faq-content details summary {
    position: relative;
    padding: 0.55rem 2.75rem 0.55rem 0.7rem;
    font-weight: 600;
    font-size: 0.92rem;
    font-family: var(--header-font, inherit);
    color: var(--text-0, var(--fg, #1c252f));
    cursor: pointer;
    list-style: none;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    user-select: none;
    -webkit-user-select: none;
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
    background: none;
    line-height: 1.35;
    border-radius: var(--r-2, 10px);
}
.faq-content details[open] summary {
    border-radius: var(--r-2, 10px) var(--r-2, 10px) 0 0;
    color: var(--text-0, var(--fg, #1c252f)) !important;
}
.faq-content details summary:hover,
.faq-content details summary:focus-visible {
    background-color: var(--bg-2, var(--bg-elevated, #d2d7dd)) !important;
    color: var(--text-0, var(--fg, #1c252f)) !important;
}
.faq-content details summary::-webkit-details-marker {
    display: none;
}
.faq-content details summary::before {
    content: "▶";
    font-size: 0.55rem;
    color: var(--text-2, var(--fg-muted, #525b64));
    transition: transform 0.15s ease;
    flex-shrink: 0;
}
.faq-content details[open] summary::before {
    transform: rotate(90deg);
    color: var(--primary-color, var(--link, #306fb1));
}
.faq-content .faq-share {
    /* Pin to the card's right edge, not the end of the question text. */
    --faq-share-ok: #43a047;
    --faq-share-ok-bg: color-mix(in srgb, #43a047 14%, var(--bg-1, var(--bg, #f5f9fe)));
    --faq-share-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
    --faq-share-ease: cubic-bezier(0.22, 1, 0.36, 1);
    position: absolute;
    right: 0.4rem;
    top: 50%;
    transform: translateY(-50%);
    margin-left: 0;
    background: var(--bg-2, var(--bg-elevated, #d2d7dd));
    border: 1px solid var(--border-color, var(--border, #8f969f));
    border-radius: var(--r-2, 10px);
    padding: 0.2rem 0.45rem;
    font-size: 0.68rem;
    line-height: 1;
    color: var(--text-2, var(--fg-muted, #525b64));
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
    opacity: 0;
    z-index: 2;
    pointer-events: auto;
    flex-shrink: 0;
    overflow: hidden;
    -webkit-tap-highlight-color: transparent;
    touch-action: manipulation;
    transition:
        color 0.38s var(--faq-share-ease),
        border-color 0.38s var(--faq-share-ease),
        background-color 0.38s var(--faq-share-ease),
        opacity 0.2s ease,
        transform 0.42s var(--faq-share-spring),
        box-shadow 0.38s var(--faq-share-ease);
}
.faq-content .faq-block {
    position: relative;
}
.faq-content .faq-block > .faq-share {
    position: absolute;
    top: 0.3rem;
    right: 0.4rem;
    transform: none;
}
.faq-content details summary:hover .faq-share,
.faq-content .faq-block:hover > .faq-share {
    opacity: 1;
}
@media (hover: none) {
    .faq-content .faq-share,
    .faq-content .faq-block > .faq-share {
        opacity: 1;
    }
}
.faq-content .faq-share:hover,
.faq-content .faq-share:focus-visible {
    background: var(--bg-1, var(--bg, #f5f9fe));
    border-color: var(--primary-color, var(--link, #ef5350));
    color: var(--primary-color, var(--link, #ef5350)) !important;
}
.faq-content .faq-share-icon {
    position: relative;
    width: 11px;
    height: 11px;
    flex: 0 0 11px;
    display: block;
}
.faq-content .faq-share-icon svg {
    position: absolute;
    inset: 0;
    width: 11px;
    height: 11px;
    overflow: visible;
}
.faq-content .faq-share-chain {
    opacity: 1;
    transform: scale(1) rotate(0deg);
    transform-origin: 50% 50%;
    transition:
        opacity 0.22s ease,
        transform 0.34s var(--faq-share-spring);
}
.faq-content .faq-share-check {
    opacity: 0;
    transform: scale(0.4);
    transform-origin: 50% 50%;
    transition:
        opacity 0.2s ease 0.06s,
        transform 0.42s var(--faq-share-spring) 0.05s;
}
.faq-content .faq-share-check-path {
    /* Dash length set in JS from getTotalLength() so every engine agrees. */
    transition: stroke-dashoffset 0.45s var(--faq-share-ease) 0.1s;
}
.faq-content .faq-share-labels {
    position: relative;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    align-items: center;
    justify-items: start;
    width: var(--faq-share-label-w, auto);
    overflow: hidden;
    transition: width 0.48s var(--faq-share-spring);
}
.faq-content .faq-share-label {
    grid-area: 1 / 1;
    white-space: nowrap;
    font-weight: 600;
    letter-spacing: 0.01em;
    transition:
        opacity 0.28s var(--faq-share-ease),
        transform 0.4s var(--faq-share-spring),
        color 0.35s var(--faq-share-ease);
}
.faq-content .faq-share-label-idle {
    opacity: 1;
    transform: translateY(0);
}
.faq-content .faq-share-label-done {
    opacity: 0;
    transform: translateY(0.42em);
    pointer-events: none;
}
.faq-content .faq-share.copied,
.faq-content .faq-share.copied:hover,
.faq-content .faq-share.copied:focus-visible {
    color: var(--faq-share-ok) !important;
    border-color: var(--faq-share-ok);
    background: var(--faq-share-ok-bg);
    box-shadow: 0 0 0 1px color-mix(in srgb, var(--faq-share-ok) 28%, transparent);
}
.faq-content details summary .faq-share.copied {
    transform: translateY(-50%) scale(1.045);
}
.faq-content .faq-block > .faq-share.copied {
    transform: scale(1.045);
}
.faq-content .faq-share.copied .faq-share-chain {
    opacity: 0;
    transform: scale(0.32) rotate(-30deg);
}
.faq-content .faq-share.copied .faq-share-check {
    opacity: 1;
    transform: scale(1);
}
/* stroke-dashoffset:0 is applied inline in setFaqShareCopied (beats pathLength quirks). */
.faq-content .faq-share.copied .faq-share-label-idle {
    opacity: 0;
    transform: translateY(-0.42em);
}
.faq-content .faq-share.copied .faq-share-label-done {
    opacity: 1;
    transform: translateY(0);
}
@supports not (background: color-mix(in srgb, red 10%, white)) {
    .faq-content .faq-share {
        --faq-share-ok-bg: var(--bg-1, var(--bg, #f5f9fe));
    }
    .faq-content .faq-share.copied,
    .faq-content .faq-share.copied:hover,
    .faq-content .faq-share.copied:focus-visible {
        box-shadow: none;
    }
}
@media (prefers-reduced-motion: reduce) {
    .faq-content .faq-share,
    .faq-content .faq-share-chain,
    .faq-content .faq-share-check,
    .faq-content .faq-share-check-path,
    .faq-content .faq-share-labels,
    .faq-content .faq-share-label {
        transition: none !important;
    }
    .faq-content .faq-share.copied .faq-share-check-path {
        stroke-dashoffset: 0;
    }
}
.faq-content details .faq-answer {
    padding: 0.45rem 0.75rem 0.65rem;
    border-top: 1px solid var(--border-color, var(--border, #8f969f));
    margin: 0;
    font-size: 0.88rem;
    line-height: 1.45;
    max-width: 100%;
    overflow-x: auto;
    box-sizing: border-box;
}
.faq-content details .faq-answer p {
    margin: 0.35rem 0;
}
.faq-content details .faq-answer p:first-child {
    margin-top: 0;
}
.faq-content details .faq-answer table {
    width: 100%;
    margin: 0.45rem 0;
    font-size: 0.8rem;
}
.faq-content details .faq-answer table th {
    text-align: left;
    font-size: 0.8rem;
    background: var(--bg-2, var(--bg-elevated, #d2d7dd));
}
.faq-category {
    font-size: 0.72rem;
    font-weight: 700;
    color: var(--text-1, var(--fg-muted, #525b64));
    margin: 1.1rem 0 0.45rem;
    font-family: var(--header-font, inherit);
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.faq-category:first-of-type {
    margin-top: 0.35rem;
}
/* .faq-intro uses shared page-lede rhythm from custom.css. */
.faq-intro {
    font-size: var(--page-lede-size, 1.05rem);
    color: var(--text-1, var(--fg-muted, #525b64));
    line-height: var(--page-lede-line, 1.55);
    margin: 0 0 var(--page-lede-gap, 1.35rem);
    max-width: 42rem;
}
</style>

<p class="faq-intro">Wawona is a pure Rust Wayland compositor for foreign hosts. ExactUI launches apps. Guests attach over <code>wawona-bridge</code>. Questions below are grouped by who, what, when, where, why, and how.</p>

<h3 class="faq-category">Who</h3>

<details id="who-founded">
<summary>
    Who founded the Wawona Organization?
    <button type="button" class="faq-share" data-faq-id="who-founded" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

[Alex Spaulding](https://aspauldingcode.com) founded the Wawona Organization. You can also find him on GitHub as [aspauldingcode](https://github.com/aspauldingcode), and Settings → About in the app lists the same name.

</div>
</details>

<h3 class="faq-category">What</h3>

<details id="what-is-a-machine">
<summary>
    What is a Machine?
    <button type="button" class="faq-share" data-faq-id="what-is-a-machine" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

A Machine is a saved link to a Linux guest or remote. Start opens the bridge, Stop ends the session, and Focus brings the windows back. Guests stay outside Wawona (Apple Container, UTM, Colima, SSH). See [Machines](/docs/machines/).

</div>
</details>
<details id="swinging-bridge">
<summary>
    What is Wawona Swinging Bridge?
    <button type="button" class="faq-share" data-faq-id="swinging-bridge" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Wawona Swinging Bridge is coming soon. It will turn apps on your Mac or Android device into windows that Wawona can show, and it can send those windows to a Linux desktop when you want that. It is not a desktop or lock-screen replacement. Store-friendly and privileged versions are both planned; on iPhone and iPad it will only ship outside the App Store. See [Wawona Swinging Bridge](/docs/swinging-bridge/).

</div>
</details>
<details id="ios-supported-versions">
<summary>
    Which iPhone and iPad versions can run Wawona?
    <button type="button" class="faq-share" data-faq-id="ios-supported-versions" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Wawona's iPhone and iPad products start at iOS **13.0**, so iOS 11 and 12 are
not supported. Every artifact compiles with the latest iPhoneOS SDK. The App
Store IPA and the Sileo `.deb` keep a Mach-O floor of **13.0**, while the
TrollStore `.tipa` uses floor **14.0**.

| iOS version | Mode A normal IPA | TrollStore `.tipa` | Sileo jailbroken `.deb` |
|---:|---|---|---|
| 13 | iOS 13+ binary | Not available | iOS 13+ binary |
| 14-16 | iOS 13+ binary | iOS 14+ binary | iOS 13+ binary |
| 17 | iOS 13+ binary | 17.0 only | iOS 13+ binary where jailbroken |
| 18 | iOS 13+ binary | Not a permanent-signing target | iOS 13+ binary where jailbroken |
| 26 | iOS 13+ binary | TrollStore Lite lab only on jailbroken iOS | iOS 13+ binary where jailbroken |

“Available where jailbroken” does not promise a jailbreak for every device
or point release. See [Mode A and Mode B](/docs/mode-a-b/) for the full
channel matrix.

</div>
</details>
<details id="platforms-gates">
<summary>
    What platforms are available, planned, blocked, or forbidden?
    <button type="button" class="faq-share" data-faq-id="platforms-gates" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Wawona targets Mac, iPhone, iPad, Apple TV, Apple Watch, Vision Pro, Android, and Linux. Each feature is marked available, planned, blocked by the OS, or forbidden by product policy, rather than a vague "unsupported."

Wawona's job is host Wayland plus ExactUI. Guests are external (Apple Container, UTM, Colima, or SSH) over [`wawona-bridge`](/docs/user/machines/). Classic Desktop Replacement on the special Mac desktop-host build when SIP is fully off remains a separate Mode B path. Lock-screen / Home replacement work stays planned. Jailbroken iOS packages live on [repo.wawona.io](https://repo.wawona.io/). TrollStore `.tipa` sideload is on [Download](/download/). See [Platforms](/docs/user/platforms/), [Graphics](/docs/user/graphics/), and [Desktop and LockScreen](/docs/user/desktop/).

</div>
</details>
<details id="what-is-iland">
<summary>
    What is iland?
    <button type="button" class="faq-share" data-faq-id="what-is-iland" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

iland is Wawona's userspace display stack ([iLand](https://github.com/Wawona/iLand)). It lets desktop environments and apps talk as if a normal Linux display device were present, while Wawona draws into a Metal or Android surface and never opens a real `/dev/dri` node. In the normal store-safe path, that picture appears inside a Wawona window. Classic Desktop Replacement is a separate Mac path that can take over the whole screen. It is not [Wawona Swinging Bridge](/docs/swinging-bridge/). See [iland](/docs/iland/).

</div>
</details>
<details id="weston-and-niri">
<summary>
    What compositors ship?
    <button type="button" class="faq-share" data-faq-id="weston-and-niri" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Wawona can run Weston and Niri as real desktop environments you start from Machines. You can choose how they attach to the display, instead of being stuck on a single nested-only path.

</div>
</details>
<details id="protocol-support">
<summary>
    What Wayland protocols are supported?
    <button type="button" class="faq-share" data-faq-id="protocol-support" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

The live matrix is on [Protocol Support](/docs/protocols/). The set of advertised protocols depends on whether you are on a store-safe build or the desktop-host build, and each protocol's status (Functional, Partial, or Stub) is reviewed by hand rather than guessed by CI.

</div>
</details>

<h3 class="faq-category">When</h3>

<details id="when-desktop">
<summary>
    When will Desktop and LockScreen ship?
    <button type="button" class="faq-share" data-faq-id="when-desktop" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Classic Take Over already works on the special Mac desktop-host build. There is no public date yet for the Mac lock-screen greeter or for Android Home and LockScreen replacement. On iPhone and iPad, those features will ship only through [repo.wawona.io](https://repo.wawona.io), not inside the App Store app. See [Desktop and LockScreen](/docs/desktop/), and see the How section below for the engage steps.

</div>
</details>
<details id="vms-containers">
<summary>
    Does Wawona run VMs or containers itself?
    <button type="button" class="faq-share" data-faq-id="vms-containers" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

No. Wawona shows Linux windows from guests you already run (Apple Container, UTM, Colima, or a remote host). It does not ship its own VM, container, or package runtime. See [Machines](/docs/machines/).

</div>
</details>
<details id="when-releases">
<summary>
    When do pre-built and store beta builds come out?
    <button type="button" class="faq-share" data-faq-id="when-releases" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

GitHub Release assets publish on each `v*` tag using calendar versioning, such as `v26.8.12`. TestFlight and Play internal builds ship on every green push to `master`. Play Closed Alpha is the interim external channel until Open testing is available. Older 0.x marketing versions are retired. You can find beta invite links on the [Wawona Discord](https://discord.gg/wHVSV52uw5), and the download links themselves are under Where below.

</div>
</details>

<h3 class="faq-category">Where</h3>

<details id="pre-built-binaries">
<summary>
    Where can I get pre-built binaries?
    <button type="button" class="faq-share" data-faq-id="pre-built-binaries" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Start at [Download](/download/) for GitHub assets on each release tag. Store betas for TestFlight and Play come from green `master` builds, and Discord carries Closed Alpha or Open testing links when those tracks are live. Mac is not limited by Mac App Store feature rules. Developers can read the filename scheme in [Prebuilt binary naming](/docs/prebuilt-naming/).

</div>
</details>
<details id="local-shell">
<summary>
    Where can I use a local shell?
    <button type="button" class="faq-share" data-faq-id="local-shell" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

A bundled on-device shell is **not** the Machines north star. Machines launch external guests over `wawona-bridge`. See [Shell](/docs/user/shell/) and [Machines](/docs/user/machines/).

</div>
</details>
<details id="where-packages">
<summary>
    Where do I search for packages?
    <button type="button" class="faq-share" data-faq-id="where-packages" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

[repo.wawona.io/search](https://repo.wawona.io/search/) lists packages for jailbroken iOS, including Mode B Wawona, tweaks, and native Wayland clients. Add the source in your jailbreak package manager. Installation steps are in [Packages](/docs/packages/).

</div>
</details>
<details id="where-donate">
<summary>
    Where can I donate?
    <button type="button" class="faq-share" data-faq-id="where-donate" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

You can donate from [Donate](/donate/) on this site through GitHub Sponsors (one-time or monthly) or [Ko-fi](https://ko-fi.com/aspauldingcode). The Sponsor button on [github.com/Wawona](https://github.com/Wawona) uses the same links.

</div>
</details>
<details id="intel-macs">
<summary>
    Where can I build from source?
    <button type="button" class="faq-share" data-faq-id="intel-macs" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Build from source on Apple Silicon Macs, and build Linux artifacts on Linux hosts. Intel Mac (`x86_64-darwin`) builds are no longer supported. See [Compilation](/docs/compilation/).

</div>
</details>

<h3 class="faq-category">Why</h3>

<details id="why-choose-wawona">
<summary>
    Why choose Wawona?
    <button type="button" class="faq-share" data-faq-id="why-choose-wawona" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Wawona's goal is to run familiar desktop software on the devices you already have, as native windows rather than a video stream of another computer. It works on Mac, Linux, Android, iPhone, and iPad, and it can host full desktop sessions such as Weston or Niri. The display path uses [iland](/docs/iland/) in userspace, and the App Store and Play builds stay within store rules. See [Getting Started](/docs/getting-started/) and [Architecture](/docs/architecture/).

</div>
</details>
<details id="why-macos">
<summary>
    Why macOS?
    <button type="button" class="faq-share" data-faq-id="why-macos" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Mac is a first-class target, and the Mac app is not limited by Mac App Store rules. The normal build draws inside a regular window with SIP left on. Optional Desktop Replacement ships only in a separate desktop-host build. Phone and tablet builds stay store-strict, but that strictness does not carry over to Mac. See [Getting Started](/docs/getting-started/) and [Desktop and LockScreen](/docs/desktop/).

</div>
</details>
<details id="why-donate">
<summary>
    Why donate?
    <button type="button" class="faq-share" data-faq-id="why-donate" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Alex Spaulding maintains Wawona as open source under the MIT license. Donations through GitHub Sponsors or Ko-fi on [Donate](/donate/) help keep development moving. Giving is optional, and the app and source stay available either way.

</div>
</details>
<details id="why-nix">
<summary>
    How do I build from source?
    <button type="button" class="faq-share" data-faq-id="why-nix" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Use `cargo xtask` and Exact. See [Compilation](/docs/contributor/compilation/).

</div>
</details>

<h3 class="faq-category">How</h3>

<details id="desktop-replacement">
<summary>
    How does Desktop Replacement work?
    <button type="button" class="faq-share" data-faq-id="desktop-replacement" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

On the Mac desktop-host build, open Settings → Desktop, turn on **Enable Desktop Replacement**, restart if asked, then choose **Replace now**. SIP must be fully disabled with `csrutil disable` in Recovery first. Classic Take Over unloads WindowServer and presents a fullscreen Metal session through iland, without drawing Aqua and without opening a real `/dev/dri` device. Logout or Ctrl+Option+Backspace returns you to normal macOS. The lock-screen greeter and Android Home or LockScreen replacement are still planned. On iPhone and iPad this path ships only as a jailbreak tweak from [repo.wawona.io](https://repo.wawona.io), never inside the App Store app. It is not available on Linux, and it is not the same product as [Wawona Swinging Bridge](/docs/swinging-bridge/). See [Desktop and LockScreen](/docs/desktop/) and [iland](/docs/iland/).

</div>
</details>
<details id="fedora-waypipe">
<summary>
    How do I connect Wawona to a Fedora guest?
    <button type="button" class="faq-share" data-faq-id="fedora-waypipe" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Run Fedora in an external runtime you already use (Apple Container, UTM, Colima, virt-manager, or a remote host). Product transport is **`wawona-bridge`**, not waypipe-rs. Install the Wawona guest agent for that OS so Wayland clients can attach.

If the guest is bridged, use `hostname -I` (or `ip -4 addr`) as **Host** with port **22**. If the hypervisor uses NAT, forward a host port such as `2222` to guest 22, then set Host to `127.0.0.1` and Port to `2222`.

In Wawona, open Machines → **Add** (or **Edit**), create a remote profile, and fill **Host**, **User**, **Port**, auth, and the remote Wayland command (for example `weston-simple-shm`). Save, then Start. Machine Settings is for display, graphics, and input overrides, not the SSH address. If the surface never appears, enable **Disable GPU** on that machine.

See [Machines](/docs/user/machines/) and the [waypipe note](/docs/user/waypipe/) (not required).

</div>
</details>
<details id="report-a-bug">
<summary>
    How do I report a bug?
    <button type="button" class="faq-share" data-faq-id="report-a-bug" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

On Apple, Android, and Linux, open Settings → About → Report a Bug on GitHub. That copies recent Wawona logs and opens a GitHub bug form with your platform, version, and host OS already filled in. If you installed from TestFlight, crashes still go to App Store Connect; for hangs, send Beta Feedback from the TestFlight app and also file Report a Bug on GitHub with the TestFlight (Beta) install channel. Sideloaded IPAs do not get TestFlight crash mail, so the copied logs are the report. Full steps are in [Report a bug](/docs/reporting-bugs/), and you can also ask in the [Wawona Discord](https://discord.gg/wHVSV52uw5).

</div>
</details>
<details id="port-linux-software">
<summary>
    How do I port Linux software?
    <button type="button" class="faq-share" data-faq-id="port-linux-software" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Guests run real Linux Wayland apps and attach over the Wawona bridge. Optional jailbreak software ships from [repo.wawona.io](https://repo.wawona.io/). See [Architecture](/docs/contributor/architecture/).

</div>
</details>
<details id="contribute-protocols">
<summary>
    How do I contribute protocol implementations?
    <button type="button" class="faq-share" data-faq-id="contribute-protocols" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Start from the live registry and the `PROTOCOL_CATALOG` in `src/core/wayland/catalog.rs`. CI fails if an advertised global has no catalog row, while status values stay human-reviewed. Spec links point at [wayland.app](https://wayland.app/), and you can regenerate the published matrix with `scripts/gen-protocol-status.sh`.

</div>
</details>
<details id="test-locally">
<summary>
    How do I test locally?
    <button type="button" class="faq-share" data-faq-id="test-locally" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Use an Apple Silicon Mac for Apple targets, then build with `cargo xtask` as documented in [Compilation](/docs/contributor/compilation/) and [Getting Started](/docs/user/getting-started/). Prove the failing target locally before you push `development`.

</div>
</details>
<details id="nix-build-time">
<summary>
    How long does a local tip build take?
    <button type="button" class="faq-share" data-faq-id="nix-build-time" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

A cold tip still has to fetch dependency slices and compile the Rust compositor plus Exact hosts, so the first run can take a while. Later builds reuse `.deps` slices via `cargo xtask deps get`. See [Compilation](/docs/contributor/compilation/).

</div>
</details>
<details id="storage-space">
<summary>
    How much disk space does a local build need?
    <button type="button" class="faq-share" data-faq-id="storage-space" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Plan on tens of gigabytes for a full Apple-family plus Android tree, because Xcode SDKs dominate disk use. A Linux-only tree is smaller. Graphics libraries such as ANGLE and SwiftShader live in the iLand stack rather than in the compositor repo. Apple TV, Apple Watch, Vision Pro, and Linux are first-class targets alongside Mac, iPhone, and Android.

</div>
</details>
<details id="ios-signing">
<summary>
    How do I sign Apple-family builds locally?
    <button type="button" class="faq-share" data-faq-id="ios-signing" title="Copy link to this question" aria-label="Copy link to this question">
        <span class="faq-share-icon" aria-hidden="true">
            <svg class="faq-share-chain" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
            <svg class="faq-share-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path class="faq-share-check-path" d="M5 12.6 9.7 17.3 19.4 7.1"/></svg>
        </span>
        <span class="faq-share-labels">
            <span class="faq-share-label faq-share-label-idle">Link</span>
            <span class="faq-share-label faq-share-label-done" aria-hidden="true">Copied</span>
        </span>
    </button>
</summary>
<div class="faq-answer">

Set your Apple `TEAM_ID` in `.envrc`, then sign with the schemes for iPhone, iPad, Apple TV, Apple Watch, and Vision Pro. Signing is not limited to iPhone alone. See [Compilation](/docs/compilation/).

</div>
</details>
