#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{Manager, RunEvent};

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

struct SidecarState(Mutex<Option<Child>>);

fn spawn_backend_sidecar() -> Option<Child> {
    let current_exe = std::env::current_exe().ok()?;
    let exe_dir = current_exe.parent()?;

    #[cfg(target_os = "windows")]
    let sidecar_name = "backend-sidecar.exe";
    #[cfg(not(target_os = "windows"))]
    let sidecar_name = "backend-sidecar";

    let sidecar_path = exe_dir.join(sidecar_name);
    if !sidecar_path.exists() {
        return None;
    }

    let mut cmd = Command::new(sidecar_path);
    cmd.env("USE_EMBEDDED_DB", "1");

    #[cfg(target_os = "windows")]
    {
        const CREATE_NO_WINDOW: u32 = 0x08000000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    cmd.spawn().ok()
}

fn main() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(SidecarState(Mutex::new(None)))
        .setup(|app| {
            if let Some(child) = spawn_backend_sidecar() {
                let state = app.state::<SidecarState>();
                if let Ok(mut guard) = state.0.lock() {
                    *guard = Some(child);
                };
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("failed to build Tauri application");

    app.run(|app_handle, event| {
        if let RunEvent::Exit = event {
            let state = app_handle.state::<SidecarState>();
            if let Ok(mut guard) = state.0.lock() {
                if let Some(mut child) = guard.take() {
                    #[cfg(target_os = "windows")]
                    {
                        const CREATE_NO_WINDOW: u32 = 0x08000000;
                        let pid = child.id().to_string();
                        let _ = Command::new("taskkill")
                            .args(["/F", "/T", "/PID", &pid])
                            .creation_flags(CREATE_NO_WINDOW)
                            .status();
                    }
                    let _ = child.kill();
                    let _ = child.wait();
                }
            };
        }
    });
}
