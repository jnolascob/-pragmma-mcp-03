import sys
import asyncio
import subprocess
import os
import json
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP

# FORZAR el directorio del proyecto
PROJECT_DIR = Path(__file__).parent.resolve()
os.chdir(PROJECT_DIR)

print(f"[INIT] Directorio del proyecto: {PROJECT_DIR}", file=sys.stderr)
print(f"[INIT] Python: {sys.executable}", file=sys.stderr)

# Inicializar el servidor MCP
mcp = FastMCP("claude-code-tools")


# ============================================================================
# TOOLS (Herramientas - Claude las ejecuta)
# ============================================================================

class TestArgs(BaseModel):
    path: str = Field(description="Ruta al archivo o carpeta de tests")


@mcp.tool()
def run_tests(args: TestArgs) -> str:
    """Ejecuta tests con pytest en la ruta especificada"""
    print(f"[run_tests] Path: {args.path}", file=sys.stderr)
    
    test_path = Path(args.path)
    if not test_path.is_absolute():
        test_path = PROJECT_DIR / args.path
    
    if not test_path.exists():
        return f"❌ La ruta no existe: {test_path}"
    
    try:
        result = subprocess.run(
            ["pytest", str(test_path), "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(PROJECT_DIR)
        )
        output = result.stdout + result.stderr
        return output if output.strip() else "✓ Tests ejecutados correctamente"
    except FileNotFoundError:
        return "❌ pytest no instalado. Ejecuta: pip install pytest"
    except Exception as e:
        return f"❌ Error: {str(e)}"


class DepArgs(BaseModel):
    package: str = Field(description="Nombre del paquete a buscar")


@mcp.tool()
def find_dependency(args: DepArgs) -> str:
    """Busca un paquete específico en requirements.txt"""
    req_file = PROJECT_DIR / "requirements.txt"
    
    if not req_file.exists():
        return f"❌ requirements.txt no encontrado"
    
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
            return f"✗ '{args.package}' no encontrado"
            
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
        return f"❌ La ruta no existe: {format_path}"
    
    try:
        result = subprocess.run(
            ["black", str(format_path), "--quiet"],
            capture_output=True,
            text=True,
            timeout=30
        )
        return f"✓ Código formateado: {format_path.name}"
    except FileNotFoundError:
        return "❌ black no instalado. Ejecuta: pip install black"
    except Exception as e:
        return f"❌ Error: {str(e)}"


class GitLogArgs(BaseModel):
    limit: int = Field(default=10, description="Número de commits a mostrar")


@mcp.tool()
def get_git_log(args: GitLogArgs) -> str:
    """Obtiene el historial de commits de Git"""
    try:
        result = subprocess.run(
            ["git", "log", f"-{args.limit}", "--pretty=format:%h - %an, %ar : %s"],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=str(PROJECT_DIR)
        )
        
        if result.returncode == 0 and result.stdout:
            return f"📜 Últimos {args.limit} commits:\n\n{result.stdout}"
        else:
            return "⚠️ No es un repositorio Git o no hay commits"
    except FileNotFoundError:
        return "❌ Git no está instalado"
    except Exception as e:
        return f"❌ Error: {str(e)}"


# ============================================================================
# RESOURCES (Recursos - Claude los lee)
# ============================================================================

@mcp.resource("config://project")
def get_project_config() -> str:
    """Devuelve la configuración del proyecto"""
    config = {
        "project_name": "mcp-lab-claude",
        "project_dir": str(PROJECT_DIR),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "timestamp": datetime.now().isoformat()
    }
    return json.dumps(config, indent=2)


@mcp.resource("file://requirements.txt")
def get_requirements() -> str:
    """Devuelve el contenido completo de requirements.txt"""
    req_file = PROJECT_DIR / "requirements.txt"
    
    if not req_file.exists():
        return "❌ requirements.txt no encontrado"
    
    try:
        with open(req_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Agregar metadatos
        lines = [l for l in content.split("\n") if l.strip() and not l.startswith("#")]
        header = f"# Dependencias del proyecto ({len(lines)} paquetes)\n"
        header += f"# Última modificación: {datetime.fromtimestamp(req_file.stat().st_mtime).isoformat()}\n\n"
        
        return header + content
    except Exception as e:
        return f"❌ Error leyendo requirements.txt: {str(e)}"


@mcp.resource("docs://project-structure")
def get_project_structure() -> str:
    """Devuelve la estructura de archivos del proyecto"""
    
    def build_tree(directory: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0) -> str:
        if current_depth >= max_depth:
            return ""
        
        tree = ""
        try:
            items = sorted(directory.iterdir(), key=lambda x: (not x.is_dir(), x.name))
            
            for i, item in enumerate(items):
                # Ignorar archivos/carpetas ocultos y __pycache__
                if item.name.startswith('.') or item.name == '__pycache__':
                    continue
                
                is_last = i == len(items) - 1
                connector = "└── " if is_last else "├── "
                tree += f"{prefix}{connector}{item.name}\n"
                
                if item.is_dir():
                    extension = "    " if is_last else "│   "
                    tree += build_tree(item, prefix + extension, max_depth, current_depth + 1)
        except PermissionError:
            pass
        
        return tree
    
    structure = f"📁 Estructura del proyecto: {PROJECT_DIR.name}\n\n"
    structure += build_tree(PROJECT_DIR)
    return structure


@mcp.resource("test://coverage-report")
def get_test_coverage() -> str:
    """Devuelve un reporte de cobertura de tests"""
    
    # Contar archivos de test
    test_files = list((PROJECT_DIR / "tests").glob("test_*.py")) if (PROJECT_DIR / "tests").exists() else []
    src_files = list((PROJECT_DIR / "src").glob("*.py")) if (PROJECT_DIR / "src").exists() else []
    
    report = "📊 Reporte de Tests\n\n"
    report += f"Archivos de test: {len(test_files)}\n"
    report += f"Archivos fuente: {len(src_files)}\n\n"
    
    if test_files:
        report += "Tests encontrados:\n"
        for tf in test_files:
            report += f"  • {tf.name}\n"
    else:
        report += "⚠️ No se encontraron archivos de test\n"
    
    return report


@mcp.resource("logs://recent-activity")
def get_recent_activity() -> str:
    """Devuelve actividad reciente del proyecto"""
    
    activity = "📈 Actividad Reciente\n\n"
    
    # Archivos modificados recientemente
    recent_files = []
    for ext in ['*.py', '*.txt', '*.json', '*.md']:
        files = list(PROJECT_DIR.glob(ext))
        for f in files:
            if not f.name.startswith('.'):
                recent_files.append((f, f.stat().st_mtime))
    
    recent_files.sort(key=lambda x: x[1], reverse=True)
    
    activity += "Últimos archivos modificados:\n"
    for file, mtime in recent_files[:10]:
        mod_time = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        activity += f"  • {file.name} - {mod_time}\n"
    
    return activity


# ============================================================================
# PROMPTS (Plantillas - El usuario las invoca)
# ============================================================================

@mcp.prompt()
def code_review_prompt() -> str:
    """Plantilla para revisar código del proyecto"""
    return """Por favor, realiza una revisión de código del proyecto siguiendo estos pasos:

1. **Estructura del Proyecto**: Lee la estructura usando el resource `docs://project-structure`
2. **Dependencias**: Revisa `file://requirements.txt` para ver las dependencias
3. **Tests**: Ejecuta `run_tests` en la carpeta `tests/`
4. **Estilo de Código**: Usa `format_code` para verificar el formateo

Proporciona un análisis detallado de:
- ✅ Aspectos positivos
- ⚠️ Áreas de mejora
- 🐛 Posibles bugs o code smells
- 📚 Sugerencias de mejores prácticas

Enfócate en calidad, mantenibilidad y testing."""


@mcp.prompt()
def setup_new_feature_prompt() -> str:
    """Plantilla para configurar una nueva funcionalidad"""
    return """Voy a crear una nueva funcionalidad en el proyecto. Ayúdame con:

1. **Análisis del Proyecto Actual**:
   - Revisa la estructura actual con `docs://project-structure`
   - Verifica dependencias en `file://requirements.txt`
   - Consulta la configuración con `config://project`

2. **Planificación**:
   - Dime qué archivos necesito crear
   - Qué dependencias podría necesitar agregar
   - Cómo estructurar los tests

3. **Implementación**:
   - Genera el código necesario
   - Crea los tests correspondientes
   - Actualiza la documentación si es necesario

4. **Verificación**:
   - Ejecuta los tests con `run_tests`
   - Formatea el código con `format_code`

Por favor, pregúntame qué funcionalidad quiero implementar."""


@mcp.prompt()
def debug_tests_prompt() -> str:
    """Plantilla para depurar tests fallidos"""
    return """Hay tests fallando en el proyecto. Ayúdame a depurarlos:

1. **Ejecutar Tests**: Usa `run_tests` en `tests/` para ver qué está fallando

2. **Analizar Errores**:
   - Identifica los tests específicos que fallan
   - Analiza los mensajes de error
   - Revisa el traceback

3. **Revisar Código**:
   - Examina los archivos de test relevantes
   - Verifica la implementación en `src/`
   - Busca inconsistencias

4. **Proponer Soluciones**:
   - Sugiere correcciones específicas
   - Explica por qué están fallando
   - Proporciona código corregido

5. **Verificar**: Después de las correcciones, vuelve a ejecutar los tests."""


@mcp.prompt()
def project_health_check_prompt() -> str:
    """Plantilla para verificar la salud del proyecto"""
    return """Realiza un chequeo completo de salud del proyecto:

1. **Configuración**:
   - Lee `config://project` para ver la configuración
   - Revisa `file://requirements.txt` para dependencias

2. **Estructura**:
   - Examina `docs://project-structure`
   - Verifica que tenga una estructura organizada

3. **Testing**:
   - Consulta `test://coverage-report`
   - Ejecuta `run_tests` en toda la suite
   - Evalúa la cobertura de tests

4. **Código**:
   - Usa `format_code` para verificar el estilo
   - Revisa actividad reciente con `logs://recent-activity`

5. **Control de Versiones**:
   - Consulta `get_git_log` para ver commits recientes

Genera un informe resumido con:
- 🟢 Estado general
- 📊 Métricas clave
- ⚠️ Advertencias
- 🔧 Recomendaciones de mejora"""


@mcp.prompt()
def refactor_code_prompt() -> str:
    """Plantilla para refactorizar código"""
    return """Voy a refactorizar código del proyecto. Sígueme en este proceso:

1. **Análisis Previo**:
   - Lee la estructura con `docs://project-structure`
   - Ejecuta tests actuales con `run_tests` para establecer baseline
   - Revisa actividad reciente: `logs://recent-activity`

2. **Identificar Código a Refactorizar**:
   - Pregúntame qué archivo o función quiero refactorizar
   - Analiza el código actual
   - Identifica code smells o áreas de mejora

3. **Proponer Refactorización**:
   - Explica qué cambios harás
   - Por qué mejoran el código
   - Impacto en otras partes del sistema

4. **Implementar**:
   - Proporciona el código refactorizado
   - Asegura que los tests existentes sigan pasando
   - Agrega nuevos tests si es necesario

5. **Verificación**:
   - Ejecuta `run_tests` para confirmar que todo funciona
   - Usa `format_code` para mantener el estilo
   - Compara antes/después

Enfócate en: legibilidad, mantenibilidad, y rendimiento."""


# ============================================================================
# SERVIDOR
# ============================================================================

async def main():
    """Punto de entrada del servidor MCP"""
    print(f"[SERVER] Servidor MCP iniciado", file=sys.stderr)
    print(f"[SERVER] Tools: 5", file=sys.stderr)
    print(f"[SERVER] Resources: 5", file=sys.stderr)
    print(f"[SERVER] Prompts: 5", file=sys.stderr)
    await mcp.run_stdio_async()


if __name__ == "__main__":
    asyncio.run(main())