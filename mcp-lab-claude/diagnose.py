import os
import sys
from pathlib import Path

print("=" * 60)
print("DIAGNÓSTICO DE RUTAS MCP")
print("=" * 60)

print("\n1. INFORMACIÓN DEL SCRIPT:")
print(f"   __file__: {__file__}")
print(f"   Directorio del script: {Path(__file__).parent.resolve()}")

print("\n2. DIRECTORIO DE TRABAJO ACTUAL:")
print(f"   os.getcwd(): {os.getcwd()}")

print("\n3. PYTHON:")
print(f"   sys.executable: {sys.executable}")

print("\n4. ARCHIVOS EN DIRECTORIO ACTUAL (os.getcwd()):")
try:
    files = sorted(os.listdir(os.getcwd()))
    for f in files:
        full_path = os.path.join(os.getcwd(), f)
        ftype = "DIR" if os.path.isdir(full_path) else "FILE"
        print(f"   [{ftype}] {f}")
except Exception as e:
    print(f"   Error: {e}")

print("\n5. VERIFICACIÓN DE requirements.txt EN CWD:")
req_cwd = os.path.join(os.getcwd(), "requirements.txt")
print(f"   Ruta: {req_cwd}")
print(f"   ¿Existe? {os.path.exists(req_cwd)}")

if os.path.exists(req_cwd):
    try:
        with open(req_cwd, "r") as f:
            lines = f.readlines()
        print(f"   Líneas: {len(lines)}")
        print(f"   Primeras 3 líneas:")
        for line in lines[:3]:
            print(f"      {line.strip()}")
    except Exception as e:
        print(f"   Error al leer: {e}")

print("\n6. VERIFICACIÓN DE requirements.txt EN DIRECTORIO DEL SCRIPT:")
script_dir = Path(__file__).parent.resolve()
req_script = script_dir / "requirements.txt"
print(f"   Ruta: {req_script}")
print(f"   ¿Existe? {req_script.exists()}")

if req_script.exists():
    try:
        with open(req_script, "r") as f:
            lines = f.readlines()
        print(f"   Líneas: {len(lines)}")
    except Exception as e:
        print(f"   Error al leer: {e}")

print("\n7. VARIABLES DE ENTORNO:")
print(f"   HOME: {os.environ.get('HOME', 'NO DEFINIDO')}")
print(f"   PWD: {os.environ.get('PWD', 'NO DEFINIDO')}")

print("=" * 60)