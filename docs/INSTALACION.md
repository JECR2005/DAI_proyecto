# Instalar ModuLab en tu computadora

Guía paso a paso para Windows 10 u 11, con PowerShell. Toma unos 30 minutos la primera vez, casi todo en descargas. Al terminar tendrás las pruebas pasando, la demo de consola y la interfaz en Streamlit con la base de datos en SQL Server.

Si algo falla, busca el mensaje en [Problemas frecuentes](#problemas-frecuentes) al final.

## 1. Lo que necesitas instalar

| Programa | Para qué | Dónde |
| --- | --- | --- |
| Git | Descargar el repositorio y subir tus cambios | https://git-scm.com/download/win |
| Python 3.12 | Correr el sistema (es la versión con la que se probó) | https://www.python.org/downloads/ |
| SQL Server 2022 o 2025, edición **Developer** o **Express** (gratuitas) | La base de datos | https://www.microsoft.com/sql-server/sql-server-downloads |
| ODBC Driver 18 for SQL Server | Que Python hable con SQL Server | https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server |
| SQL Server Management Studio (SSMS), opcional | Ver las tablas y cambiar el modo de autenticación | https://learn.microsoft.com/sql/ssms/download-sql-server-management-studio-ssms |

Al instalar **Python**, marca la casilla **"Add python.exe to PATH"** en la primera pantalla.

Al instalar **SQL Server**, elige la instalación **Básica** y, si tienes poco espacio en C:, cambia la carpeta de instalación a otra unidad. Tu cuenta de Windows queda como administradora, y eso es lo que necesitan los scripts.

- Con **Developer**, la instancia se llama `MSSQLSERVER` y no hace falta cambiar nada más.
- Con **Express**, la instancia se llama `SQLEXPRESS`: en el paso 5 pon `MODULAB_DB_SERVER=localhost\SQLEXPRESS` en tu `.env`.
- **Descarga el instalador desde la página de Microsoft.** El de `winget install Microsoft.SQLServer.2022.Developer` es de noviembre de 2022 y Microsoft lo rechaza ("Esta versión del instalador ya no es compatible").
- El ODBC Driver 18 también se instala con `winget install Microsoft.msodbcsql.18` (en PowerShell como administrador).
- Python 3.12 es la versión probada. Con Python 3.14 también hay paquete de `pyodbc`, pero `chromadb` puede no instalar.

Comprueba en una ventana nueva de PowerShell:

```powershell
git --version
py -3.12 --version
```

## 2. Tus llaves de los modelos

Cada quien usa **sus propias llaves**. Son gratuitas, pero tienen cuota diaria. Nunca las pegues en el chat del equipo, en un commit ni en un documento.

- **Gemini** (modelo principal): entra a https://aistudio.google.com/apikey con tu cuenta de Google y presiona *Create API key*.
- **Groq** (respaldo cuando Gemini se queda sin cuota): crea una cuenta en https://console.groq.com y genera una llave en *API Keys*.

Guárdalas un momento en un lugar seguro. En el paso 5 van al archivo `.env`.

## 3. Descargar el repositorio

El repositorio es público, así que no necesitas permisos para clonarlo. Para subir cambios, pídele a Jesús que te agregue como colaborador.

```powershell
cd $HOME\Documents
git clone https://github.com/JECR2005/DAI_proyecto.git
cd DAI_proyecto
git checkout jesus/rebanada-estetica
```

Mientras el PR #2 no esté fusionado, la versión `v1.0` vive en la rama `jesus/rebanada-estetica`. Cuando se fusione, basta con quedarse en `main` (`git checkout main` y `git pull`).

## 4. Entorno de Python

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Al activar el entorno debe aparecer `(.venv)` al inicio de la línea. **Cada vez que abras una ventana nueva de PowerShell**, entra a la carpeta y vuelve a correr `.venv\Scripts\activate`. Casi todos los errores de "No module named…" vienen de olvidar este paso.

## 5. Archivo `.env`

```powershell
copy .env.example .env
notepad .env
```

Llena solo estas dos líneas con tus llaves y guarda:

```
GEMINI_API_KEY=tu_llave_de_gemini
GROQ_API_KEY=tu_llave_de_groq
```

No toques `MODULAB_DB_USER` ni `MODULAB_DB_PASSWORD`: los llena el script del paso 7. Si instalaste SQL Server **Express**, cambia también la línea `MODULAB_DB_SERVER=localhost\SQLEXPRESS`. El `.env` ya está en `.gitignore`, así que Git nunca lo sube.

## 6. Primera prueba, sin base de datos

Esto comprueba que Python y las dependencias están bien antes de tocar SQL Server:

```powershell
python -m pytest -q
python -m modulab.demo --simulado --trazas
```

- Las pruebas deben pasar todas. Las de SQL Server se omiten (`skipped`) mientras no exista la base.
- La demo simulada recorre el caso de la estética completo sin red y sin base. Debe terminar con una cotización de $7,300.

## 7. Base de datos en SQL Server

Primero comprueba la conexión con tu cuenta de Windows:

```powershell
python sql\verificar_conexion.py
```

Debe decir:

- `Conectado a localhost con ODBC Driver 18 for SQL Server`
- `Autenticación: mixta (Windows y SQL Server)`. Si dice **solo Windows**, sigue el recuadro de abajo.
- `Tu usuario es administrador (sysadmin): sí`

> **Si la autenticación es "solo Windows":** abre SSMS y conéctate a `localhost` con *Windows Authentication*. Da clic derecho en el servidor, ve a *Properties*, luego a *Security*, y elige **SQL Server and Windows Authentication mode**. Acepta. Después reinicia el servicio: abre *Servicios* de Windows (`services.msc`), busca **SQL Server (MSSQLSERVER)** y elige *Reiniciar*. Vuelve a correr `verificar_conexion.py`.

> **Sin instalar SSMS:** `python sql\activar_modo_mixto.py` hace el mismo cambio con tu cuenta de Windows (debes ser administrador de la instancia). El cambio solo se aplica al reiniciar el servicio, y eso pide una ventana de **administrador**. En PowerShell: `Restart-Service 'MSSQL$SQLEXPRESS'` (con Developer, `'MSSQLSERVER'`). En el Símbolo del sistema (CMD) `Restart-Service` no existe: usa `net stop "MSSQL$SQLEXPRESS"` y luego `net start "MSSQL$SQLEXPRESS"`.

Luego crea las bases y el usuario de la app:

```powershell
python sql\crear_base.py --reset-test
```

Debe terminar con estas dos líneas:

```
La app se conecta con su usuario limitado: OK
La app NO puede modificar cotizaciones emitidas (permiso denegado): OK
```

El script crea las bases `modulab` y `modulab_test` y el usuario `modulab_app`. Genera una contraseña nueva y la guarda solo en tu `.env`. Cada computadora tiene la suya: no la compartas ni la copies de otra máquina.

Vuelve a correr las pruebas. Ahora también corren las de SQL Server y no debe quedar ninguna omitida:

```powershell
python -m pytest -q
```

## 8. Correr el sistema

```powershell
python -m modulab.demo --guion --trazas     # caso de la estética con Gemini; la dueña responde sola
python -m modulab.demo                      # tú escribes como dueño (escribe "salir" para terminar)
python -m modulab.casos_dev                 # los 6 casos de desarrollo; deben pasar 6/6
streamlit run app.py                        # interfaz web en http://localhost:8501
```

- Para la evaluación (casos, métricas, líneas base y el límite de 15 llamadas por minuto de Gemini), mira la sección *Evaluación* del README.
- La primera vez que corres Streamlit te pide un correo. Déjalo vacío y presiona **Enter**.
- En la demo de consola, la cotización solo se emite si respondes `s` a la confirmación. En Streamlit, solo con el botón **Confirmar**. Para pruebas usa **Cancelar**, así no gastas folios.
- Para usar Groq como principal: `python -m modulab.demo --modelo groq --guion --trazas`.
- Para trabajar sin SQL Server: agrega `--memoria` a la demo, o pon `MODULAB_DB=memoria` en tu `.env` (Streamlit lo respeta).

Las salidas quedan en `outputs\<sesión>\` (configuración, maqueta, cotización) y las trazas en `outputs\trazas\*.jsonl`. La carpeta `outputs` no se sube a GitHub.

## 9. Cómo trabajar con el repositorio

```powershell
git checkout jesus/rebanada-estetica
git pull
git checkout -b carlos/validador          # una rama por tarea, con tu nombre
# ... cambios ...
python -m pytest -q                       # antes de cada commit
git add -A
git commit -m "Validador: V1–V3"
git push -u origin carlos/validador
```

Después abre un PR en GitHub hacia `jesus/rebanada-estetica` (o hacia `main`, si el PR #2 ya está fusionado) y pide la revisión a tu apoyo.

Mientras los PR #2 y #3 no estén fusionados, si necesitas el validador, la evaluación, el corpus completo y las trazas en SQL Server, parte de la rama de Carlos y abre tu PR hacia ella: `git checkout -b tu-nombre/tarea origin/carlos/evaluacion`.

- **Prompts:** `analista_v2`, `cotizador_v2` y `configurador_v1` están congelados. `test_prompts_congelados` falla si cambias alguno.
- **Lo que te toca:** está en la sección *Pendientes del equipo* del README.

## 10. Registro en Google Sheets (opcional)

Sirve para que todo el equipo vea las conversaciones que tuvieron los clientes con el agente, aunque la app corra en una sola computadora. Se configura **una sola vez**, en la computadora donde corre la app (la de la demo). Toma unos 10 minutos.

1. **Crea el Sheets** en tu Google Drive (por ejemplo, "ModuLab · registro de conversaciones") y compártelo con Carlos y Gustavo. Copia su **id**: es lo que va entre `/d/` y `/edit` en la dirección.
2. **Crea una cuenta de servicio** en https://console.cloud.google.com:
    - crea un proyecto (por ejemplo, `modulab-registro`);
    - en *APIs y servicios → Biblioteca*, habilita **Google Sheets API** y **Google Drive API**;
    - en *APIs y servicios → Credenciales*, elige *Crear credenciales → Cuenta de servicio*, ponle un nombre y termina;
    - entra a la cuenta de servicio, pestaña *Claves*, *Agregar clave → Crear clave nueva → JSON*. Se descarga un archivo.
3. **Guarda el JSON fuera del repositorio**, por ejemplo en `C:\Users\<tú>\Documents\credenciales\modulab-sheets.json`. Es una llave: no lo subas a GitHub ni lo mandes por chat. Si por error lo copias dentro de la carpeta del proyecto, `.gitignore` ya ignora los nombres `credenciales*.json` y `*service-account*.json`, pero no dependas de eso.
4. **Comparte el Sheets con la cuenta de servicio** como *Editor*. Su correo viene en el JSON, en el campo `client_email`, y termina en `iam.gserviceaccount.com`.
5. **En tu `.env`**, llena:

    ```
    MODULAB_SHEETS_ID=el_id_de_tu_hoja
    MODULAB_SHEETS_CREDENCIALES=C:\Users\<tú>\Documents\credenciales\modulab-sheets.json
    ```

6. **Instala la dependencia y exporta:**

    ```powershell
    pip install -r requirements.txt
    python -m modulab.exportar_registro --csv outputs\registro.csv    # primero revisa el archivo
    python -m modulab.exportar_registro --sheets                      # luego súbelo
    ```

7. **Que se suba solo (opcional, recomendado en la laptop de la demo).** Registra una tarea programada de Windows que corre el exportador cada 5 minutos, sin abrir ventanas:

    ```powershell
    powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1 -Probar
    ```

    `-Probar` la corre una vez en el momento y te muestra el resultado. Cada corrida queda anotada en `outputs\registro_automatico.log`. Funciona mientras tu sesión de Windows esté abierta. No necesita permisos de administrador. Para cambiar la frecuencia usa `-Minutos 10`; para quitarla, `-Quitar`. Si una corrida falla (sin internet, base apagada), queda en el log y la siguiente vuelve a intentar.

**Varias computadoras, una sola hoja.** Cada computadora sube solo sus conversaciones y conserva las de las demás; la columna `equipo` dice de cuál vino cada una. Correrlo varias veces no duplica renglones.

**En la computadora de un compañero** (con el repositorio ya instalado, pasos 1 a 7 de esta guía):

1. Sigue los pasos 2 y 3 de esta sección para crear **tu propia** cuenta de servicio y guardar **tu** JSON fuera del repositorio. No se comparten archivos de llaves entre computadoras.
2. Pásale a quien creó la hoja (Jesús) el correo de tu cuenta de servicio (`client_email`, termina en `iam.gserviceaccount.com`). Él lo agrega como *Editor* en la hoja.
3. En tu `.env` pon el mismo `MODULAB_SHEETS_ID` de la hoja del equipo y en `MODULAB_SHEETS_CREDENCIALES` la ruta de tu JSON.
4. Corre `pip install -r requirements.txt`, prueba con `python -m modulab.exportar_registro --sheets` y, si quieres que se suba solo, registra la tarea del paso 7. Las demos con `--simulado` no se exportan (`--incluir-simulado` para verlas). Si SQL Server no responde, el registro se sube igual y avisa que los códigos NEG de clientes nuevos quedan vacíos.

## Problemas frecuentes

| Mensaje | Causa | Solución |
| --- | --- | --- |
| `No module named 'pydantic'` (o cualquier módulo) | El entorno no está activado | `.venv\Scripts\activate` y vuelve a intentar |
| `...activate cannot be loaded because running scripts is disabled` | PowerShell bloquea los scripts | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, responde `S` y vuelve a activar |
| `py` no se reconoce | Python no está en el PATH | Reinstala Python marcando *Add python.exe to PATH* |
| `PermissionError: [WinError 5]` en pytest | Permisos de la carpeta temporal de Windows | Ya está resuelto en `pytest.ini`; corre pytest desde la carpeta del proyecto |
| `Data source name not found` / `IM002` | Falta el ODBC Driver 18 | Instálalo (tabla del paso 1) y abre una ventana nueva |
| `Login failed for user 'modulab_app'` | Autenticación solo Windows, o `.env` de otra máquina | Activa el modo mixto (paso 7) y vuelve a correr `crear_base.py` |
| `429 RESOURCE_EXHAUSTED` en la traza | Se acabó tu cuota de Gemini: 15 llamadas por minuto, o la diaria | No es error grave: responde Groq (más lento). En la evaluación usa `--rpm` (12 por defecto) y no corras dos evaluaciones a la vez; la cuota se renueva sola |
| `se usó el modelo de respaldo` en la traza | Gemini falló y respondió Groq | Normal; la traza dice el motivo |
| Streamlit pide un correo | Primer arranque | Presiona Enter |
| `SpreadsheetNotFound` o `PERMISSION_DENIED` al exportar | La hoja no está compartida con la cuenta de servicio, o el id está mal | Comparte la hoja con el `client_email` del JSON como *Editor* y revisa `MODULAB_SHEETS_ID` |
| La tarea programada no sube nada | La tarea corre, pero el exportador falla | Abre `outputs\registro_automatico.log`: cada corrida anota qué subió o el error |
| `Google Sheets API has not been used in project` | Falta habilitar la API | Habilita *Google Sheets API* y *Google Drive API* en el proyecto de la cuenta de servicio |
| La maqueta no cambia después de actualizar el código | Streamlit conserva el código viejo en memoria | `Ctrl+C` y vuelve a correr `streamlit run app.py` |
| `Esta versión del instalador ya no es compatible` | El instalador de SQL Server que bajó `winget` es de 2022 y caducó | Descarga el instalador actual desde https://www.microsoft.com/sql-server/sql-server-downloads |
| `"Restart-Service" no se reconoce como un comando` | Estás en el Símbolo del sistema (CMD), no en PowerShell | En CMD: `net stop "MSSQL$SQLEXPRESS"` y `net start "MSSQL$SQLEXPRESS"`; o escribe `powershell` y usa `Restart-Service` |
| `No se pudo conectar a localhost` con SQL Server Express | La instancia de Express se llama `SQLEXPRESS` | Pon `MODULAB_DB_SERVER=localhost\SQLEXPRESS` en tu `.env` |
| `verificar_conexion.py` dice "solo Windows" y no tienes SSMS | La instalación Básica deja solo autenticación de Windows | `python sql\activar_modo_mixto.py` y reinicia el servicio como administrador (paso 7) |
| `test_prompts_congelados` falla en Windows sin que hayas cambiado ningún prompt | Git convirtió los saltos de línea (`core.autocrlf=true`) y la prueba calculaba el hash de los bytes | Corregido en el PR #3: la prueba normaliza los saltos de línea |
| `git push` responde `403` | Aún no eres colaborador del repositorio | Pídele a Jesús que te agregue (*Settings → Collaborators*) y acepta la invitación por correo |
| `error setting certificate file` en Git | El Git de Windows apunta a un certificado que no existe | Agrega `-c http.sslBackend=schannel`, por ejemplo `git -c http.sslBackend=schannel push` |
