"""Kiểm tra môi trường: python check_env.py"""
import importlib
import shutil
import subprocess
import sys

print("Python:", sys.version.split()[0], "(khuyến nghị 3.11)")
for m in ["numpy", "pandas", "sklearn", "joblib", "fastapi", "uvicorn", "requests",
          "psycopg2", "onnx", "onnxruntime", "pytest"]:
    try:
        importlib.import_module(m); print(f"[OK   ] {m}")
    except Exception as e:
        print(f"[THIEU] {m} -> {type(e).__name__}")
for name, cmd in [("git", ["git", "--version"]), ("docker", ["docker", "--version"])]:
    if shutil.which(cmd[0]):
        out = subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        print(f"[OK   ] {name}: {out}")
    else:
        print(f"[THIEU] {name}")
