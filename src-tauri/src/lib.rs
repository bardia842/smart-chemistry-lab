use serde_json::{json, Map, Value};
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Emitter, Manager, State};

struct EngineProcess {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
    log_path: Option<PathBuf>,
    app: AppHandle,
}

impl Drop for EngineProcess {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

struct EngineManager {
    app: AppHandle,
    process: Mutex<Option<EngineProcess>>,
}

impl EngineManager {
    fn new(app: AppHandle) -> Self {
        Self {
            app,
            process: Mutex::new(None),
        }
    }

    fn database_path(&self) -> PathBuf {
        if let Ok(value) = self.app.path().app_data_dir() {
            let _ = fs::create_dir_all(&value);
            return value.join("smart_chemistry_lab.db");
        }
        std::env::temp_dir().join("smart-chemistry-lab.db")
    }

    fn exports_dir(&self) -> PathBuf {
        if let Ok(value) = self.app.path().app_data_dir() {
            let dir = value.join("exports");
            let _ = fs::create_dir_all(&dir);
            return dir;
        }
        let dir = std::env::temp_dir().join("smart-chemistry-lab-exports");
        let _ = fs::create_dir_all(&dir);
        dir
    }

    fn engine_log_path(&self) -> Option<PathBuf> {
        if let Ok(dir) = self.app.path().app_data_dir() {
            let logs = dir.join("logs");
            let _ = fs::create_dir_all(&logs);
            return Some(logs.join("engine-stderr.log"));
        }
        None
    }

    fn spawn_process(&self) -> Result<EngineProcess, String> {
        let db_path = self.database_path();
        let log_path = self.engine_log_path();
        let stderr_target: Stdio = match &log_path {
            Some(path) => fs::OpenOptions::new()
                .create(true)
                .append(true)
                .open(path)
                .map(Stdio::from)
                .unwrap_or_else(|_| Stdio::null()),
            None => Stdio::null(),
        };
        let mut command = self.engine_command(&db_path);
        command
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(stderr_target)
            .env("PYTHONUNBUFFERED", "1")
            .env("PYTHONIOENCODING", "utf-8");
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(0x0800_0000); // CREATE_NO_WINDOW: never flash a console
        }
        let mut child = command.spawn().map_err(|err| format!("could not start Python engine: {err}"))?;
        let stdin = child.stdin.take().ok_or_else(|| "engine stdin unavailable".to_string())?;
        let stdout = child.stdout.take().ok_or_else(|| "engine stdout unavailable".to_string())?;
        Ok(EngineProcess {
            child,
            stdin,
            stdout: BufReader::new(stdout),
            next_id: 1,
            log_path,
            app: self.app.clone(),
        })
    }

    fn engine_command(&self, db_path: &Path) -> Command {
        if let Ok(override_path) = std::env::var("SMART_CHEMISTRY_ENGINE") {
            let path = PathBuf::from(&override_path);
            if path.extension().map(|ext| ext == "py").unwrap_or(false) {
                let mut command = Command::new(python_executable());
                command.arg(&path).arg("--db").arg(db_path);
                return command;
            }
            let mut command = Command::new(&path);
            command.arg("--db").arg(db_path);
            return command;
        }

        if let Some(exe) = bundled_engine_executable(&self.app) {
            let mut command = Command::new(exe);
            command.arg("--db").arg(db_path);
            return command;
        }

        if let Some(script) = find_engine_script() {
            let mut command = Command::new(python_executable());
            command.arg(script).arg("--db").arg(db_path);
            return command;
        }

        let mut command = Command::new(python_executable());
        command.arg("engine/engine_main.py").arg("--db").arg(db_path);
        command
    }

    fn call(&self, method: &str, params: Value) -> Result<Value, String> {
        let mut guard = self.process.lock().map_err(|_| "engine state poisoned".to_string())?;
        if guard.is_none() {
            *guard = Some(self.spawn_process()?);
        }
        let engine = guard.as_mut().ok_or_else(|| "engine unavailable".to_string())?;
        let result = engine.request(method, params);
        match result {
            Ok(value) => Ok(value),
            Err(err) => {
                *guard = None;
                Err(err)
            }
        }
    }
}

impl EngineProcess {
    fn request(&mut self, method: &str, params: Value) -> Result<Value, String> {
        let id = self.next_id;
        self.next_id += 1;
        let request = json!({
            "id": id,
            "method": method,
            "params": params
        });
        let line = serde_json::to_string(&request).map_err(|err| err.to_string())?;
        self.stdin
            .write_all(line.as_bytes())
            .and_then(|_| self.stdin.write_all(b"\n"))
            .and_then(|_| self.stdin.flush())
            .map_err(|err| format!("could not write to Python engine: {err}"))?;

        loop {
            let mut response_line = String::new();
            let read = self
                .stdout
                .read_line(&mut response_line)
                .map_err(|err| format!("could not read from Python engine: {err}"))?;
            if read == 0 {
                let mut hint = String::new();
                if let Some(path) = &self.log_path {
                    let tail = fs::read_to_string(path)
                        .map(|content| {
                            let text = content.trim();
                            let skip = text.chars().count().saturating_sub(600);
                            text.chars().skip(skip).collect::<String>()
                        })
                        .unwrap_or_default();
                    if tail.is_empty() {
                        hint = format!(" (see {})", path.display());
                    } else {
                        hint = format!(" ({}: ...{})", path.display(), tail);
                    }
                }
                return Err(format!("Python engine exited unexpectedly{hint}"));
            }
            if response_line.trim().is_empty() {
                continue;
            }
            let value: Value = serde_json::from_str(&response_line)
                .map_err(|err| format!("invalid engine response: {err}"))?;
            if value.get("id").and_then(|item| item.as_u64()) != Some(id) {
                continue;
            }
            if value.get("stream").and_then(|item| item.as_bool()).unwrap_or(false) {
                let _ = self.app.emit(
                    "engine-stream",
                    json!({
                        "sid": value.get("sid").cloned().unwrap_or(Value::Null),
                        "delta": value.get("delta").cloned().unwrap_or(Value::Null),
                    }),
                );
                continue;
            }
            if value.get("ok").and_then(|item| item.as_bool()).unwrap_or(false) {
                return Ok(value.get("result").cloned().unwrap_or(Value::Null));
            }
            let message = value
                .get("error")
                .and_then(|item| item.as_str())
                .unwrap_or("Python engine returned an error")
                .to_string();
            return Err(message);
        }
    }
}

fn python_executable() -> &'static str {
    if cfg!(windows) {
        "python"
    } else {
        "python3"
    }
}

fn bundled_engine_executable(app: &AppHandle) -> Option<PathBuf> {
    let mut dirs: Vec<PathBuf> = Vec::new();
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            dirs.push(dir.to_path_buf());
        }
    }
    if let Ok(resource_dir) = app.path().resource_dir() {
        dirs.push(resource_dir);
    }
    let names = [
        "chemistry-engine.exe",
        "chemistry-engine",
        "chemistry-engine-x86_64-pc-windows-msvc.exe",
        "chemistry-engine-x86_64-pc-windows-msvc",
        "chemistry-engine-aarch64-apple-darwin",
        "chemistry-engine-x86_64-unknown-linux-gnu",
    ];
    for dir in &dirs {
        for name in names {
            let candidate = dir.join(name);
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

fn find_engine_script() -> Option<PathBuf> {
    let mut starts: Vec<PathBuf> = Vec::new();
    if let Ok(cwd) = std::env::current_dir() {
        starts.push(cwd);
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            starts.push(dir.to_path_buf());
        }
    }
    for start in starts {
        let mut current: Option<&Path> = Some(start.as_path());
        while let Some(dir) = current {
            let candidate = dir.join("engine").join("engine_main.py");
            if candidate.is_file() {
                return Some(candidate);
            }
            current = dir.parent();
        }
    }
    None
}

async fn run_engine_call(manager: Arc<EngineManager>, method: String, params: Value) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || manager.call(&method, params))
        .await
        .map_err(|err| err.to_string())?
}

#[tauri::command]
async fn engine_call(
    state: State<'_, Arc<EngineManager>>,
    method: String,
    params: Value,
) -> Result<Value, String> {
    run_engine_call(state.inner().clone(), method, params).await
}

#[tauri::command]
async fn engine_call_to_path(
    state: State<'_, Arc<EngineManager>>,
    method: String,
    params: Value,
    filename: String,
) -> Result<Value, String> {
    let manager = state.inner().clone();
    let safe_name = Path::new(&filename)
        .file_name()
        .and_then(|name| name.to_str())
        .unwrap_or("export.json")
        .to_string();
    let path = manager.exports_dir().join(safe_name);
    let mut object = match params {
        Value::Object(map) => map,
        _ => Map::new(),
    };
    object.insert("path".to_string(), Value::String(path.to_string_lossy().to_string()));
    run_engine_call(manager, method, Value::Object(object)).await
}

pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            app.manage(Arc::new(EngineManager::new(app.handle().clone())));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![engine_call, engine_call_to_path])
        .run(tauri::generate_context!())
        .expect("error while running Smart Chemistry Lab");
}
