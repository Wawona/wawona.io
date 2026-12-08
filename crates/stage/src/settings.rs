//! Visitor preferences: shader mode and color theme.

/// How much of the shader pipeline runs. Chosen automatically from FPS.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ShaderMode {
    /// No canvas. CSS draws the background and the window glass.
    Off,
    /// Dither and contours at reduced contrast, no animated grain.
    Soft,
    /// The complete backdrop and glass.
    Full,
    /// Raw contour wireframe plus damage rectangles, like a compositor
    /// debug overlay.
    Damage,
}

impl ShaderMode {
    pub const ALL: [ShaderMode; 4] = [
        ShaderMode::Off,
        ShaderMode::Soft,
        ShaderMode::Full,
        ShaderMode::Damage,
    ];

    pub fn parse(s: &str) -> Option<Self> {
        match s.trim() {
            "off" => Some(ShaderMode::Off),
            "soft" => Some(ShaderMode::Soft),
            "full" => Some(ShaderMode::Full),
            "damage" => Some(ShaderMode::Damage),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            ShaderMode::Off => "off",
            ShaderMode::Soft => "soft",
            ShaderMode::Full => "full",
            ShaderMode::Damage => "damage",
        }
    }

    /// Value of the `u_mode` uniform.
    pub fn uniform(self) -> i32 {
        match self {
            ShaderMode::Off => 0,
            ShaderMode::Soft => 1,
            ShaderMode::Full => 2,
            ShaderMode::Damage => 3,
        }
    }

    pub fn draws(self) -> bool {
        self != ShaderMode::Off
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Theme {
    Dark,
    Light,
    /// Follow `prefers-color-scheme`. The FOUC script in the page head
    /// applies the same rule before CSS paints.
    Auto,
}

impl Theme {
    pub fn parse(s: &str) -> Option<Self> {
        match s.trim() {
            "dark" => Some(Theme::Dark),
            "light" => Some(Theme::Light),
            "auto" => Some(Theme::Auto),
            _ => None,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Theme::Dark => "dark",
            Theme::Light => "light",
            Theme::Auto => "auto",
        }
    }

    /// Cycle for the top-bar toggle: dark → light → auto → dark.
    pub fn toggled(self) -> Self {
        match self {
            Theme::Dark => Theme::Light,
            Theme::Light => Theme::Auto,
            Theme::Auto => Theme::Dark,
        }
    }

    /// Concrete appearance for shaders and `data-theme` paint.
    pub fn resolved(self, prefers_light: bool) -> Theme {
        match self {
            Theme::Auto => {
                if prefers_light {
                    Theme::Light
                } else {
                    Theme::Dark
                }
            }
            other => other,
        }
    }
}

/// Parse `#rrggbb` (as written in the CSS tokens) into 0..1 floats.
pub fn parse_hex(s: &str) -> Option<[f32; 3]> {
    let s = s.trim().strip_prefix('#')?;
    if s.len() != 6 || !s.is_ascii() {
        return None;
    }
    let ch = |i: usize| u8::from_str_radix(&s[i..i + 2], 16).ok();
    Some([
        ch(0)? as f32 / 255.0,
        ch(2)? as f32 / 255.0,
        ch(4)? as f32 / 255.0,
    ])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn modes_round_trip() {
        for m in ShaderMode::ALL {
            assert_eq!(ShaderMode::parse(m.as_str()), Some(m));
        }
        assert_eq!(ShaderMode::parse("loud"), None);
        assert!(!ShaderMode::Off.draws());
    }

    #[test]
    fn hex_tokens_parse() {
        let c = parse_hex(" #D96B43 ").unwrap();
        assert!((c[0] - 217.0 / 255.0).abs() < 1e-6);
        assert!(parse_hex("#fff").is_none());
        assert!(parse_hex("rgb(1,2,3)").is_none());
        assert!(parse_hex("#12é45").is_none());
    }

    #[test]
    fn theme_cycles_through_auto() {
        assert_eq!(Theme::Dark.toggled(), Theme::Light);
        assert_eq!(Theme::Light.toggled(), Theme::Auto);
        assert_eq!(Theme::Auto.toggled(), Theme::Dark);
        assert_eq!(Theme::parse("auto"), Some(Theme::Auto));
        assert_eq!(Theme::Auto.resolved(true), Theme::Light);
        assert_eq!(Theme::Auto.resolved(false), Theme::Dark);
    }
}
