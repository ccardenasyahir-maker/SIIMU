"""
Script opcional para convertir las contraseñas en texto plano de dbo.Credenciales
a hashes seguros de Werkzeug (scrypt/pbkdf2).

Uso:
    python scripts/hash_credenciales.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash
import db


def main():
    with db.conexion() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, Usuario, [Contraseña] FROM dbo.Credenciales")
        filas = cur.fetchall()

        actualizadas = 0
        for cid, usuario, clave in filas:
            if clave and clave.startswith(("scrypt:", "pbkdf2:", "argon2:")):
                continue
            clave_hash = generate_password_hash(clave or "")
            cur.execute(
                "UPDATE dbo.Credenciales SET [Contraseña] = ? WHERE id = ?",
                (clave_hash, cid),
            )
            actualizadas += 1
            print(f"Contraseña hasheada para: {usuario}")

        conn.commit()
        print(f"Listo. Credenciales actualizadas: {actualizadas} de {len(filas)}.")


if __name__ == "__main__":
    main()
