## 1. Preparación

- [x] 1.1 Confirmar la línea base en headless: `QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q` en verde antes de tocar nada.
- [x] 1.2 Revisar `app/services/redmine_client.py` (`RedmineMembership`, `get_project_memberships`, `get_issues`) y `app/main_window.py` (`_cargar_miembros_proyecto`, `_asignar_tarea`, `_update_task_table_context`) para fijar el estado inicial.
- [x] 1.3 Revisar los tests que se tocarán: `tests/test_main_window.py` (`test_miembros_agregados_y_deduplicados`), `tests/test_task_dialog_members.py`, `tests/test_assign_dialog.py`, `tests/test_mejoras_filtros.py` y los fixtures de `tests/test_redmine_client.py`.

## 2. Modelo de membresía con grupos (TDD)

- [x] 2.1 **RED** — Añadir `TestGetProjectMemberships` en `tests/test_redmine_client.py` con `test_membresia_de_usuario` (espera `user_id=7`, `user_name="Ana"`, `is_group=False`, `principal_id=7`, `display_name="Ana"`); verificar que falla porque las propiedades no existen.
- [x] 2.2 **GREEN** — Ampliar `RedmineMembership` con `group_id`, `group_name`, `is_group` y las propiedades `principal_id`/`display_name`; hacer pasar 2.1 sin cambiar el parseo todavía.
- [x] 2.3 **RED** — Añadir `test_membresia_de_grupo` con la forma real `{"id": 4, "group": {"id": 12, "name": "Soporte"}, "roles": [...]}` y esperar `group_id=12`, `group_name="Soporte"`, `is_group=True`, `principal_id=12`, `display_name="Soporte"`, `user_id=0`, `user_name=""`; verificar que falla (hoy el objeto queda en 0 y "").
- [x] 2.4 **GREEN** — Parsear en `get_project_memberships()` la clave `group` cuando no hay `user`; hacer pasar 2.3.
- [x] 2.5 **RED** — Añadir `test_membresia_sin_usuario_ni_grupo_se_descarta`, `test_respuesta_sin_memberships_devuelve_lista_vacia` y `test_descarta_grupo_sin_id` (grupo con `group: {}` o sin `id`); verificar que fallan.
- [x] 2.6 **GREEN** — Descartar las entradas sin principal válido y registrar el caso a nivel debug; devolver lista vacía cuando falta la clave `memberships`; hacer pasar 2.5.
- [x] 2.7 **RED** — Añadir `test_una_sola_peticion_sin_groups_json` que asegure que `get_project_memberships(42)` solo llama a `/projects/42/memberships.json` con `limit=200`; verificar que falla si se introduce una segunda llamada.
- [x] 2.8 **GREEN** — Dejar la implementación con una única petición; hacer pasar 2.7.
- [x] 2.9 **RED** — Añadir `test_orden_de_miembros_conserva_respuesta` con membresías de usuario y grupo mezcladas; verificar que falla si se reordena.

## 3. Helper de extracción de principal (TDD)

- [x] 3.1 **RED** — Crear `tests/test_members_helper.py` con `test_principal_de_membresia_con_propiedades` (usa una `RedmineMembership` de grupo) y `test_principal_de_objeto_legacy_sin_atributos_nuevos` (usa `SimpleNamespace(user_id=1, user_name="Ana")` y espera `(1, "Ana")`); verificar que falla porque `app/utils/members.py` no existe.
- [x] 3.2 **GREEN** — Crear `app/utils/members.py` con `principal_de(membresia) -> tuple[int, str]` usando `principal_id`/`display_name` y respaldo `getattr` a `user_id`/`user_name`; hacer pasar 3.1.
- [x] 3.3 **RED** — Añadir `test_principal_de_descarta_principal_cero` (membresía sin principal → `(0, "")`) para fijar el criterio de filtrado.

## 4. Filtro "Asignado a" con grupos

- [x] 4.1 **RED** — En `tests/test_main_window.py`, añadir `test_miembros_incluyen_grupos_deduplicados` con `SimpleNamespace` de usuario y `RedmineMembership`/`SimpleNamespace` de grupo en dos proyectos, esperando `populate_assignees([(1, "Ana"), (12, "Soporte")])`; verificar que falla porque la línea `:449` descarta el grupo.
- [x] 4.2 **GREEN** — Sustituir en `_cargar_miembros_proyecto` la comprensión `[(m.user_id, m.user_name) for m in mbs if m.user_id]` por el helper de 3.2 con dedupe por `principal_id`; hacer pasar 4.1 y mantener verde `test_miembros_agregados_y_deduplicados`.
- [x] 4.3 **RED** — Añadir `test_grupo_que_ya_no_es_miembro_descarta_seleccion` (proyecto que devuelve solo usuario y filtro con el grupo marcado) esperando que el filtro no conserve el ID huérfano; verificar que falla.
- [x] 4.4 **GREEN** — Asegurar que la ruta de recarga del filtro reaplica `populate_assignees` con la lógica existente de descarte de IDs huérfanos de `MultiSelectCombo`; hacer pasar 4.3.
- [x] 4.5 **RED** — En `tests/test_mejoras_filtros.py`, añadir `test_filtro_asignado_a_ofrece_grupo` (poblar `FilterBar` con `(7, "Ana")` y `(12, "Soporte")` y comprobar que ambos están en el combo) y `test_filtro_asignado_a_filtra_por_grupo` (selección única del grupo → `get_issues` recibe `assigned_to_id` con 12); verificar que fallan si `FilterBar` tiene algún filtro por tipo.
- [x] 4.6 **GREEN** — Ajustar lo mínimo en `FilterBar`/`MainWindow` si hiciera falta; no debe requerirse cambio en `MultiSelectCombo`.

## 5. Filtrado y asignación por ID de grupo en el cliente Redmine

- [x] 5.1 **RED** — En `tests/test_redmine_client.py`, añadir `test_get_issues_assigned_to_id_grupo_unico` (espera `params["assigned_to_id"] == 12`) y `test_get_issues_varios_asignados_incluye_grupo` (espera filtrado client-side OR con 7 y 12); verificar que fallan si el cliente distingue tipos.
- [x] 5.2 **GREEN** — Confirmar que no hace falta cambio de implementación en `get_issues` y dejar los tests en verde.
- [x] 5.3 **RED** — Añadir `test_get_issues_grupo_mezclado_con_sin_asignar` (`["!*", 12]` → tareas sin asignar y del grupo) y `test_assign_issue_con_grupo_y_notas` (PUT con `assigned_to_id=12`); verificar que fallan si algún punto asume usuario.
- [x] 5.4 **GREEN** — Corregir la implementación solo si 5.1/5.3 destapan un punto que asuma usuario.

## 6. Selectores de asignación

- [x] 6.1 **RED** — En `tests/test_task_dialog_members.py`, añadir `test_grupo_en_lista_de_asignacion` (miembros `[(1, "Ana"), (12, "Soporte")]` → el combo contiene "Soporte" tras "(Sin asignar)" y el usuario actual) y `test_grupo_se_ordena_alfabeticamente_junto_al_resto`; verificar que fallan si el diálogo filtra por tipo.
- [x] 6.2 **GREEN** — En `app/dialogs/task_dialog.py`, sustituir `_load_members_for_project` para usar el helper de 3.2 y revisar `_populate_members` para mantener el orden `(Sin asignar)`, usuario actual, resto por `(nombre.lower(), id)`; hacer pasar 6.1 sin romper los 5 tests existentes.
- [x] 6.3 **RED** — Añadir `test_precarga_de_tarea_asignada_a_grupo` (task_data con `assigned_to_id=12` → `currentData() == 12`) y `test_crear_tarea_envia_id_de_grupo` (selección del grupo → payload con `assigned_to_id=12`); verificar que fallan.
- [x] 6.4 **GREEN** — Verificar que la precarga y el payload ya funcionan con IDs enteros y ajustar solo lo necesario.
- [x] 6.5 **RED** — En `tests/test_assign_dialog.py`, añadir `test_dialogo_muestra_grupo` y `test_dialogo_no_muestra_entrada_vacia_id_cero`, y en `tests/test_main_window.py` un test de `_asignar_tarea` que asegure que `AssignDialog` recibe la lista sin entradas con `principal_id == 0`; verificar que fallan con la línea `:1359` actual.
- [x] 6.6 **GREEN** — En `app/main_window.py:1358-1359`, aplicar el helper de 3.2 antes de construir `AssignDialog`; hacer pasar 6.5.
- [x] 6.7 **RED** — Añadir test de copiar/mover tarea a un proyecto destino con grupos (`tests/test_main_window.py`) esperando que los miembros del destino incluyan el grupo; verificar que falla con la línea `:1219`.
- [x] 6.8 **GREEN** — Aplicar el helper en la ruta de copiar tarea (y en las de crear `:950` y editar `:1103`) manteniendo el contrato actual.

## 7. Nombres en tabla y menú contextual rápido

- [x] 7.1 **RED** — Añadir `test_contexto_tabla_resuelve_nombre_de_grupo` en `tests/test_main_window.py`: proyecto con usuario 7 "Ana" y grupo 12 "Soporte" → `set_context_data` recibe un mapa con `12 -> "Soporte"`, `7 -> "Ana"` y sin la clave `0`; verificar que falla con `:1617`.
- [x] 7.2 **GREEN** — Aplicar el helper de 3.2 en `_update_task_table_context`; hacer pasar 7.1.
- [x] 7.3 **RED** — Añadir test de menú contextual rápido con un ID frecuente 12 presente en el mapa de nombres → la acción se rotula "Soporte" y no "Usuario #12" (`tests/test_task_table_copy_project.py` o nuevo `tests/test_task_table_asignado.py`); verificar que falla.
- [x] 7.4 **GREEN** — Ajustar solo el punto de resolución de nombre si hiciera falta (leer `_frequent_people_names`), sin cambiar la API de `set_context_data`.
- [x] 7.5 **RED** — Añadir test de homónimos en el mapa (`3 -> "Soporte"` y `12 -> "Soporte"` coexisten); verificar que falla si se usa una clave agregada por nombre.

## 8. Preservación y regresión

- [x] 8.1 Confirmar que `_report_users` sigue excluyendo grupos con un test nuevo (`test_report_users_excluye_grupos`) y que el test existente de `_report_users` (~`:1505`) permanece verde sin tocarlo.
- [x] 8.2 Confirmar que el autocompletado `@` de `TaskDialog` y `CommentsWidget` sigue funcionando con la lista de miembros resultante (tests existentes en `tests/test_comments_widget.py` y `tests/test_ux_redmine.py`).
- [x] 8.3 Confirmar que la persistencia del filtro con IDs de usuario no cambia y que un ID de grupo persiste y se restaura si el grupo sigue siendo miembro.
- [x] 8.4 Ejecutar la suite completa: `QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q` en verde.
- [x] 8.5 Revisar docstrings y comentarios nuevos en español y el uso de `logger.warning` en fallos de carga no fatales, según el estilo del repo.
