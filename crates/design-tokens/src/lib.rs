//! Semantic token schema consumed by site templates.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SemanticTokens {
    pub brand_primary: String,
    pub brand_secondary: String,
    pub bg: String,
    pub fg: String,
    pub link: String,
    pub focus: String,
}
