// server.ts
import { spawn } from "bun";

console.log("Iniciando Terminal Cuantitativa...");

// 1. Levantamos el Backend (FastAPI)
// Asegúrate de tener uvicorn instalado: pip install uvicorn fastapi
const apiProcess = spawn(["python3", "-m", "uvicorn", "main:app", "--port", "8000", "--reload"], {
  stdout: "inherit",
  stderr: "inherit",
});

// 2. Levantamos el Frontend (Streamlit)
const uiProcess = spawn(["streamlit", "run", "app.py"], {
  stdout: "inherit",
  stderr: "inherit",
});

// Monitoreo
process.on("SIGINT", () => {
  apiProcess.kill();
  uiProcess.kill();
  process.exit();
});