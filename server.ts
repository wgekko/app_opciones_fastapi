// server.ts
import { spawn } from "bun";

console.log(" Iniciando la Terminal Cuantitativa desde Bun...");

// Levantamos el proceso de Streamlit a través de Bun
const process = spawn(["streamlit", "run", "app.py"], {
  stdout: "inherit", // Muestra los logs de Streamlit en la consola de Bun
  stderr: "inherit",
});

// Monitoreamos si el proceso se cierra
process.exited.then((code) => {
  console.log(`\n  El servidor de Streamlit se detuvo con el código: ${code}`);
});