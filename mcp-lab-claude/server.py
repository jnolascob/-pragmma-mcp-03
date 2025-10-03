import sys
import asyncio
import subprocess
import os
from pathlib import Path
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP

# FORZAR el directorio del proyecto
PROJECT_DIR = Path(__file__).parent.resolve()
os.chdir(PROJECT_DIR)  # Cambiar explícitamente al directorio del proyecto

print(f"[INIT] Directorio del proyecto: {PROJECT_DIR}", file=sys.stderr)
print(f"[INIT] Directorio de trabajo: {os.getcwd()}", file=sys.stderr)

# Inicializar el servidor MCP
mcp = FastMCP("claude-code-tools")


class TestArgs(BaseModel):
    path: str = Field(description="Ruta al archivo o carpeta de tests")


@mcp.tool()
def run_tests(args: TestArgs) -> str:
    """Ejecuta tests con pytest en la ruta especificada"""
    print(f"[run_tests] Ejecutando pytest {args.path}", file=sys.stderr)
    
    test_path = Path(args.path)
    if not test_path.is_absolute():
        test_path = PROJECT_DIR / args.path
    
    if not test_path.exists():
        return f"❌ La ruta '{test_path}' no existe"
    
    try:
        result = subprocess.run(
            ["pytest", str(test_path), "-q", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(PROJECT_DIR)
        )
        output = result.stdout + result.stderr
        return output if output.strip() else "✓ Tests ejecutados correctamente"
    except FileNotFoundError:
        return "❌ pytest no instalado. Ejecuta: pip install pytest"
    except subprocess.TimeoutExpired:
        return "❌ Tests excedieron timeout de 30s"
    except Exception as e:
        return f"❌ Error: {str(e)}"


class DepArgs(BaseModel):
    package: str = Field(description="Nombre del paquete a buscar")


@mcp.tool()
def find_dependency(args: DepArgs) -> str:
    """Busca un paquete específico en requirements.txt"""
    req_file = PROJECT_DIR / "requirements.txt"
    
    print(f"[find_dependency] Buscando '{args.package}' en {req_file}", file=sys.stderr)
    
    if not req_file.exists():
        files = [f.name for f in PROJECT_DIR.glob("*")]
        return (
            f"❌ requirements.txt no encontrado en:\n{PROJECT_DIR}\n\n"
            f"Archivos disponibles: {', '.join(files[:10])}"
        )
    
    try:
        with open(req_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        matches = [
            line.strip() 
            for line in lines 
            if line.strip() and not line.startswith("#") and args.package.lower() in line.lower()
        ]
        
        if matches:
            return "✓ Paquete encontrado:\n" + "\n".join(f"  • {m}" for m in matches)
        else:
            total = len([l for l in lines if l.strip() and not l.startswith("#")])
            return f"✗ '{args.package}' no encontrado (revisados {total} paquetes)"
            
    except Exception as e:
        return f"❌ Error: {str(e)}"


class FormatArgs(BaseModel):
    path: str = Field(description="Ruta al archivo o carpeta a formatear")


@mcp.tool()
def format_code(args: FormatArgs) -> str:
    """Formatea código Python usando Black"""
    format_path = Path(args.path)
    if not format_path.is_absolute():
        format_path = PROJECT_DIR / args.path
    
    if not format_path.exists():
        return f"❌ La ruta '{format_path}' no existe"
    
    try:
        result = subprocess.run(
            ["black", str(format_path), "--quiet"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(PROJECT_DIR)
        )
        
        if result.returncode == 0:
            return f"✓ Código formateado: {format_path.name}"
        else:
            return result.stdout + result.stderr
            
    except FileNotFoundError:
        return "❌ black no instalado. Ejecuta: pip install black"
    except subprocess.TimeoutExpired:
        return "❌ Formateo excedió timeout de 30s"
    except Exception as e:
        return f"❌ Error: {str(e)}"


async def main():
    """Punto de entrada del servidor MCP"""
    print(f"[SERVER] Servidor MCP iniciado desde: {PROJECT_DIR}", file=sys.stderr)
    await mcp.run_stdio_async()


if __name__ == "__main__":
    asyncio.run(main())