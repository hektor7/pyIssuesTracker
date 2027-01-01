## Why

En Redmine una tarea puede estar asignada a un **grupo** (equipo) además de a una persona. La aplicación solo modela personas: `RedmineMembership` (`app/services/redmine_client.py:176-181`) tiene únicamente `id`, `user_id` y `user_name`, y `get_project_memberships()` (:1349-1359) lee solo la clave `user` de cada elemento de `/projects/{id}/memberships.json`. Las membresías de grupo llegan como `{"id": <id_membresia>, "group": {"id": ..., "name": ...}, "roles": [...]}`, sin clave `user`, por lo que se construyen con `user_id=0` y `user_name=""`.

Consecuencias observables hoy:

- El filtro "Asignado a:" del `FilterBar` no ofrece ningún grupo: `_cargar_miembros_proyecto` descarta las membresías sin `user_id` (`app/main_window.py:449`).
- Los combos de asignación de crear (`:950`), editar (`:1103`) y copiar tarea (`:1219`) descartan los grupos.
- `_asignar_tarea` (`:1359`) no filtra y crea una entrada fantasma `(0, "")` en `AssignDialog`.
- `_update_task_table_context` (`:1617`) indexa por `m.user_id`, de modo que un grupo asignado (ID frecuente) se rotula como "Usuario #id" en el menú contextual rápido (`app/widgets/task_table.py:741`).

## What Changes

- El modelo de membresía de proyecto expone también las membresías de grupo, y ofrece un `principal_id` (ID entero utilizable como `assigned_to_id`) y un `display_name` válidos tanto para personas como para grupos.
- `get_project_memberships()` parsea la clave `group` además de `user`, sin alterar el resultado para las membresías de usuario.
- El filtro "Asignado a:" (multiselección) incluye los grupos miembros de los proyectos seleccionados y permite filtrar por uno o varios grupos, mezclados con usuarios, "Sin asignar" y "Asignado a mí".
- Los selectores de asignación incluyen los grupos: `TaskDialog` (crear, editar y copiar tarea), `AssignDialog` y el menú contextual rápido de la tabla.
- Los nombres de grupo se resuelven en la tabla y en el menú contextual rápido, evitando el respaldo "Usuario #<id>" cuando el ID es un miembro del proyecto.
- Se conserva el contrato de IDs: `assigned_to_id` sigue siendo un entero opaco (Redmine acepta IDs de grupo) y se mantiene el filtrado OR client-side para múltiples valores.
- No cambia el informe ODS: "Usuarios implicados" sigue conteniendo solo personas.

## Capabilities

### New Capabilities

- `grupos-asignacion-y-filtro`: modela y propaga las membresías de grupo para filtrar y asignar tareas por grupo.

### Modified Capabilities

- `filtros-buscables`: el requisito "Filtro de Asignado a con multiselección" pasa a referirse a asignados (usuarios o grupos) y añade los escenarios de filtrado por grupo.
- `asignacion-prioritaria-usuario`: el orden de la lista de asignación del `TaskDialog` incorpora los grupos del proyecto como parte del resto de miembros.

## Impact

- `app/services/redmine_client.py`: `RedmineMembership` y `get_project_memberships()`.
- `app/utils/members.py` (nuevo): extracción de `(principal_id, display_name)` con tolerancia a objetos sin los atributos nuevos.
- `app/main_window.py`: `_cargar_miembros_proyecto`, crear/editar/copiar tarea, `_asignar_tarea`, `_update_task_table_context`.
- `app/dialogs/task_dialog.py`: `_load_members_for_project` y el poblado del combo de asignado.
- `app/widgets/filter_bar.py`: ajuste mínimo en `populate_assignees` para descartar selecciones huérfanas cuando un ID deja de ser miembro (vuelve a "Todos" si no queda ninguna).
- `app/dialogs/assign_dialog.py`: ignora defensivamente las entradas con ID 0.
- Sin cambios en: `app/widgets/multi_select_combo.py`, `app/widgets/task_table.py` (su API de nombres no cambia), `app/services/report_generator.py`, `app/dialogs/report_dialog.py` ni la exportación ODS.
- Tests: nuevo bloque en `tests/test_redmine_client.py` y ampliaciones en `tests/test_main_window.py`, `tests/test_task_dialog_members.py`, `tests/test_assign_dialog.py`, `tests/test_mejoras_filtros.py`.
