"""
Realiza una prueba de restauración de una copia de seguridad
SQLite cifrada con GPG en una ubicación independiente.
"""

import argparse
import os
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

# Directorio donde se guardarán las restauraciones de prueba.
RESTORE_DIR = (
    Path.home() / "restore-test" / "web-personal"
)


def get_tables(connection: sqlite3.Connection) -> list[str]:
    """Devuelve las tablas de usuario de la base de datos."""

    return [
        row[0]
        for row in connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()
    ]


def get_row_counts(connection: sqlite3.Connection, tables: list[str]) -> dict[str, int]:
    """Obtiene el número de registros de cada tabla."""

    counts = {}

    for table in tables:
        # Escapar el identificador de tabla.
        safe_table = '"' + table.replace('"', '""') + '"'

        counts[table] = connection.execute(
            f"SELECT COUNT(*) FROM {safe_table}"
        ).fetchone()[0]

    return counts


def restore_backup(backup_path: Path) -> Path:
    """Descifra y restaura una copia sin modificar el archivo original."""

    if not backup_path.is_file():
        raise FileNotFoundError(
            f"No se encuentra la copia: {backup_path}"
        )

    if backup_path.suffix != ".gpg":
        raise ValueError(
            "La copia debe ser un archivo cifrado con extensión .gpg."
        )

    if shutil.which("gpg") is None:
        raise FileNotFoundError(
            "No se encuentra GPG. Comprueba que está instalado."
        )

    RESTORE_DIR.mkdir(parents=True, exist_ok=True)
    RESTORE_DIR.chmod(0o700)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    restored_path = (
        RESTORE_DIR / f"restored_{timestamp}.db"
    )

    source = None
    destination = None
    decrypted_path = None
    restoration_completed = False

    previous_umask = os.umask(0o077)

    try:
        # Crear un archivo temporal protegido para el descifrado.
        fd, decrypted_name = tempfile.mkstemp(
            prefix=".decrypted_",
            suffix=".db",
            dir=RESTORE_DIR
        )

        decrypted_path = Path(decrypted_name)

        # Descifrar con GPG.
        # La contraseña se solicita de forma interactiva.
        print("Preparando el descifrado con GPG...")
        print("Introduce la contraseña cuando GPG lo solicite.")

        with os.fdopen(fd, "wb") as decrypted_file:
            subprocess.run(
                [
                    "gpg",
                    "--decrypt",
                    str(backup_path.resolve())
                ],
                stdout=decrypted_file,
                check=True
            )

        if (
            not decrypted_path.is_file()
            or decrypted_path.stat().st_size == 0
        ):
            raise RuntimeError(
                "GPG no ha generado una base de datos descifrada válida."
            )

        # Abrir la copia descifrada en modo de solo lectura.
        source_uri = (
            decrypted_path.resolve().as_uri() + "?mode=ro"
        )

        source = sqlite3.connect(
            source_uri,
            uri=True
        )

        # Crear un archivo independiente para la restauración.
        fd, restored_name = tempfile.mkstemp(
            prefix="restored_",
            suffix=".db",
            dir=RESTORE_DIR
        )

        restored_path = Path(restored_name)
        os.close(fd)

        destination = sqlite3.connect(restored_path)

        # Restaurar mediante la API oficial de SQLite.
        source.backup(destination)

        # Comprobar la integridad de la restauración.
        integrity = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if integrity is None or integrity[0] != "ok":
            raise RuntimeError(
                f"Error de integridad: {integrity}"
            )

        # Comparar las tablas de origen y destino.
        source_tables = get_tables(source)
        restored_tables = get_tables(destination)

        if source_tables != restored_tables:
            raise RuntimeError(
                "Las tablas de la restauración no coinciden."
            )

        # Comparar los registros de todas las tablas.
        source_counts = get_row_counts(
            source,
            source_tables
        )

        restored_counts = get_row_counts(
            destination,
            restored_tables
        )

        if source_counts != restored_counts:
            raise RuntimeError(
                "Los registros de la restauración no coinciden."
            )

        restoration_completed = True

        print("\nRestauración de prueba completada correctamente.")
        print(f"Archivo restaurado: {restored_path}")
        print("Integridad: OK")
        print("Tablas y registros: coinciden con la copia original.")

        for table, count in restored_counts.items():
            print(f"- {table}: {count} registros")

        return restored_path

    finally:
        if destination is not None:
            destination.close()

        if source is not None:
            source.close()

        # El archivo descifrado nunca se conserva.
        if decrypted_path is not None and decrypted_path.exists():
            decrypted_path.unlink()

        # Si la restauración falla, eliminar el archivo incompleto.
        if not restoration_completed and restored_path.exists():
            restored_path.unlink()

        os.umask(previous_umask)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Prueba la restauración de una copia SQLite cifrada con GPG."
        )
    )

    parser.add_argument(
        "backup",
        type=Path,
        help="Ruta del archivo cifrado de copia de seguridad (.gpg)."
    )

    args = parser.parse_args()

    try:
        restore_backup(args.backup.resolve())
    except Exception as error:  # noqa: BLE001
        print(f"ERROR: {error}")
        raise SystemExit(1)
