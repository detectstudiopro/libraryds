#!/usr/bin/env python3
# LibraryDS — crear el usuario administrador (patrón crear_usuario.py de SkateDS).
#
# Uso:
#   python3 crear_admin.py <usuario> <contraseña> [email]
#
# El almacén de usuarios es el PROPIO de LibraryDS (usuarios.json en el
# directorio de datos; redirigible con LDS_DATOS). Si ya existe el usuario,
# avisa y no toca nada. La contraseña no se guarda jamás en claro: PBKDF2.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auth  # noqa: E402


def main():
    if len(sys.argv) < 3:
        print("Uso: python3 crear_admin.py <usuario> <contraseña> [email]")
        sys.exit(2)
    usuario, contrasena = sys.argv[1], sys.argv[2]
    email = sys.argv[3] if len(sys.argv) > 3 else ""
    reg, motivo = auth.crear_usuario(usuario, contrasena, rol="admin",
                                     email=email)
    if motivo:
        print("ERROR:", motivo)
        sys.exit(1)
    print("Administrador creado:", reg["usuario"], "(" + reg["id"] + ")")
    print("Directorio de datos:", os.environ.get("LDS_DATOS")
          or os.path.dirname(os.path.abspath(__file__)))


if __name__ == "__main__":
    main()
