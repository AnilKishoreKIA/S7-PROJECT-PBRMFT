const { spawn } = require("node:child_process");
const net = require("node:net");
const http = require("node:http");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const isWindows = process.platform === "win32";
const fs = require("node:fs");

const pythonCandidates = isWindows
  ? [path.join(root, "backend", "venv", "Scripts", "python.exe"), path.join(root, "backend", ".venv", "Scripts", "python.exe")]
  : [path.join(root, "backend", ".venv", "bin", "python"), path.join(root, "backend", "venv", "bin", "python")];

function ensureBackendPython() {
  const existing = pythonCandidates.find((candidate) => fs.existsSync(candidate));
  if (existing) {
    return existing;
  }

  const { execFileSync } = require("node:child_process");
  const venvDir = path.join(root, "backend", ".venv");
  const systemPython = isWindows ? "python" : "python3";

  console.log("[setup] Creating Python virtual environment...");
  execFileSync(systemPython, ["-m", "venv", venvDir], { stdio: "inherit" });

  const venvPython = isWindows ? path.join(venvDir, "Scripts", "python.exe") : path.join(venvDir, "bin", "python");

  console.log("[setup] Installing backend requirements...");
  execFileSync(venvPython, ["-m", "pip", "install", "-r", path.join(root, "backend", "requirements.txt")], {
    stdio: "inherit",
  });

  return venvPython;
}

const backendPython = ensureBackendPython();
const backendPythonPath = [path.join(root, "backend"), path.join(root, "backend", "services")].join(path.delimiter);
const viteBin = path.join(root, "frontend", "node_modules", "vite", "bin", "vite.js");

function getAvailablePort(startPort, maxAttempts = 20) {
  return new Promise((resolve, reject) => {
    const attemptPort = (port, attemptsLeft) => {
      const server = net.createServer();

      server.once("error", (error) => {
        if (error.code === "EADDRINUSE" && attemptsLeft > 0) {
          attemptPort(port + 1, attemptsLeft - 1);
        } else {
          reject(error);
        }
      });

      server.once("listening", () => {
        const address = server.address();
        server.close(() => resolve(address.port));
      });

      server.listen(port, "127.0.0.1");
    };

    attemptPort(startPort, maxAttempts);
  });
}

function waitForBackend(url, timeoutMs = 10000) {
  return new Promise((resolve, reject) => {
    const deadline = Date.now() + timeoutMs;

    const check = () => {
      http
        .get(url, (res) => {
          res.destroy();
          resolve();
        })
        .on("error", (err) => {
          if (Date.now() >= deadline) {
            reject(new Error(`Backend did not start in time: ${err.message}`));
          } else {
            setTimeout(check, 250);
          }
        });
    };

    check();
  });
}

async function start() {
  const backendPort = await getAvailablePort(8001);
  const requestedFrontendPort = Number(process.env.FRONTEND_PORT || process.env.DEV_PORT || 3000);
  const frontendPort = await getAvailablePort(Number.isFinite(requestedFrontendPort) ? requestedFrontendPort : 3000);
  const backendUrl = `http://127.0.0.1:${backendPort}`;
  const processes = [
    {
      name: "backend",
      command: backendPython,
      args: ["-m", "uvicorn", "app:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", String(backendPort)],
      env: { ...process.env, PORT: String(backendPort), VITE_API_PROXY_TARGET: backendUrl, PYTHONPATH: backendPythonPath },
    },
    {
      name: "frontend",
      command: process.execPath,
      args: [viteBin, "--host", "0.0.0.0", "--port", frontendPort],
      cwd: path.join(root, "frontend"),
      env: { ...process.env, VITE_API_PROXY_TARGET: backendUrl },
    },
  ];

  const children = [];
  let shuttingDown = false;

  function stopAll(exitCode = 0) {
  if (shuttingDown) {
    return;
  }

  shuttingDown = true;

  for (const child of children) {
    if (!child.killed) {
      child.kill();
    }
  }

  process.exit(exitCode);
}

  for (const processConfig of processes) {
    const child = spawn(processConfig.command, processConfig.args, {
      cwd: processConfig.cwd || root,
      env: processConfig.env || process.env,
      shell: false,
      stdio: "inherit",
    });

    children.push(child);

    child.on("error", (error) => {
      console.error(`[${processConfig.name}] ${error.message}`);
      stopAll(1);
    });

    child.on("exit", (code) => {
      if (!shuttingDown) {
        console.error(`[${processConfig.name}] exited with code ${code}`);
        stopAll(code || 1);
      }
    });
  }

  try {
    await waitForBackend(`${backendUrl}/`);
    console.log(`Backend ready at http://127.0.0.1:${backendPort}`);
  } catch (error) {
    console.error(error.message);
    stopAll(1);
    return;
  }

  console.log(`Backend:  http://127.0.0.1:${backendPort}`);
  console.log(`Frontend: http://127.0.0.1:${frontendPort}`);
  console.log("Press Ctrl+C to stop both servers.");

  process.on("SIGINT", () => stopAll(0));
  process.on("SIGTERM", () => stopAll(0));
}

start().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
