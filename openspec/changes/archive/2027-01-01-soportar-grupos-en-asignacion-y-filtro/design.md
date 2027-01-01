## Context

PyIssuesTracker es una aplicación de escritorio **PyQt6** (código en `app/`, tests en `tests/` con pytest y fixture `qapp`, ejecutados con `QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q`). El acceso a Redmine está en `app/services/redmine_client.py` (httpx, `RedmineClient`).

Estado antes del cambio:

- `RedmineMembership` (`app/services/redmine_client.py:176-181`) solo tiene `id`, `user_id` y `user_name`; `get_project_memberships()` (:1349-1359) solo lee `m.get("user", {})`, así que las membresías de grupo (clave `group`) quedan con `user_id=0` y `user_name=""`.
- Los consumidores filtran `if m.user_id`: `app/main_window.py:449` (`_cargar_miembros_proyecto`, dedupe por `user_id`), `:614` (`_report_users`), `:950` (crear), `:1103` (editar), `:1219` (copiar) y `app/dialogs/task_dialog.py:553` (`_load_members_for_project`).
- `app/main_window.py:1359` (`_asignar_tarea`) no filtra: pasa `(0, "")` a `AssignDialog`.
- `_update_task_table_context` (`:1617`) hace `member_names[m.user_id] = m.user_name`; el menú contextual rápido usa `f"Usuario #{uid}"` como respaldo (`app/widgets/task_table.py:741`).
- El resto del pipeline ya es genérico respecto al ID: `FilterBar.populate_assignees(list[tuple[int, str]])` (`app/widgets/filter_bar.py:228`), `MultiSelectCombo` (IDs `int` + opciones fijas "Todos"/"Sin asignar"/"Asignado a mí"), `get_issues(assigned_to_id=...)` (un valor → `params["assigned_to_id"]`; varios → `client_side_ids` con OR, `redmine_client.py:622-638` y `:690-705`), `assign_issue`, `update_issue`, `create_issue` y `AssignDialog` (`app/dialogs/assign_dialog.py:38-50`).

Semántica de Redmine que sustenta el diseño: en Redmine los grupos son *principals* almacenados en la misma tabla que los usuarios (`type = 'Group'`), por lo que los IDs de usuario y de grupo no colisionan; `/projects/{id}/memberships.json` devuelve cada membresía con `user` **o** con `group`; y `assigned_to_id` acepta por igual un ID de usuario o de grupo.

Restricción de compatibilidad detectada en tests: `tests/test_main_window.py:650-658` crea miembros con `SimpleNamespace(user_id=1, user_name="Ana")`, sin atributos nuevos. Los consumidores deben tolerar objetos que no los tengan.

## Goals / Non-Goals

**Goals:**

- Que un grupo miembro del proyecto sea tratado como un asignado más: visible en el filtro "Asignado a:", seleccionable en todos los selectores de asignación y filtrable/asignable por su ID.
- Resolver el nombre visible de un grupo en la tabla y en el menú contextual rápido, sin caer en "Usuario #id".
- Conservar íntegro el comportamiento actual para usuarios, para las opciones fijas del filtro y para los datos persistidos.
- No romper la suite existente ni requerir adaptaciones de tests que reduzcan cobertura.

**Non-Goals:**

- Consultar `/groups.json` ni construir un catálogo/caché de grupos.
- Cambiar el informe ODS, "Usuarios implicados" ni la exportación: siguen siendo listados de personas.
- Cambiar la interfaz de `FilterBar`, `MultiSelectCombo` o `TaskTable` (ya operan con `list[tuple[int, str]]`).
- Cambiar el autocompletado de menciones `@` (usa la lista de miembros del proyecto; que aparezcan grupos es aceptado).
- Añadir etiquetas o iconos que distingan grupo de persona.

## Decisions

### D1. `RedmineMembership` ampliado en lugar de una clase nueva

```text
RedmineMembership(
    id: int,
    user_id: int = 0,
    user_name: str = "",
    group_id: int = 0,
    group_name: str = "",
    is_group: bool = False,
)
propiedades: principal_id -> int ; display_name -> str
```

- `principal_id` devuelve `group_id` si `is_group`, si no `user_id`.
- `display_name` devuelve `group_name` si `is_group`, si no `user_name`.

`get_project_memberships()` decide por la presencia de la clave: si `m` trae `"group"` → membresía de grupo; si trae `"user"` → membresía de usuario; si no trae ninguna → se descarta y se registra a nivel debug. Los campos posicionales de la dataclass no cambian de orden, así que el código existente que la construya por posición sigue funcionando. Si una membresía con principal válido no trae `"id"` de membresía, se usa `m.get("id", 0)` en lugar de lanzar `KeyError`.

*Alternativas consideradas:* (a) segunda dataclass `RedmineGroupMembership` — rechazada: obliga a dos firmas en todos los consumidores, y la lista que consumen es `list[tuple[int, str]]`, no el objeto; (b) reutilizar `user_id`/`user_name` para grupos — rechazada: impide distinguir tipo y contaminaría `_report_users`, que debe seguir siendo solo de personas.

### D2. Un único helper de extracción de principal

`app/utils/members.py` expone `principal_de(membresia) -> tuple[int, str]`, que devuelve `(principal_id, display_name)` y, si el objeto no tiene esos atributos (mocks, `SimpleNamespace` de tests, datos antiguos), cae a `(user_id, user_name)` con `getattr`. Todos los consumidores (`MainWindow` y `TaskDialog`) lo usan antes de filtrar `if principal_id`.

Esto mantiene verdes los tests existentes basados en `SimpleNamespace` sin relajarlos y centraliza la tolerancia en un punto.

*Alternativa considerada:* acceder directamente a `m.principal_id` en cada sitio — rechazada: rompe `tests/test_main_window.py:650-658` y duplica la lógica en siete puntos.

### D3. Sin llamada a `/groups.json`

`/projects/{id}/memberships.json` ya informa del grupo y de su pertenencia al proyecto; una consulta adicional introduciría una caché que puede desincronizarse de la membresía real. La especificación exige por tanto que `get_project_memberships` haga una sola petición.

### D4. Orden y etiqueta idénticos para personas y grupos

Los selectores de asignación mantienen: `(Sin asignar)` fijo en primera posición; el usuario actual en segunda si es miembro (comparación por `principal_id == current_user_id`, que en Redmine no puede coincidir con un grupo); y el resto —usuarios y grupos mezclados— ordenado por `(nombre.lower(), principal_id)`. La etiqueta es el nombre tal cual lo devuelve Redmine, sin prefijos ni iconos.

*Alternativas consideradas:* (a) prefijo "Grupo: …" — rechazada: el nombre que muestra la columna "Asignado a" es el de Redmine, y un prefijo ahí divergiría; (b) listar los grupos en un bloque separado — rechazada: rompe el orden alfabético que garantiza `asignacion-prioritaria-usuario` y duplica estructura en tres sitios.

### D5. `get_issues` no cambia

El filtrado por uno o varios IDs ya es independiente del tipo (`params["assigned_to_id"]` para un valor; `client_side_ids` con OR para varios, comparando `issue.assigned_to_id`). Un ID de grupo entra por la misma vía. Sólo se añade cobertura de test, no código.

### D6. Alcance excluido y efectos aceptados

- `_report_users` conserva el filtro por `user_id`: "Usuarios implicados" del informe y su exportación siguen excluyendo grupos.
- `_registrar_asignacion` mantiene su comportamiento: si se asigna un grupo, su ID entra en `frequent_people`. A partir de este cambio, `_update_task_table_context` resuelve su nombre, de modo que el menú rápido lo muestra bien.
- Las menciones `@` reciben la lista de miembros del proyecto; pueden ofrecer grupos. No se toca.
- `FilterBar.populate_assignees` descarta selecciones huérfanas: los IDs que ya no están entre los asignados ni entre las opciones fijas se eliminan de la selección y, si no queda ninguno, se vuelve a "Todos". Es un ajuste mínimo en `FilterBar`; no se toca `MultiSelectCombo`.
- `AssignDialog` ignora defensivamente las entradas con ID 0 además del filtrado aplicado en `_asignar_tarea`.

## Risks / Trade-offs

- **Homónimos persona/grupo**: el filtro y los combos mostrarán dos entradas con el mismo texto. Mitigación: se conservan ambas y el `principal_id` desambigua internamente (el desempate por ID hace el orden determinista).
- **Mocks y datos heredados**: si algún consumidor recibe objetos sin `principal_id`, el helper de D2 evita el `AttributeError`.
- **Entrada fantasma histórica**: desaparece la entrada `(0, "")` de `AssignDialog`; ningún test actual la afirma, pero conviene verificarlo en la suite.
- **Redmine sin grupos**: no hay cambio de comportamiento observable.
- **Persistencia**: no hay migración; las selecciones guardadas son listas de IDs enteros y ya pueden contener IDs de grupo (hoy inválidos, mañana válidos). Un ID huérfano se descarta con la lógica existente de `MultiSelectCombo`.

## Migration Plan

Sin migración de datos ni de ajustes: el filtro y `frequent_people` ya almacenan enteros. El cambio es reversible revirtiendo el commit; no se introduce estado nuevo en disco.
