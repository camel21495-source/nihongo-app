// Windows Release 模式下隐藏控制台黑窗
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

/// 在启动 Tauri / WebView2 之前检测 .portable 标记，确保便携版 WebView2 数据不写入系统 %AppData%。
#[cfg(target_os = "windows")]
fn configure_portable_webview2() {
    if let Ok(exe_path) = std::env::current_exe() {
        if let Some(exe_dir) = exe_path.parent() {
            if exe_dir.join(".portable").exists() {
                let webview_dir = exe_dir.join("data").join("webview2");
                let _ = std::fs::create_dir_all(&webview_dir);
                std::env::set_var("WEBVIEW2_USER_DATA_FOLDER", &webview_dir);
            }
        }
    }
}

fn main() {
    #[cfg(target_os = "windows")]
    configure_portable_webview2();

    nihongo_app_lib::run()
}
