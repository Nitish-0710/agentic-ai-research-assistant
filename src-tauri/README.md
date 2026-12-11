# Desktop shell

Tauri 2 shell that shows the [frontend](../frontend/README.md) in a window and starts the
[backend](../backend/README.md) as a bundled helper process using SQLite.

## Build the installers (Windows)

Requirements: Rust, the Tauri CLI (`cargo install tauri-cli`) and the project set up as in
the [root README](../README.md).

1. Package the backend:

   ```powershell
   .venv\Scripts\python.exe -m pip install pyinstaller
   ```

   ```powershell
   cd backend; ..\.venv\Scripts\python.exe -m PyInstaller --noconfirm --distpath ..\src-tauri\binaries backend-sidecar-x86_64-pc-windows-msvc.spec; cd ..
   ```

2. Build the app:

   ```powershell
   cargo tauri build
   ```

The installers are written to `src-tauri/target/release/bundle/` (`msi/` and `nsis/`).
They are not code-signed.

Rebuild the backend package after any backend change, otherwise the app ships the old one.
