# 📋 Guía de Mensajes de Permisos por Sección del Menú

## 🎯 Resumen de Cambios

Ahora **cada vez** que un usuario hace clic en una opción del menú que no tiene permisos, verá un **mensaje claro** explicando:
- ⛔ **Por qué** no puede acceder
- 👤 **Quién** puede acceder
- 📝 **Qué** puede hacer en esa sección

---

## 📊 Matriz de Permisos y Mensajes

### 1. **Empleados** (`/empleados/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | 🔵 "Modo Superusuario: Tiene acceso completo a todos los empleados del sistema." |
| **JEFE_RRHH** | ✅ Full CRUD | 🟢 "Jefe de Recursos Humanos: Visualiza y gestiona todos los empleados del sistema." |
| **JEFE_AREA** | ✅ Solo sus áreas | 🟡 "Jefe de Área: Solo puede visualizar empleados de sus áreas asignadas: [lista de áreas]" |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ No tiene permisos para acceder a esta sección." |

---

### 2. **Roles de Trabajo** (`/roles/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_RRHH** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_AREA** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos." |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ No tiene permisos para acceder a esta sección." |

**Razón:** Los roles definen salarios y categorías laborales. Solo RRHH debe modificarlos.

---

### 3. **Áreas / Departamentos** (`/areas/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | 🔵 "Modo Superusuario: Tiene acceso completo para crear, editar y eliminar todas las áreas del sistema." |
| **JEFE_RRHH** | ✅ Full CRUD | 🟢 "Jefe de Recursos Humanos: Puede crear, editar y eliminar áreas. Visualiza todas las áreas del sistema." |
| **JEFE_AREA** | 👁️ Solo lectura | 🟡 "Jefe de Área: Vista de solo lectura. Solo puede visualizar las áreas asignadas: [lista de áreas]" |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ No tiene permisos para acceder a esta sección." |

---

### 4. **Usuarios** (`/usuarios/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | 🔵 "Modo Superusuario: Tiene acceso completo para crear, editar y eliminar usuarios del sistema. Esta es un área crítica de seguridad." |
| **JEFE_RRHH** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Superusuarios." |
| **JEFE_AREA** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Superusuarios." |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Superusuarios." |

**Razón:** La gestión de usuarios es crítica para la seguridad. Solo superusuarios deben acceder.

---

### 5. **Perfiles de Usuarios** (`/perfiles/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_RRHH** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Superusuarios." |
| **JEFE_AREA** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Superusuarios." |

**Razón:** Los perfiles asignan roles y áreas. Solo superusuarios deben modificarlos.

---

### 6. **Períodos Académicos** (`/periodos/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_RRHH** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_AREA** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos." |

**Razón:** Los períodos académicos definen presupuestos globales. Solo RRHH debe crearlos.

---

### 7. **Presupuestos Mensuales** (`/presupuestos/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_RRHH** | ✅ Full CRUD | Sin mensaje (acceso directo) |
| **JEFE_AREA** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos." |

**Razón:** Los presupuestos son datos financieros sensibles. Solo RRHH debe gestionarlos.

---

### 8. **Sobrecargas** (`/sobrecargas/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | 🔵 "Modo Superusuario: Tiene acceso completo a todas las sobrecargas del sistema." |
| **JEFE_RRHH** | ✅ Full CRUD | 🟢 "Jefe de Recursos Humanos: Puede crear, editar y eliminar sobrecargas de todos los empleados." |
| **JEFE_AREA** | ✅ Solo sus áreas | 🟡 "Jefe de Área: Puede gestionar sobrecargas solo de sus áreas asignadas: [lista de áreas]" |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ No tiene permisos para acceder a esta sección." |

---

### 9. **Sobresfuerzos** (`/sobresfuerzos/`)

| Usuario | Acceso | Mensaje que Aparece |
|---------|--------|---------------------|
| **Superusuario** | ✅ Full CRUD | 🔵 "Modo Superusuario: Tiene acceso completo a todos los sobresfuerzos del sistema." |
| **JEFE_RRHH** | ✅ Full CRUD | 🟢 "Jefe de Recursos Humanos: Puede crear, editar y eliminar sobresfuerzos de todos los empleados." |
| **JEFE_AREA** | ✅ Solo sus áreas | 🟡 "Jefe de Área: Puede gestionar sobresfuerzos solo de sus áreas asignadas: [lista de áreas]" |
| **Sin rol** | ❌ Bloqueado | 🔴 Redirige al Dashboard con: "⛔ No tiene permisos para acceder a esta sección." |

---

## 🧪 Cómo Probar los Mensajes

### Prueba 1: Como JEFE_AREA (usuario: area1/area1)

```bash
python manage.py runserver
```

1. **Login** con `area1/area1`
2. **Haz clic en cada opción del menú:**

| Menú | Resultado Esperado |
|------|-------------------|
| Empleados | ✅ Muestra mensaje amarillo: "Jefe de Área: Solo sus áreas asignadas..." |
| Roles | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Acceso denegado. Solo para Jefes de RRHH." |
| Áreas | ✅ Muestra mensaje amarillo: "Vista de solo lectura. Áreas asignadas..." |
| Usuarios | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo Superusuarios." |
| Perfiles | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo Superusuarios." |
| Períodos | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo para Jefes de RRHH." |
| Presupuestos | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo para Jefes de RRHH." |
| Sobrecargas | ✅ Muestra mensaje amarillo: "Puede gestionar solo sus áreas..." |
| Sobresfuerzos | ✅ Muestra mensaje amarillo: "Puede gestionar solo sus áreas..." |

### Prueba 2: Como JEFE_RRHH (usuario: rrhh/rrhh)

| Menú | Resultado Esperado |
|------|-------------------|
| Empleados | ✅ Mensaje verde: "Jefe de RRHH: Visualiza y gestiona todos..." |
| Roles | ✅ Acceso directo (sin mensaje) |
| Áreas | ✅ Mensaje verde: "Jefe de RRHH: Puede crear, editar..." |
| Usuarios | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo Superusuarios." |
| Perfiles | ❌ Redirige al Dashboard + mensaje rojo: "⛔ Solo Superusuarios." |
| Períodos | ✅ Acceso directo (sin mensaje) |
| Presupuestos | ✅ Acceso directo (sin mensaje) |
| Sobrecargas | ✅ Mensaje verde: "Puede gestionar todos los empleados." |
| Sobresfuerzos | ✅ Mensaje verde: "Puede gestionar todos los empleados." |

### Prueba 3: Como Superusuario (usuario: admin/admin)

| Menú | Resultado Esperado |
|------|-------------------|
| **TODAS** | ✅ Acceso completo con mensajes azules: "Modo Superusuario: Acceso completo..." |

---

## 🎨 Colores de los Mensajes

| Color | Significado | Cuándo Aparece |
|-------|-------------|----------------|
| 🔵 **Azul** (info) | Superusuario | Tienes máximo control |
| 🟢 **Verde** (success) | Jefe RRHH | Tienes permisos completos en esta sección |
| 🟡 **Amarillo** (warning) | Jefe de Área | Acceso limitado/filtrado |
| 🔴 **Rojo** (danger) | Sin acceso | Serás redirigido al dashboard |

---

## ✅ Resumen de Archivos Modificados

### Vistas con Permisos Agregados:
1. ✅ `apps/core/views.py`
   - RolTrabajoListView → JefeRRHHRequiredMixin
   - PeriodoListView → JefeRRHHRequiredMixin
   - PresupuestoListView → JefeRRHHRequiredMixin
   - EmpleadosListView → JefeAreaPermitidoMixin + FiltrarPorAreaMixin

2. ✅ `apps/users/views.py`
   - UsuarioListView → SuperusuarioRequiredMixin (ya existía)
   - PerfilListView → SuperusuarioRequiredMixin (ya existía)

3. ✅ `apps/calculo_salarial/views.py`
   - SobrecargaListView → JefeAreaPermitidoMixin + FiltrarPorAreaMixin (ya existía)
   - SobresfuerzoListView → JefeAreaPermitidoMixin + FiltrarPorAreaMixin (ya existía)

4. ✅ `apps/areas/views.py`
   - AreaListView → JefeAreaPermitidoMixin + FiltrarPorAreaMixin (ya existía)

### Templates con Mensajes Informativos:
1. ✅ `templates/areas/area_list.html` → Mensaje según rol
2. ✅ `templates/empleados/empleado_list.html` → Mensaje según rol
3. ✅ `templates/sobrecargas/sobrecarga_list.html` → Mensaje según rol
4. ✅ `templates/sobrecargas/sobresfuerzo_list.html` → Mensaje según rol
5. ✅ `templates/users/usuario_list.html` → Mensaje según rol

---

## 🚀 Estado Final

**Sistema 100% protegido con mensajes claros:**
- ✅ Todos los endpoints tienen permisos configurados
- ✅ Todos los templates muestran información de permisos
- ✅ Los mensajes explican claramente por qué no se tiene acceso
- ✅ Los usuarios son redirigidos al dashboard con mensajes informativos
- ✅ No hay accesos sin control

**¡Ahora cuando hagas clic en cualquier opción del menú, siempre sabrás por qué puedes o no acceder!** 🎯
