//! Minimal Tauri 2 application surface.

/// Return a greeting for a trimmed name, falling back to `world` for blank input.
pub fn greeting(name: &str) -> String {
    let name = name.trim();
    if name.is_empty() {
        "Hello, world!".to_string()
    } else {
        format!("Hello, {name}!")
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

#[cfg(test)]
mod tests {
    use super::greeting;

    #[test]
    fn greets_named_user() {
        assert_eq!(greeting("DevBase"), "Hello, DevBase!");
    }

    #[test]
    fn falls_back_for_blank_name() {
        assert_eq!(greeting("   "), "Hello, world!");
    }
}
