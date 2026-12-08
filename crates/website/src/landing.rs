//! Landing page markup.
//!
//! Everything here is plain, prerendered HTML that reads correctly with no
//! script at all. The `wawona-stage` WASM crate finds these elements by their
//! `data-*` attributes and brings them to life: it never creates content.
//! Keep the attribute names in step with `crates/stage/src`.

use std::collections::HashMap;

use wawona_content_engine::GalleryFile;

use crate::html_escape;
use crate::images::{optimized_picture_html, ProcessedImage};

const ICON_MIN: &str = r#"<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 6h7" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>"#;
const ICON_MAX: &str = r#"<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="2.5" y="2.5" width="7" height="7" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>"#;
const ICON_CLOSE: &str = r#"<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 3l6 6M9 3l-6 6" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>"#;
const ICON_HOST: &str = r#"<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="2.5" y="3.5" width="15" height="10" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7 17h6M10 13.5V17" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>"#;
const ICON_BOARD: &str = r#"<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="3.5" y="5" width="13" height="10" rx="1.4" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7 5V2.8M10 5V2.8M13 5V2.8M7 17.2V15M10 17.2V15M13 17.2V15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>"#;
const ICON_GUEST: &str = r#"<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2.5l6.5 3.6v7.8L10 17.5l-6.5-3.6V6.1z M3.5 6.1L10 9.8l6.5-3.7 M10 9.8v7.7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>"#;

/// The three window-control buttons. `label` names the window for
/// assistive technology, for example "protocol log".
fn controls(label: &str, mac: bool) -> String {
    let (min, max, close) = if mac {
        ("", "", "")
    } else {
        (ICON_MIN, ICON_MAX, ICON_CLOSE)
    };
    // macOS order is close, minimize, zoom. The other windows follow the
    // usual Linux order.
    let close_b = format!(
        r#"<button type="button" data-win-act="close" aria-label="Close {label}">{close}</button>"#
    );
    let min_b = format!(
        r#"<button type="button" data-win-act="min" aria-label="Minimize {label}">{min}</button>"#
    );
    let max_b = format!(
        r#"<button type="button" data-win-act="max" aria-label="Maximize {label}">{max}</button>"#
    );
    if mac {
        format!(r#"<span class="win-ctl">{close_b}{min_b}{max_b}</span>"#)
    } else {
        format!(r#"<span class="win-ctl">{min_b}{max_b}{close_b}</span>"#)
    }
}

/// The hero stage: three simulated Wayland toplevels.
///
/// Object ids match `compositor::protocol::ids`: window `n` owns
/// `wl_surface@(20 + 3n)` and `xdg_toplevel@(22 + 3n)`.
fn stage() -> String {
    let term = format!(
        r#"<section class="win win-term" data-win="term" role="group" tabindex="0" aria-label="Protocol log window">
  <div class="win-plate">
    <header class="win-bar" data-win-drag>
      <span class="win-title">WAYLAND_DEBUG=1</span>
      <span class="win-id">xdg_toplevel@22</span>
      {ctl}
    </header>
    <div class="win-body">
<pre data-term-log tabindex="0" aria-live="off" aria-label="Protocol log"><span class="t-req">2026-12-07 00:00:00 [WAYLAND] -&gt; wl_display@1.get_registry(new id wl_registry@2)
</span><span class="t-ev">2026-12-07 00:00:00 [WAYLAND] wl_registry@2.global(1, "wl_compositor", 6)
</span><span class="t-ev">2026-12-07 00:00:00 [WAYLAND] wl_registry@2.global(2, "wl_shm", 2)
</span><span class="t-ev">2026-12-07 00:00:00 [WAYLAND] wl_registry@2.global(3, "xdg_wm_base", 6)
</span><span class="t-ev">2026-12-07 00:00:00 [WAYLAND] wl_registry@2.global(4, "wl_seat", 9)
</span><span class="t-ev">2026-12-07 00:00:00 [WAYLAND] wl_registry@2.global(5, "zwp_linux_dmabuf_v1", 4)
</span><span class="t-req">2026-12-07 00:00:01 [WAYLAND] -&gt; wl_compositor@3.create_surface(new id wl_surface@20)
</span><span class="t-req">2026-12-07 00:00:01 [WAYLAND] -&gt; xdg_wm_base@5.get_xdg_surface(new id xdg_surface@21, wl_surface@20)
</span><span class="t-req">2026-12-07 00:00:01 [WAYLAND] -&gt; xdg_surface@21.get_toplevel(new id xdg_toplevel@22)
</span><span class="t-ev">2026-12-07 00:00:02 [WAYLAND] xdg_toplevel@22.configure(560, 320, [activated])
</span><span class="t-req">2026-12-07 00:00:02 [WAYLAND] -&gt; wl_surface@20.commit()
</span><span class="t-note">2026-12-07 00:00:02 [COMPOSITOR] Three toplevels are mapped. Drag one to watch the wire.
</span></pre>
    </div>
  </div>
</section>"#,
        ctl = controls("protocol log", false)
    );

    let gl = format!(
        r#"<section class="win win-gl" data-win="gl" role="group" tabindex="0" aria-label="Shader demo window">
  <div class="win-plate">
    <header class="win-bar" data-win-drag>
      <span class="win-title">dither-cube</span>
      <span class="win-id">xdg_toplevel@25</span>
      {ctl}
    </header>
    <div class="win-body">
      <div class="demo">
        <canvas data-demo-canvas aria-hidden="true"></canvas>
        <span class="demo-fps" data-demo-fps>still frame</span>
      </div>
    </div>
  </div>
</section>"#,
        ctl = controls("shader demo", false)
    );

    let mac = format!(
        r#"<section class="win win-mac" data-win="mac" role="group" tabindex="0" aria-label="Machines window">
  <div class="win-plate">
    <header class="win-bar" data-win-drag>
      {ctl}
      <span class="win-title">Machines</span>
      <span class="win-id">xdg_toplevel@28</span>
    </header>
    <div class="win-body">
      <ul class="mach">
        <li data-machine-row data-machine-kind="demo">
          <span class="mach-icon">{cube}</span>
          <span><span class="mach-name">dither-cube</span><span class="mach-how">Shader demo on this page</span></span>
          <span class="mach-state" data-machine-state>Running</span>
          <span class="mach-actions">
            <button type="button" data-machine="dither-cube" data-machine-act="toggle" aria-pressed="true">Stop</button>
            <button type="button" data-machine="dither-cube" data-machine-act="focus">Focus</button>
          </span>
        </li>
        <li data-machine-row data-machine-kind="stub">
          <span class="mach-icon">{board}</span>
          <span><span class="mach-name">pi-kiosk</span><span class="mach-how">Example profile (not on this page)</span></span>
          <span class="mach-state" data-machine-state>Stopped</span>
          <span class="mach-actions">
            <button type="button" disabled aria-disabled="true" title="Not available in this page demo">Start</button>
          </span>
        </li>
        <li data-machine-row data-machine-kind="stub">
          <span class="mach-icon">{guest}</span>
          <span><span class="mach-name">colima-guest</span><span class="mach-how">Example profile (not on this page)</span></span>
          <span class="mach-state" data-machine-state>Stopped</span>
          <span class="mach-actions">
            <button type="button" disabled aria-disabled="true" title="Not available in this page demo">Start</button>
          </span>
        </li>
      </ul>
    </div>
  </div>
</section>"#,
        ctl = controls("Machines", true),
        cube = ICON_HOST,
        board = ICON_BOARD,
        guest = ICON_GUEST,
    );

    format!(
        r#"<div class="stage-wrap">
  <div class="stage" data-stage-root>
    <canvas data-stage-canvas aria-hidden="true"></canvas>
{term}
{gl}
{mac}
    <div class="stage-dock">
      <button type="button" data-dock="term" hidden>Restore protocol log</button>
      <button type="button" data-dock="gl" hidden>Restore shader demo</button>
      <button type="button" data-dock="mac" hidden>Restore Machines</button>
    </div>
  </div>
  <p class="stage-caption">Three Wayland clients, drawn by the Rust module on this page. Drag a title bar, minimize or close a window, or press the arrow keys on a focused window. The log prints the same wire traffic a real client would exchange.</p>
</div>"#
    )
}

/// One hop of the blueprint that changes with the chosen platform.
fn plat(key: &str, name: &str, wire: &[&str], text: &str) -> String {
    let wire: String = wire.iter().map(|w| format!("<li>{w}</li>")).collect();
    format!(
        r#"<div data-plat="{key}"><span class="bp-plat-name">{name}</span><ul class="bp-wire">{wire}</ul><p>{text}</p></div>
"#
    )
}

fn blueprint() -> String {
    let tabs = [
        ("macos", "macOS"),
        ("ios", "iPhone and iPad"),
        ("vision", "Vision Pro"),
        ("android", "Android"),
        ("wear", "Wear OS"),
        ("asteroid", "AsteroidOS"),
        ("linux", "Linux"),
        ("windows", "Windows"),
        ("web", "Web"),
        ("watch", "Apple Watch"),
        ("tv", "Apple TV"),
    ];
    let mut tab_html = String::new();
    for (i, (key, name)) in tabs.iter().enumerate() {
        let checked = if i == 0 { " checked" } else { "" };
        tab_html.push_str(&format!(
            r#"<input type="radio" name="bp-plat" id="bp-{key}"{checked}/><label for="bp-{key}">{name}</label>
"#
        ));
    }

    let apple_buffer = "The buffer arrives as a dmabuf whose modifier carries an IOSurface id. Wawona looks that surface up instead of copying pixels.";
    let buffer = [
        plat(
            "macos",
            "macOS",
            &["zwp_linux_dmabuf_v1 v4", "modifier 0x8000_0000_0000_0000", "IOSurfaceLookup(id)"],
            apple_buffer,
        ),
        plat(
            "ios",
            "iPhone and iPad",
            &["zwp_linux_dmabuf_v1 v4", "modifier 0x8000_0000_0000_0000", "IOSurfaceLookup(id)"],
            apple_buffer,
        ),
        plat(
            "vision",
            "Vision Pro",
            &["zwp_linux_dmabuf_v1 v4", "modifier 0x8000_0000_0000_0000", "IOSurfaceLookup(id)"],
            apple_buffer,
        ),
        plat(
            "android",
            "Android",
            &["zwp_linux_dmabuf_v1 v4", "modifier 0x8000_0000_0000_0000", "AHardwareBuffer id"],
            "The same high modifier bit marks the buffer, and the id names an AHardwareBuffer that Android already knows how to show.",
        ),
        plat(
            "linux",
            "Linux",
            &["zwp_linux_dmabuf_v1 v4", "DRM_FORMAT_MOD_LINEAR", "GBM import"],
            "On Linux the buffer is an ordinary dmabuf with real format modifiers, and the host imports it through GBM.",
        ),
        plat(
            "wear",
            "Wear OS",
            &["in progress"],
            "Wear OS buffer path is still in progress.",
        ),
        plat(
            "asteroid",
            "AsteroidOS",
            &["in progress"],
            "AsteroidOS buffer path is still in progress.",
        ),
        plat(
            "windows",
            "Windows",
            &["in progress"],
            "Windows buffer path is still in progress.",
        ),
        plat(
            "web",
            "Web",
            &["in progress"],
            "Web buffer path is still in progress.",
        ),
        plat(
            "watch",
            "Apple Watch",
            &["wl_shm v2", "no zwp_linux_dmabuf_v1"],
            "watchOS has no public GPU surface for this, so clients share plain memory buffers through <code>wl_shm</code>.",
        ),
        plat(
            "tv",
            "Apple TV",
            &["zwp_linux_dmabuf_v1 v4", "modifier 0x8000_0000_0000_0000", "IOSurfaceLookup(id)"],
            apple_buffer,
        ),
    ]
    .concat();

    let host = [
        plat(
            "macos",
            "macOS",
            &["CAMetalLayer", "NSWindow", "Exact host"],
            "Each Wayland client gets its own Mac window. Exact paints Machines and Settings. Metal presents the frame.",
        ),
        plat(
            "ios",
            "iPhone and iPad",
            &["CAMetalLayer", "UIScene", "Exact host"],
            "On iPad every client gets its own scene. On iPhone one primary window shows the session.",
        ),
        plat(
            "vision",
            "Vision Pro",
            &["CAMetalLayer", "spatial windows"],
            "visionOS follows the Mac model, so each client becomes a separate window in the room.",
        ),
        plat(
            "android",
            "Android",
            &["ANativeWindow", "Surface", "Exact host"],
            "The frame lands in an Android Surface. Exact paints the Machines chrome in Compose.",
        ),
        plat(
            "wear",
            "Wear OS",
            &["in progress"],
            "Wear OS host present is still in progress. Exact Wear chrome exists; the live hop path is not finished yet.",
        ),
        plat(
            "asteroid",
            "AsteroidOS",
            &["in progress"],
            "AsteroidOS host present is still in progress. Exact Asteroid chrome exists; the live hop path is not finished yet.",
        ),
        plat(
            "linux",
            "Linux",
            &["GBM", "EGL", "Exact host"],
            "Wawona presents through the host's GBM and EGL, whether that desktop runs X11 or Wayland.",
        ),
        plat(
            "windows",
            "Windows",
            &["in progress"],
            "Windows host present is still in progress. Exact Windows chrome cargo-checks; the live hop path is not finished yet.",
        ),
        plat(
            "web",
            "Web",
            &["in progress"],
            "Web host present is still in progress. The browser path is planned; the live hop is not finished yet.",
        ),
        plat(
            "watch",
            "Apple Watch",
            &["SpriteKit", "SKTexture"],
            "SpriteKit draws the shared-memory frame as a texture on the watch face of the app.",
        ),
        plat(
            "tv",
            "Apple TV",
            &["CAMetalLayer", "focus engine"],
            "tvOS uses Metal present and the native focus engine for Machines.",
        ),
    ]
    .concat();

    format!(
        r#"<div class="bp">
  <fieldset class="bp-tabs">
    <legend class="visually-hidden">Show the path for one device</legend>
{tab_html}  </fieldset>
  <ol class="bp-flow">
    <li class="bp-node">
      <span class="bp-hop">client</span>
      <h3>A Linux app</h3>
      <ul class="bp-wire"><li>wl_surface.attach(wl_buffer)</li><li>wl_surface.damage_buffer</li><li>wl_surface.commit</li></ul>
      <p>The app runs on a Linux guest or remote host you already have (Apple Container, UTM, Colima, or SSH). It draws a frame and commits it without knowing where that frame will be shown.</p>
    </li>
    <li class="bp-node">
      <span class="bp-hop">compositor</span>
      <h3>Wawona core</h3>
      <ul class="bp-wire"><li>xdg_wm_base v6</li><li>xdg_toplevel.configure</li><li>wl_seat v9</li><li>wawona-bridge</li></ul>
      <p>The core is pure Rust on Smithay 0.7. ExactUI launches profiles. Guests attach over <code>wawona-bridge</code>, not waypipe-rs.</p>
    </li>
    <li class="bp-node">
      <span class="bp-hop">buffer</span>
      <h3>The pixels</h3>
{buffer}    </li>
    <li class="bp-node is-host">
      <span class="bp-hop">host</span>
      <h3>Your screen</h3>
{host}    </li>
  </ol>
</div>
<div class="cells">
  <div class="cell cell-wide">
    <h3>The globals an app will find</h3>
    <p>Wawona advertises the newest stable version of each protocol, and older clients bind a lower version when they need one.</p>
    <table>
      <thead><tr><th scope="col">Interface</th><th scope="col">Version</th></tr></thead>
      <tbody>
        <tr><td>wl_compositor</td><td>6</td></tr>
        <tr><td>xdg_wm_base</td><td>6</td></tr>
        <tr><td>wl_seat</td><td>9</td></tr>
        <tr><td>zwp_linux_dmabuf_v1</td><td>4</td></tr>
        <tr><td>wp_fractional_scale_manager_v1</td><td>1</td></tr>
      </tbody>
    </table>
  </div>
  <div class="cell">
    <h3>No kernel access</h3>
    <p>iLand emulates DRM, KMS, and GBM in user space. It sits on IOSurface on Apple devices and on AHardwareBuffer on Android.</p>
    <p>Wawona never opens <code>/dev/dri</code>, so it needs no driver and no special privileges.</p>
  </div>
  <div class="cell cell-narrow">
    <span class="cell-figure">ALL</span>
    <p>Exact hosts cover Apple, Android, Wear OS, AsteroidOS, Linux, Windows, and Web. See <a href="/docs/user/platforms/">platforms</a>.</p>
  </div>
  <div class="cell cell-narrow">
    <h3>Pure Rust + Exact</h3>
    <p>Product rules live in Rust. Machines and Settings use Exact on every host.</p>
  </div>
  <div class="cell">
    <h3>Title bars are negotiated</h3>
    <p>Apps ask for decorations through <code>xdg-decoration</code>. On macOS an app can draw its own title bar or take the native one. Mobile hosts force native chrome.</p>
  </div>
  <div class="cell cell-wide">
    <h3>One window per app</h3>
    <table>
      <thead><tr><th scope="col">Device</th><th scope="col">Windows</th></tr></thead>
      <tbody>
        <tr><td>macOS, Windows, Linux</td><td>one per client</td></tr>
        <tr><td>iPadOS and visionOS</td><td>one per client</td></tr>
        <tr><td>iPhone, watch, Wear, Asteroid, TV</td><td>one primary surface</td></tr>
        <tr><td>Android</td><td>when the system allows</td></tr>
        <tr><td>Web (planned)</td><td>browser tab / installed window</td></tr>
      </tbody>
    </table>
  </div>
</div>"#
    )
}

/// The host API that presents frames in a given screenshot.
fn sink_for(id: &str) -> &'static str {
    match id {
        "android-emu" => "ANativeWindow",
        "linux" => "GBM and EGL",
        "watch-os" => "SpriteKit",
        _ => "CAMetalLayer",
    }
}

fn deck(gallery: &GalleryFile, processed: &HashMap<String, ProcessedImage>) -> String {
    // (gallery id, note). The notes are written here so that every card
    // reads as a full sentence. Titles, alt text, and images come from the
    // generated gallery data.
    let ids = [
        ("machines-macos", "Machines on macOS lists every Linux machine that Wawona can show, and Focus brings its windows forward."),
        ("multi-window", "Each Wayland client gets its own native Mac window, so a terminal and a browser sit side by side."),
        ("nested-plasma", "A complete KDE Plasma desktop runs as a single Wayland client inside Wawona on macOS."),
        ("machines-ipados", "The same Machines flow runs on iPadOS, with one window for each client and a modifier keyboard in the app."),
        ("machines-visionos", "On visionOS each client becomes a separate spatial window, as it does on the Mac."),
        ("android-emu", "On Android, Machines, a terminal, and a browser appear as independent windows."),
        ("linux", "Wawona also runs on Linux itself, shown here inside a KDE Plasma session."),
        ("tv-os", "Machines on Apple TV uses the native tvOS interface and the same compositor."),
        ("watch-os", "A real Wayland client draws its frames on an Apple Watch."),
    ];
    let mut cards = String::new();
    for (i, (id, note)) in ids.iter().enumerate() {
        let (Some(p), Some(e)) = (processed.get(*id), gallery.entries.get(*id)) else {
            continue;
        };
        let title = e.title.as_deref().unwrap_or(id);
        let alt = e.alt.as_deref().unwrap_or(title);
        let href = e
            .local_image
            .clone()
            .unwrap_or_else(|| p.fallback_url.clone());
        cards.push_str(&format!(
            r#"<li><a class="deck-card" href="{href}" data-lightbox="gallery" data-alt="{alt}">
  <div class="deck-bar"><strong>{title}</strong><span>{w}x{h}</span></div>
  <div class="deck-shot">{picture}</div>
  <p class="deck-note">{note} Frames are presented through <code>{sink}</code>.</p>
</a></li>
"#,
            href = html_escape(&href),
            alt = html_escape(alt),
            title = html_escape(title),
            w = p.width,
            h = p.height,
            picture = optimized_picture_html(p, alt, i == 0),
            note = note,
            sink = sink_for(id),
        ));
    }
    format!(
        r#"<ul class="deck" tabindex="0" aria-label="Screenshots">
{cards}</ul>
<p class="deck-more"><a class="text-link" href="/gallery/">See every screenshot in the gallery</a></p>"#
    )
}

/// Full landing body, placed inside `<main>`.
pub(crate) fn home(gallery: &GalleryFile, processed: &HashMap<String, ProcessedImage>) -> String {
    format!(
        r#"<div class="home-wrap">
<section class="hero" aria-labelledby="hero-title">
  <div class="hero-copy">
    <h1 id="hero-title">Wayland on the screen <em>in front of you</em>.</h1>
    <p class="lede">Wawona is a pure Rust Wayland compositor for foreign hosts. ExactUI launches your apps. Guests attach over <code>wawona-bridge</code> from Apple Container, UTM, Colima, or a remote Linux box.</p>
    <p class="cta-row"><a class="button" href="/download/">Download Wawona</a> <a class="button button-quiet" href="/docs/user/getting-started/">Read the quickstart</a></p>
    <p class="hero-note">macOS · iOS · iPadOS · visionOS · tvOS · watchOS · Android · Wear OS · AsteroidOS · Linux · Windows · Web. MIT license.</p>
  </div>
{stage}
</section>

<section class="surface" data-surface="wl_surface@31" aria-labelledby="how-title">
  <div class="surface-head">
    <h2 id="how-title">One frame, four hops.</h2>
    <p>Follow a single frame from a Linux guest to your screen. Choose a host to see which system API finishes the trip.</p>
    <span class="surface-tag" data-surface-tag aria-hidden="true">wl_surface@31</span>
  </div>
{blueprint}
</section>

<section class="surface" data-surface="wl_surface@34" aria-labelledby="deck-title">
  <div class="surface-head">
    <h2 id="deck-title">The same compositor on every screen.</h2>
    <p>These are screenshots of Wawona on each platform. Open one to see it at full size.</p>
    <span class="surface-tag" data-surface-tag aria-hidden="true">wl_surface@34</span>
  </div>
{deck}
</section>

<section class="surface" data-surface="wl_surface@37" aria-labelledby="run-title">
  <div class="surface-head">
    <h2 id="run-title">The first run takes four steps.</h2>
    <p>You need the app and one external Linux guest or remote host.</p>
    <span class="surface-tag" data-surface-tag aria-hidden="true">wl_surface@37</span>
  </div>
  <div class="run">
    <ol>
      <li><strong>Open Wawona.</strong><span>ExactUI opens on Machines and lists every guest or remote host you can show.</span></li>
      <li><strong>Create or pick a Machine.</strong><span>A Machine is a saved bridge profile to Apple Container, UTM, Colima, or SSH.</span></li>
      <li><strong>Start it.</strong><span>Wawona opens <code>wawona-bridge</code> and waits for Wayland clients on that guest.</span></li>
      <li><strong>Use Focus to show the compositor.</strong><span>Each app appears as a native window wherever the host allows more than one.</span></li>
    </ol>
    <div class="run-aside">
      <h3>Pick the build for your device</h3>
      <p>Releases are named by date, so version 26.12.7 was built on December 7, 2026. The download page finds the newest one for your platform.</p>
      <p class="cta-row"><a class="button" href="/download/">Download Wawona</a> <a class="text-link" href="/docs/user/which-build/">Which build do I need?</a></p>
    </div>
  </div>
</section>
</div>
"#,
        stage = stage(),
        blueprint = blueprint(),
        deck = deck(gallery, processed),
    )
}
