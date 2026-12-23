"""
Actualiza las estadísticas de código fuente mediante GitHub Linguist.
"""

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

# ------------------------------------------------------------
# RUTAS
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ------------------------------------------------------------
# COLORES DE LENGUAJES
# ------------------------------------------------------------

# Colores habituales de GitHub Linguist.
# Los lenguajes no incluidos utilizarán el estilo neutro de la web.

LANGUAGE_COLORS = {
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "JavaScript": "#f1e05a",
    "Shell": "#89e051",
    "SQL": "#e38c00",
    "JSON": "#292929",
    "Markdown": "#083fa1",
    "YAML": "#cb171e",
}


# ------------------------------------------------------------
# FUNCIONES AUXILIARES
# ------------------------------------------------------------

def run_linguist(*arguments: str) -> dict:
    """Ejecuta GitHub Linguist y devuelve su salida JSON."""

    try:
        result = subprocess.run(
            ["github-linguist", *arguments],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True
        )

    except FileNotFoundError as error:
        raise RuntimeError(
            "No se ha encontrado el comando github-linguist. "
            "Comprueba que GitHub Linguist está instalado."
        ) from error

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"GitHub Linguist ha fallado: {error.stderr.strip()}"
        ) from error

    try:
        return json.loads(result.stdout)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            "GitHub Linguist no ha devuelto un JSON válido."
        ) from error


def is_test_file(file_path: str | Path) -> bool:
    """Determina si un archivo pertenece a la suite de pruebas."""

    path = Path(file_path)
    parts = {part.lower() for part in path.parts}
    filename = path.name.lower()

    return (
        "tests" in parts
        or filename.startswith("test_")
        or filename.endswith("_test.py")
    )


def get_file_sloc(file_path: str) -> tuple[str, int] | None:
    """Obtiene el SLOC de un archivo individual."""

    result = run_linguist("--json", file_path)

    file_data = result.get(file_path)

    if not isinstance(file_data, dict):
        raise TypeError(
            f"Las estadísticas de {file_path} no tienen el formato esperado."
        )

    # No contabilizar archivos generados, externos o binarios.
    if (
        file_data.get("type") != "Text"
        or file_data.get("generated")
        or file_data.get("vendored")
    ):
        return None

    language = file_data.get("language")

    if not language:
        return None

    sloc = file_data.get("sloc")

    if not isinstance(sloc, int) or sloc < 0:
        raise RuntimeError(
            f"El SLOC de {file_path} no es válido."
        )

    return language, sloc


# ------------------------------------------------------------
# ACTUALIZACIÓN DE ESTADÍSTICAS
# ------------------------------------------------------------

def update_code_stats() -> None:
    """Analiza el repositorio y actualiza las estadísticas en SQLite."""

    from app import create_app
    from app.extensions import db
    from app.models import CodeStat

    print("Analizando el repositorio con GitHub Linguist...")

    repository_stats = run_linguist(
        "--breakdown",
        "--json"
    )

    language_stats = defaultdict(
        lambda: {
            "bytes": 0,
            "sloc": 0,
            "test_sloc": 0,
        }
    )

    for repository_language, details in repository_stats.items():

        files = details.get("files", [])
        language_stats[repository_language]["bytes"] = details.get(
            "size", 0
        )

        for file_path in files:

            file_sloc = get_file_sloc(file_path)

            if file_sloc is None:
                continue

            detected_language, sloc = file_sloc

            stats = language_stats[detected_language]

            stats["sloc"] += sloc

            if is_test_file(file_path):
                stats["test_sloc"] += sloc

    if not language_stats:
        raise RuntimeError(
            "No se han encontrado estadísticas de código."
        )

    # Comprobar que los resultados no contienen valores negativos.
    for language, stats in language_stats.items():
        if any(value < 0 for value in stats.values()):
            raise RuntimeError(
                f"Se han encontrado estadísticas no válidas para {language}."
            )

        if stats["test_sloc"] > stats["sloc"]:
            raise RuntimeError(
                f"El SLOC de pruebas supera el total en {language}."
            )

    # --------------------------------------------------------
    # GUARDAR EN LA BASE DE DATOS
    # --------------------------------------------------------

    app = create_app()

    with app.app_context():

        try:
            db.session.query(CodeStat).delete(
                synchronize_session=False
            )

            for language, stats in language_stats.items():

                code_stat = CodeStat(
                    name=language, # pyright: ignore[reportCallIssue]
                    bytes=stats["bytes"], # pyright: ignore[reportCallIssue]
                    sloc=stats["sloc"], # pyright: ignore[reportCallIssue]
                    test_sloc=stats["test_sloc"], # pyright: ignore[reportCallIssue]
                    color=LANGUAGE_COLORS.get(language) # pyright: ignore[reportCallIssue]
                )

                db.session.add(code_stat)

            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

    # --------------------------------------------------------
    # RESUMEN
    # --------------------------------------------------------

    total_bytes = sum(
        stats["bytes"] for stats in language_stats.values()
    )

    total_sloc = sum(
        stats["sloc"] for stats in language_stats.values()
    )

    total_test_sloc = sum(
        stats["test_sloc"] for stats in language_stats.values()
    )

    print("\nEstadísticas actualizadas correctamente.")
    print("----------------------------------------")

    for language, stats in sorted(
        language_stats.items(),
        key=lambda item: item[1]["bytes"],
        reverse=True
    ):
        percentage = (
            stats["bytes"] / total_bytes * 100
            if total_bytes else 0
        )

        print(
            f"{language}: "
            f"{stats['sloc']} SLOC "
            f"({stats['test_sloc']} de pruebas), "
            f"{percentage:.1f}%"
        )

    print("----------------------------------------")
    print(f"Bytes totales: {total_bytes}")
    print(f"SLOC totales: {total_sloc}")
    print(f"SLOC de pruebas: {total_test_sloc}")
    print(f"SLOC de aplicación: {total_sloc - total_test_sloc}")


if __name__ == "__main__":
    try:
        update_code_stats()

    except Exception as error:  # noqa: BLE001
        print(
            f"\nError al actualizar las estadísticas: {error}",
            file=sys.stderr
        )
        sys.exit(1)
