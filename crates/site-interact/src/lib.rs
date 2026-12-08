//! Optional interact helpers. Prefer calling from a future `wasm32` build;
//! HTML/search already work via plain JS (`search.js.html`).

use serde::Deserialize;

#[derive(Debug, Deserialize)]
pub struct SearchDoc {
    pub title: String,
    #[serde(default)]
    pub description: String,
    pub url: String,
}

/// Rank docs for a query. Higher is better. Deterministic.
pub fn score_doc(query: &str, doc: &SearchDoc) -> i32 {
    let q = query.trim().to_lowercase();
    if q.is_empty() {
        return 0;
    }
    let title = doc.title.to_lowercase();
    let desc = doc.description.to_lowercase();
    let mut score = 0i32;
    if title == q {
        score += 100;
    }
    if title.starts_with(&q) {
        score += 40;
    }
    if title.contains(&q) {
        score += 25;
    }
    if desc.contains(&q) {
        score += 10;
    }
    if doc.url.to_lowercase().contains(&q) {
        score += 5;
    }
    score
}

pub fn rank(query: &str, docs: &[SearchDoc]) -> Vec<(usize, i32)> {
    let mut scored: Vec<_> = docs
        .iter()
        .enumerate()
        .map(|(i, d)| (i, score_doc(query, d)))
        .filter(|(_, s)| *s > 0)
        .collect();
    scored.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    scored
}

#[cfg(target_arch = "wasm32")]
mod wasm_abi {
    use super::*;
    use std::ffi::{CStr, CString};
    use std::os::raw::c_char;

    /// JSON docs array + query → JSON array of `{url, score}` sorted.
    #[no_mangle]
    pub unsafe extern "C" fn wawona_search_rank(query: *const c_char, docs_json: *const c_char) -> *mut c_char {
        let q = CStr::from_ptr(query).to_string_lossy();
        let raw = CStr::from_ptr(docs_json).to_string_lossy();
        let docs: Vec<SearchDoc> = serde_json::from_str(&raw).unwrap_or_default();
        let ranked = rank(&q, &docs);
        let out: Vec<_> = ranked
            .into_iter()
            .filter_map(|(i, s)| {
                docs.get(i).map(|d| {
                    serde_json::json!({ "url": d.url, "title": d.title, "score": s })
                })
            })
            .collect();
        let s = serde_json::to_string(&out).unwrap_or_else(|_| "[]".into());
        CString::new(s).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut())
    }

    #[no_mangle]
    pub unsafe extern "C" fn wawona_string_free(ptr: *mut c_char) {
        if !ptr.is_null() {
            drop(CString::from_raw(ptr));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ranks_title_hit_first() {
        let docs = vec![
            SearchDoc {
                title: "Donate".into(),
                description: "support".into(),
                url: "/donate/".into(),
            },
            SearchDoc {
                title: "Download".into(),
                description: "get builds".into(),
                url: "/download/".into(),
            },
        ];
        let r = rank("down", &docs);
        assert_eq!(r[0].0, 1);
    }
}
