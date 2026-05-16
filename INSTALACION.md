# Sistema de Gestión Docente — Guía de instalación (Windows)

Instrucciones paso a paso para instalar, configurar y poblar con datos de prueba el sistema en una máquina Windows.

---

## 1. Requisitos previos

| Software | Versión | Descarga |
|---|---|---|
| Python | **3.11.x** (recomendado 3.11.0+) | <https://www.python.org/downloads/windows/> |
| Git | última | <https://git-scm.com/download/win> |
| Navegador web | Chrome / Edge / Firefox | — |

> **Importante**: durante la instalación de Python marca la casilla **"Add Python to PATH"**. De lo contrario `python` y `pip` no se reconocerán como comandos.

Verifica que Python está instalado correctamente abriendo **PowerShell** y ejecutando:

```powershell
python --version
# Debe imprimir: Python 3.11.x
```

---

## 2. Obtener el código fuente

```powershell
# 1) Clona el repositorio (o copia la carpeta del proyecto)
git clone <URL-del-repositorio> tesis
cd tesis

# 2) Verifica que estás en la carpeta correcta (debe existir manage.py)
ls manage.py
```

---

## 3. Crear el entorno virtual

Es **obligatorio** trabajar con un entorno virtual aislado para no contaminar el Python del sistema.

```powershell
# Crear el entorno virtual en la carpeta .venv
python -m venv .venv

# Activarlo (PowerShell)
.\.venv\Scripts\Activate.ps1
```

> Si PowerShell te bloquea el script de activación, ejecuta una vez:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```
> y vuelve a intentarlo.

Cuando el entorno está activado, el prompt mostrará `(.venv)` al inicio.

Para **desactivarlo** en cualquier momento:

```powershell
deactivate
```

---

## 4. Instalar dependencias

Con el entorno activo, instala todas las librerías necesarias desde `requirements.txt`:

```powershell
# Actualizar pip primero (recomendado)
python -m pip install --upgrade pip

# Instalar todas las dependencias
pip install -r requirements.txt
```

Esto instala Django 5.2.8, pandas, openpyxl, reportlab, pyHanko, etc. Tarda unos minutos.

Verifica que Django quedó instalado:

```powershell
python -m django --version
# Debe imprimir: 5.2.8
```

---

## 5. Preparar la base de datos

El proyecto usa **SQLite** por defecto (no requiere servidor de BD aparte).

```powershell
# Aplicar todas las migraciones
python manage.py migrate
```

Esto crea el archivo `db.sqlite3` con todas las tablas.

---

## 6. Llenar la base de datos con datos de prueba

Se incluye un comando de management que genera **~914 registros coherentes** (empleados, áreas, roles, períodos académicos, sobrecargas y sobresfuerzos) respetando todas las reglas de negocio.

### 6.1 Generar datos de prueba (recomendado)

```powershell
# Si la base ya tiene datos y quieres empezar de cero:
python manage.py seed_test_data --reset --yes

# Si la base está vacía y solo quieres añadir datos:
python manage.py seed_test_data
```

> En Windows si ves caracteres extraños en la salida (`�`), ejecuta antes:
> ```powershell
> $env:PYTHONIOENCODING="utf-8"
> ```

### 6.2 Qué se genera

| Entidad | Cantidad | Notas |
|---|---|---|
| Usuarios | 5 | 1 superusuario + 1 Jefe RRHH + 2 Jefes de Área |
| Áreas | 6 | Matemáticas, Programación, Idiomas, Administración, Mantenimiento, Servicios |
| Roles de trabajo | 12 | 6 docentes (incluye 2 cuadro) + 6 no docentes (incluye 1 cuadro) |
| Empleados | 80 | 40 docentes + 40 no docentes activos |
| Período académico | 1 | Curso actual, 10 meses (sep–jun) |
| Presupuestos mensuales | 10 | Creados automáticamente por el período |
| Sobrecargas | 400 | 40 docentes × 10 meses |
| Sobresfuerzos | 400 | 40 no docentes × 10 meses |
| **Total** | **~914** | |

### 6.3 Reglas de negocio respetadas

- **Profesor Auxiliar**: actividades 11-14 = 0
- **Instructor**: actividad_10 ≤ 8h, actividades 11-14 ≤ 16h
- **Asistente**: actividades 11-14 ≤ 16h
- **Sobresfuerzo**: indicador1 ≤ 40, otros ≤ 20, TP ≤ 100
- Sobrecargas solo en docentes; sobresfuerzos solo en no docentes
- Presupuesto del período = nómina mensual × meses × 1.5 (50% de margen)
- ~70% de los empleados tienen sobrecarga; el 30% restante queda en HSP=0

### 6.4 Opciones del comando

```powershell
python manage.py seed_test_data --help
```

| Opción | Descripción |
|---|---|
| `--reset` | Borra empleados, áreas, roles, períodos y cálculos antes de generar. |
| `--yes` | Confirma `--reset` sin pedir confirmación interactiva. |
| `--seed N` | Semilla del generador aleatorio (por defecto 42, para reproducibilidad). |
| `--empleados N` | Cantidad de empleados a crear (por defecto 80). |

Ejemplos:

```powershell
# 100 empleados con otra semilla
python manage.py seed_test_data --reset --yes --empleados 100 --seed 7

# Recargar datos en modo automático (sin confirmación)
python manage.py seed_test_data --reset --yes
```

---

## 7. Credenciales generadas

El script crea estos usuarios para que puedas probar todos los roles:

| Usuario | Contraseña | Rol | Acceso |
|---|---|---|---|
| `admin` | `admin1234` | Superusuario | Total (Django admin + todas las vistas) |
| `rrhh` | `rrhh1234` | Jefe de RRHH | Gestión completa de empleados, presupuestos y cálculos |
| `jefe1` | `jefe11234` | Jefe de Área | Solo Matemáticas, Programación, Idiomas |
| `jefe2` | `jefe21234` | Jefe de Área | Solo Administración, Mantenimiento, Servicios |

> Cambia estas contraseñas en producción.

Si no se creó un superusuario porque ya existía uno, puedes crear uno manualmente:

```powershell
python manage.py createsuperuser
```

---

## 8. Levantar el servidor

```powershell
python manage.py runserver
```

Abre el navegador en:

- **Login del sistema**: <http://127.0.0.1:8000/login/>
- **Dashboard**: <http://127.0.0.1:8000/dashboard/>
- **Admin de Django** (solo con superuser): <http://127.0.0.1:8000/admin/>

---

## 9. Estructura del proyecto

```
tesis/
├── apps/
│   ├── academicos/      # Períodos académicos y presupuestos mensuales
│   ├── areas/           # Áreas de la institución
│   ├── calculo_salarial/  # Sobrecargas y sobresfuerzos
│   ├── empleados/       # Empleados y roles de trabajo
│   │   └── management/commands/seed_test_data.py  # ← script de datos de prueba
│   ├── seguimiento/
│   └── users/           # Profiles, login, permisos
├── core/                # Settings, urls raíz
├── templates/           # Templates HTML
├── static/              # Archivos estáticos
├── db.sqlite3           # Base de datos (generada al migrar)
├── manage.py
└── requirements.txt
```

---

## 10. Problemas comunes

### "python no se reconoce como un comando"
Python no se añadió al PATH. Reinstala marcando **"Add Python to PATH"** o añádelo manualmente desde el instalador (`Modify → Add to environment variables`).

### "No se puede ejecutar Activate.ps1: la ejecución de scripts está deshabilitada"
Ejecuta una sola vez en PowerShell **como administrador**:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### `UnicodeEncodeError: charmap codec can't encode character` al usar `seed_test_data`
La consola de Windows está en cp1252. Antes de ejecutar comandos de Django:
```powershell
$env:PYTHONIOENCODING="utf-8"
```

### "No module named 'django'"
El entorno virtual no está activado. Ejecuta `.\.venv\Scripts\Activate.ps1` (debe aparecer `(.venv)` al inicio del prompt) y vuelve a probar.

### Error con `pyHanko` / `cryptography` al instalar
Algunas dependencias requieren Visual C++ Build Tools en Windows. Descárgalas de:
<https://visualstudio.microsoft.com/visual-cpp-build-tools/> (selecciona el workload "Desktop development with C++").

### La base de datos quedó corrupta o quiero empezar de cero
```powershell
# Detén el servidor (Ctrl+C), luego:
Remove-Item db.sqlite3
python manage.py migrate
python manage.py seed_test_data --reset --yes
```

---

## 11. Flujo completo de instalación (resumen)

Si quieres copiar todos los pasos de una vez en PowerShell:

```powershell
# 1) Clonar / entrar al proyecto
cd tesis

# 2) Crear y activar venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3) Instalar dependencias
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4) Migrar la base
python manage.py migrate

# 5) Generar datos de prueba (UTF-8 en consola)
$env:PYTHONIOENCODING="utf-8"
python manage.py seed_test_data --reset --yes

# 6) Levantar el servidor
python manage.py runserver
```

Abre <http://127.0.0.1:8000/login/> y entra con `admin` / `admin1234`.
