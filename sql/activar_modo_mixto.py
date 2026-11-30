"""Activa la autenticación mixta (Windows y SQL Server) sin necesidad de instalar SSMS.

    python sql/activar_modo_mixto.py

Hace falta porque `sql/crear_base.py` crea el usuario `modulab_app`, que entra con usuario y contraseña de SQL
Server, y la instalación Básica de SQL Server deja solo la autenticación de Windows. Se conecta con tu cuenta
de Windows (debes ser administrador de la instancia, `sysadmin`) y cambia el valor `LoginMode` de 1 a 2.

El cambio solo se aplica al reiniciar el servicio de SQL Server, y eso pide una ventana de administrador:

    Restart-Service 'MSSQL$SQLEXPRESS'          (PowerShell; con Developer el servicio es 'MSSQLSERVER')
    net stop "MSSQL$SQLEXPRESS"  y  net start "MSSQL$SQLEXPRESS"      (Símbolo del sistema)

Es idempotente: si ya estaba en modo mixto no cambia nada.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modulab import config, db  # noqa: E402

LECTURA = r"EXEC xp_instance_regread N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer', N'LoginMode'"
ESCRITURA = (r"EXEC xp_instance_regwrite N'HKEY_LOCAL_MACHINE', N'Software\Microsoft\MSSQLServer\MSSQLServer', "
             r"N'LoginMode', REG_DWORD, 2")

try:
    con = db.conectar(base="master", admin=True, autocommit=True)
except Exception as e:
    sys.exit(f"No se pudo conectar a {config.DB_SERVER}: {e}\nRevisa MODULAB_DB_SERVER en tu .env (con Express es localhost\\SQLEXPRESS).")

cur = con.cursor()
cur.execute(LECTURA)
antes = cur.fetchall()[0][1]
if antes == 2:
    print(f"{config.DB_SERVER}: ya está en modo mixto. No hay nada que cambiar.")
    sys.exit(0)

cur.execute(ESCRITURA)
cur.execute(LECTURA)
ahora = cur.fetchall()[0][1]
print(f"{config.DB_SERVER}: LoginMode {antes} -> {ahora} (1 = solo Windows, 2 = mixto)")
print("Falta reiniciar el servicio de SQL Server como administrador (ver las instrucciones al inicio de este archivo).")
