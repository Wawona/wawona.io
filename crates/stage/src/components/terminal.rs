//! The protocol log inside the terminal window.

use web_sys::Element;

use crate::compositor::protocol::{Dir, Line};
use crate::dom;

/// Rows kept in the DOM. Older rows are removed from the top.
const MAX_ROWS: u32 = 48;

pub struct Terminal {
    log: Option<Element>,
}

impl Terminal {
    /// Take over the `<pre>` and drop the static fallback rows.
    pub fn attach(scope: &Element) -> Terminal {
        let log = dom::query_in(scope, "[data-term-log]");
        if let Some(l) = &log {
            l.set_text_content(None);
        }
        Terminal { log }
    }

    pub fn print(&self, lines: &[Line], now_ms: f64) {
        let (Some(log), Some(doc)) = (&self.log, dom::document()) else {
            return;
        };
        for line in lines {
            let Ok(row) = doc.create_element("span") else {
                continue;
            };
            row.set_class_name(match line.dir {
                Dir::Event => "t-ev",
                Dir::Request => "t-req",
                Dir::Note => "t-note",
            });
            row.set_text_content(Some(&format!("{}\n", line.render(now_ms))));
            let _ = log.append_child(&row);
        }
        while log.child_element_count() > MAX_ROWS {
            match log.first_element_child() {
                Some(first) => first.remove(),
                None => break,
            }
        }
        log.set_scroll_top(f64::from(log.scroll_height()));
    }
}
