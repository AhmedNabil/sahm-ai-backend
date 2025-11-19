#!/usr/bin/env python3
"""
Command-line scripts for AI Agents project.
These can be run using: uv run <command>
"""

import os
import subprocess
import sys


def migrate():
    """Run database migrations."""
    print("🔄 Running database migrations...")
    result = subprocess.run(["alembic", "upgrade", "head"])
    if result.returncode == 0:
        print("✅ Database migrations completed successfully!")
    sys.exit(result.returncode)


def serve():
    """Start the FastAPI server."""
    print("🚀 Starting FastAPI server...")

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("RELOAD", "false").lower() == "true"
    workers = int(os.getenv("WORKERS", "1"))

    args = [
        "uvicorn",
        "src.main:app",
        "--host",
        host,
        "--port",
        str(port),
    ]

    if reload:
        args.append("--reload")
    elif workers > 1:
        args.extend(["--workers", str(workers)])

    print(f"📡 Server will run on http://{host}:{port}")
    print(f"Command: {' '.join(args)}")
    print()

    result = subprocess.run(args)
    sys.exit(result.returncode)


def worker():
    """Start the LiveKit voice agent worker."""
    print("🎙️ Starting LiveKit Voice Agent Worker...")

    # Check environment variables
    livekit_url = os.getenv("LIVEKIT_URL")
    livekit_key = os.getenv("LIVEKIT_API_KEY")
    livekit_secret = os.getenv("LIVEKIT_API_SECRET")

    if not livekit_url:
        print("⚠️  Warning: LIVEKIT_URL not set")
    if not livekit_key:
        print("⚠️  Warning: LIVEKIT_API_KEY not set")
    if not livekit_secret:
        print("⚠️  Warning: LIVEKIT_API_SECRET not set")

    print(f"🔗 LiveKit URL: {livekit_url}")
    print()

    result = subprocess.run([sys.executable, "-m", "src.agents.livekit.worker", "dev"])
    sys.exit(result.returncode)


def dev():
    """Start development server with API and worker running concurrently."""
    import signal
    import time

    print("🔧 Starting development environment...")
    print()

    # Run migrations first
    print("🔄 Running migrations...")
    result = subprocess.run(["alembic", "upgrade", "head"])
    if result.returncode != 0:
        sys.exit(result.returncode)

    print()
    print("� Starting API server and LiveKit worker...")
    print()

    processes = []

    def cleanup(signum=None, frame=None):
        """Cleanup function to terminate all processes."""
        print()
        print("🛑 Stopping all services...")
        for proc in processes:
            if proc.poll() is None:  # Process is still running
                proc.terminate()

        # Wait for processes to terminate
        time.sleep(1)
        for proc in processes:
            if proc.poll() is None:
                proc.kill()

        sys.exit(0)

    # Register signal handlers
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    try:
        # Start API server
        print("🌐 Starting API server...")
        api_process = subprocess.Popen(
            [
                "uvicorn",
                "src.main:app",
                "--host",
                "0.0.0.0",
                "--port",
                "8000",
                "--reload",
            ]
        )
        processes.append(api_process)

        # Give API server time to start
        time.sleep(2)

        # Start LiveKit worker
        print("🎙️ Starting LiveKit worker...")
        worker_process = subprocess.Popen(
            [sys.executable, "-m", "src.agents.livekit.worker", "dev"]
        )
        processes.append(worker_process)

        print()
        print("✅ All services started!")
        print(f"   API Server PID: {api_process.pid}")
        print(f"   Worker PID: {worker_process.pid}")
        print()
        print("Press Ctrl+C to stop all services")
        print()

        # Wait for any process to exit
        while True:
            for proc in processes:
                if proc.poll() is not None:
                    # A process has exited
                    print(f"⚠️  Process {proc.pid} exited with code {proc.returncode}")
                    cleanup()
            time.sleep(1)

    except KeyboardInterrupt:
        cleanup()
    except Exception as e:
        print(f"❌ Error: {e}")
        cleanup()


if __name__ == "__main__":
    # Allow running as: python -m scripts.commands <command>
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m scripts.commands <migrate|serve|worker|dev>")
        sys.exit(1)

    command = sys.argv[1]
    commands = {
        "migrate": migrate,
        "serve": serve,
        "worker": worker,
        "dev": dev,
    }

    if command in commands:
        commands[command]()
    else:
        print(f"Unknown command: {command}")
        print(f"Available commands: {', '.join(commands.keys())}")
        sys.exit(1)
