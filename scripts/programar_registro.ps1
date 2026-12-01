# Registra una tarea programada de Windows que sube el registro de conversaciones a Google Sheets
# cada 5 minutos (python -m modulab.exportar_registro --sheets), sin abrir ventanas.
#
#   powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1            # crear o actualizar
#   powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1 -Minutos 10
#   powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1 -Probar    # correr una vez ya
#   powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1 -Quitar    # borrar la tarea
#
# Requisitos: el .venv del proyecto con requirements.txt instalado y, en .env, MODULAB_SHEETS_ID y
# MODULAB_SHEETS_CREDENCIALES (docs/INSTALACION.md, sección 10). No necesita permisos de administrador.
# Cada corrida anota su resultado en outputs\registro_automatico.log.

param(
    [int]$Minutos = 5,
    [switch]$Probar,
    [switch]$Quitar
)

$ErrorActionPreference = "Stop"
$Nombre = "ModuLab - registro en Google Sheets"
$Raiz = Split-Path -Parent $PSScriptRoot
$Pythonw = Join-Path $Raiz ".venv\Scripts\pythonw.exe"
$Log = Join-Path $Raiz "outputs\registro_automatico.log"

if ($Quitar) {
    if (Get-ScheduledTask -TaskName $Nombre -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $Nombre -Confirm:$false
        Write-Host "Tarea quitada: el registro ya no se sube solo."
    } else {
        Write-Host "No había tarea que quitar."
    }
    exit 0
}

if (-not (Test-Path $Pythonw)) {
    Write-Host "No encontré $Pythonw. Crea el entorno primero (docs/INSTALACION.md, paso 4)." -ForegroundColor Red
    exit 1
}
if ($Minutos -lt 1) {
    Write-Host "-Minutos debe ser 1 o más." -ForegroundColor Red
    exit 1
}

$Argumentos = "-m modulab.exportar_registro --sheets --log `"$Log`""
$Accion = New-ScheduledTaskAction -Execute $Pythonw -Argument $Argumentos -WorkingDirectory $Raiz
$Disparador = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes $Minutos)
$Ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4)
$Usuario = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $Nombre -Action $Accion -Trigger $Disparador -Settings $Ajustes `
    -Principal $Usuario -Description "Sube el registro de conversaciones de ModuLab a Google Sheets (modulab/exportar_registro.py)." `
    -Force | Out-Null

Write-Host "Tarea lista: '$Nombre', cada $Minutos minutos mientras tu sesión de Windows esté abierta."
Write-Host "Resultado de cada corrida: $Log"

if ($Probar) {
    Start-ScheduledTask -TaskName $Nombre
    Write-Host "Corriendo una vez ahora..."
    Start-Sleep -Seconds 20
    if (Test-Path $Log) {
        Get-Content $Log -Tail 3
    } else {
        Write-Host "Todavía no hay registro; revisa $Log en un minuto."
    }
}
