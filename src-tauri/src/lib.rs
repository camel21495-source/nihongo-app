mod db;

use serde::Serialize;
use std::path::Path;
use std::sync::Mutex;
use tauri::Manager;
use tauri_plugin_opener::OpenerExt;

#[cfg(not(mobile))]
use tauri_plugin_dialog::DialogExt;

/// 返回给前端的运行时存储路径信息（用于区分 Windows 便携版与安装版）。
#[derive(Debug, Serialize)]
pub struct RuntimePaths {
    pub is_portable: bool,
    pub data_dir: String,
    pub db_path: String,
    pub packs_dir: String,
    pub ext_dict_dir: String,
}

/// 判定当前进程是否运行于便携模式（可执行文件同级目录存在 .portable 标记文件）。
#[cfg(not(mobile))]
fn detect_portable_dir() -> Option<std::path::PathBuf> {
    let exe_path = std::env::current_exe().ok()?;
    let exe_dir = exe_path.parent()?;
    if exe_dir.join(".portable").exists() {
        Some(exe_dir.join("data"))
    } else {
        None
    }
}

/// 获取运行时数据目录路径（便携版定向到 ./data/，安装版/移动端使用系统标准应用数据目录）。
fn resolve_runtime_paths(app: &tauri::AppHandle) -> Result<RuntimePaths, String> {
    #[cfg(not(mobile))]
    let (is_portable, base_dir) = if let Some(portable_dir) = detect_portable_dir() {
        (true, portable_dir)
    } else {
        let std_dir = app
            .path()
            .app_data_dir()
            .map_err(|e| format!("获取应用数据目录失败: {e}"))?;
        (false, std_dir)
    };

    #[cfg(mobile)]
    let (is_portable, base_dir) = {
        let std_dir = app
            .path()
            .app_data_dir()
            .map_err(|e| format!("获取应用数据目录失败: {e}"))?;
        (false, std_dir)
    };

    let packs_dir = base_dir.join("packs");
    let ext_dict_dir = base_dir.join("ext_dicts");
    std::fs::create_dir_all(&packs_dir)
        .map_err(|e| format!("创建词库目录失败: {e}"))?;
    std::fs::create_dir_all(&ext_dict_dir)
        .map_err(|e| format!("创建外部词典目录失败: {e}"))?;

    Ok(RuntimePaths {
        is_portable,
        data_dir: base_dir.to_string_lossy().to_string(),
        db_path: base_dir.join("nihongo_app.sqlite").to_string_lossy().to_string(),
        packs_dir: packs_dir.to_string_lossy().to_string(),
        ext_dict_dir: ext_dict_dir.to_string_lossy().to_string(),
    })
}

#[tauri::command]
fn get_runtime_paths(app: tauri::AppHandle) -> Result<RuntimePaths, String> {
    resolve_runtime_paths(&app)
}

/// 仅允许通过系统默认浏览器打开 http/https 外链，防止 App 主窗口跳走（同时守住 --no-sandbox 安全前提）。
#[tauri::command]
fn open_external_url(app: tauri::AppHandle, url: String) -> Result<(), String> {
    if !url.starts_with("https://") && !url.starts_with("http://") {
        return Err("仅支持打开 http/https 外部链接".to_string());
    }
    app.opener()
        .open_url(url, None::<&str>)
        .map_err(|e| format!("打开外部链接失败: {e}"))
}

/// 跨端导出文本文件（.json / .md），替代 WebView 中易静默失效的 <a download>。
#[tauri::command]
async fn export_text_file(
    app: tauri::AppHandle,
    filename: String,
    content: String,
) -> Result<Option<String>, String> {
    // 清洗文件名，防止路径穿越
    let safe_name = Path::new(&filename)
        .file_name()
        .and_then(|n| n.to_str())
        .filter(|n| !n.is_empty())
        .unwrap_or("export.txt")
        .to_string();

    #[cfg(not(mobile))]
    {
        let app_handle = app.clone();
        let saved = tauri::async_runtime::spawn_blocking(move || -> Result<Option<String>, String> {
            let picked = app_handle
                .dialog()
                .file()
                .set_file_name(&safe_name)
                .blocking_save_file();

            let Some(file_path) = picked else {
                return Ok(None);
            };
            let path = file_path
                .into_path()
                .map_err(|e| format!("解析保存路径失败: {e}"))?;
            std::fs::write(&path, content.as_bytes())
                .map_err(|e| format!("写入文件失败: {e}"))?;
            Ok(Some(path.to_string_lossy().to_string()))
        })
        .await
        .map_err(|e| format!("导出任务异常: {e}"))??;
        return Ok(saved);
    }

    #[cfg(mobile)]
    {
        // Android 11+ 分区存储下 download_dir 可能拒写，失败时自动回退至应用专属 exports 目录
        let try_write = |dir: std::path::PathBuf| -> Result<String, String> {
            std::fs::create_dir_all(&dir).map_err(|e| format!("创建导出目录失败: {e}"))?;
            let target = dir.join(&safe_name);
            std::fs::write(&target, content.as_bytes()).map_err(|e| format!("写入文件失败: {e}"))?;
            Ok(target.to_string_lossy().to_string())
        };

        if let Ok(dl_dir) = app.path().download_dir() {
            if let Ok(saved_path) = try_write(dl_dir) {
                return Ok(Some(saved_path));
            }
        }

        let fallback_dir = app
            .path()
            .app_data_dir()
            .map_err(|e| format!("获取应用数据目录失败: {e}"))?
            .join("exports");
        let saved_path = try_write(fallback_dir)?;
        Ok(Some(saved_path))
    }
}

// Tauri 2 移动端与桌面端共用入口
#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let builder = tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_tts::init());

    #[cfg(not(mobile))]
    let builder = builder.plugin(tauri_plugin_dialog::init());

    builder
        .manage(db::DbState(Mutex::new(None)))
        .invoke_handler(tauri::generate_handler![
            get_runtime_paths,
            open_external_url,
            export_text_file,
            db::db_init,
            db::db_get_pack_meta,
            db::db_hot_update_pack,
            db::db_get_progress_map,
            db::db_upsert_progress,
            db::db_append_review_log,
            db::db_get_review_logs,
            db::db_upsert_note,
            db::db_get_notes,
            db::db_upsert_wrong_book,
            db::db_get_wrong_book,
            db::db_merge_snapshot,
            db::db_import_ext_dict,
            db::db_search_ext_dict
        ])
        .run(tauri::generate_context!())
        .expect("启动 Tauri 应用时发生错误");
}
