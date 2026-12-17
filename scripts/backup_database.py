"""
Realiza una copia de seguridad consistente de SQLite
y la cifra mediante GPG utilizando AES-256.
"""

import os
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

# Directorio raíz del proyecto.
PROJECT_DIR = Path(__file__).resolve().parents[1]

# Base de datos original.
DATABASE_PATH = PROJECT_DIR / "instance" / "web_personal.db"

# Directorio externo para las copias.
BACKUP_DIR = Path.home() / "backups" / "web-personal"


def create_backup() -> Path:
    """Genera, comprueba y cifra una copia de seguridad SQLite."""

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"No se encuentra la base de datos: {DATABASE_PATH}"
        )

    if shutil.which("gpg") is None:
        raise FileNotFoundError(
            "No se encuentra GPG. Comprueba que está instalado."
        )

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.chmod(0o700)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    encrypted_path = (
        BACKUP_DIR / f"web_personal_{timestamp}.db.gpg"
    )

    # Impedir que se sobrescriba una copia existente.
    if encrypted_path.exists():
        raise FileExistsError(
            f"Ya existe una copia con ese nombre: {encrypted_path}"
        )

    source = None
    destination = None
    temporary_path = None
    encrypted_temp_path = None

    # Los archivos nuevos se crearán sin permisos para otros usuarios.
    previous_umask = os.umask(0o077)

    try:
        # Crear un archivo temporal protegido para SQLite.
        fd, temporary_name = tempfile.mkstemp(
            prefix=".web_personal_",
            suffix=".db",
            dir=BACKUP_DIR
        )

        temporary_path = Path(temporary_name)
        os.close(fd)

        # Conexión a la base de datos original.
        source = sqlite3.connect(DATABASE_PATH)

        # Conexión al archivo temporal.
        destination = sqlite3.connect(temporary_path)

        # Copia consistente mediante la API oficial de SQLite.
        source.backup(destination)

        # Comprobar la integridad de la copia.
        result = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if result is None or result[0] != "ok":
            raise RuntimeError(
                f"La copia no ha superado la comprobación: {result}"
            )

        # Comprobar las tablas de la copia.
        tables = destination.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
            """
        ).fetchall()

        # Cerrar las conexiones antes de cifrar.
        destination.close()
        destination = None

        source.close()
        source = None

        # Preparar una ruta temporal para el archivo cifrado.
        fd, encrypted_temp_name = tempfile.mkstemp(
            prefix=".web_personal_",
            suffix=".gpg",
            dir=BACKUP_DIR
        )

        encrypted_temp_path = Path(encrypted_temp_name)
        os.close(fd)

        # GPG necesita crear el archivo de salida.
        encrypted_temp_path.unlink()

        print("Preparando el cifrado con GPG...")
        print("Introduce y confirma la contraseña cuando GPG lo solicite.")

        # Cifrar mediante AES-256.
        # La contraseña se solicita de forma interactiva.
        subprocess.run(
            [
                "gpg",
                "--symmetric",
                "--cipher-algo",
                "AES256",
                "--output",
                str(encrypted_temp_path),
                str(temporary_path)
            ],
            check=True
        )

        if (
            not encrypted_temp_path.is_file()
            or encrypted_temp_path.stat().st_size == 0
        ):
            raise RuntimeError(
                "GPG no ha generado un archivo cifrado válido."
            )

        # Aplicar permisos restrictivos al archivo cifrado.
        encrypted_temp_path.chmod(0o600)

        # Publicar la copia cifrada con su nombre definitivo.
        encrypted_temp_path.replace(encrypted_path)
        encrypted_temp_path = None

        # Eliminar el archivo temporal sin cifrar.
        temporary_path.unlink()
        temporary_path = None

        print("\nCopia de seguridad creada correctamente.")
        print(f"Ubicación: {encrypted_path}")
        print(f"Tablas encontradas: {len(tables)}")
        print("Integridad SQLite: OK")
        print("Cifrado: GPG / AES-256")

        for table in tables:
            print(f"- {table[0]}")

        return encrypted_path

    except Exception:
        # Eliminar archivos incompletos o temporales.
        for path in (temporary_path, encrypted_temp_path):
            if path is not None and path.exists():
                path.unlink()

        raise

    finally:
        if destination is not None:
            destination.close()

        if source is not None:
            source.close()

        # Restaurar la umask original del proceso.
        os.umask(previous_umask)


if __name__ == "__main__":
    create_backup()
