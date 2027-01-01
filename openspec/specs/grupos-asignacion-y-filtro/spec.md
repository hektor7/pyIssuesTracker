## Purpose

Definir el soporte de grupos de proyecto como asignados en PyIssuesTracker: modelo de membresía, filtro "Asignado a" con grupos, selectores de asignación, resolución de nombres y filtrado/asignación por ID de grupo en el cliente Redmine.

## Requirements

### Requirement: Modelo de membresía con soporte de grupos
`RedmineMembership` SHALL representar tanto las membresías de usuario como las de grupo de un proyecto, conservando `user_id` y `user_name` para las personas y añadiendo la identidad del grupo. El modelo SHALL exponer `principal_id` (ID entero utilizable como `assigned_to_id`) y `display_name` para ambos tipos.

#### Scenario: Membresía de usuario
- **WHEN** la API devuelve `{"id": 3, "user": {"id": 7, "name": "Ana"}, "roles": [...], "project": {"id": 42}}`
- **THEN** la membresía resultante tiene `id == 3`, `user_id == 7`, `user_name == "Ana"`, `is_group` falso
- **AND** `principal_id == 7` y `display_name == "Ana"`

#### Scenario: Membresía de grupo
- **WHEN** la API devuelve `{"id": 4, "group": {"id": 12, "name": "Soporte"}, "roles": [...], "project": {"id": 42}}`
- **THEN** la membresía resultante tiene `id == 4`, `group_id == 12`, `group_name == "Soporte"`, `is_group` verdadero
- **AND** `principal_id == 12` y `display_name == "Soporte"`
- **AND** `user_id == 0` y `user_name == ""`

#### Scenario: Membresía sin usuario ni grupo
- **WHEN** un elemento de `memberships` no contiene ni `user` ni `group`
- **THEN** esa membresía se descarta y no se añade al resultado
- **AND** la carga no lanza ninguna excepción

#### Scenario: Respuesta sin clave `memberships`
- **WHEN** la respuesta del endpoint no contiene la clave `memberships`
- **THEN** `get_project_memberships()` devuelve una lista vacía

#### Scenario: Una sola petición por proyecto
- **WHEN** se llama a `get_project_memberships(42)`
- **THEN** se realiza `GET /projects/42/memberships.json` con `limit=200`
- **AND** no se realiza ninguna petición adicional a `/groups.json`

#### Scenario: Orden de los miembros devueltos
- **WHEN** la API devuelve membresías de usuario y de grupo mezcladas
- **THEN** `get_project_memberships()` devuelve todas las válidas conservando el orden de la respuesta

### Requirement: Filtro "Asignado a" con grupos del proyecto
El filtro "Asignado a:" del `FilterBar` SHALL incluir los grupos miembros de los proyectos seleccionados además de los usuarios, y SHALL permitir seleccionar uno o varios grupos.

#### Scenario: Grupos en la lista del filtro
- **WHEN** el proyecto seleccionado tiene el miembro usuario "Ana" (id 7) y el miembro grupo "Soporte" (id 12)
- **THEN** el desplegable "Asignado a:" ofrece "Ana" y "Soporte" junto a las opciones fijas

#### Scenario: Filtrar por un grupo
- **WHEN** el usuario marca sólo el grupo "Soporte" en el filtro "Asignado a:"
- **THEN** la búsqueda de tareas se hace con el ID del grupo (12)
- **AND** la tabla muestra las tareas asignadas al grupo "Soporte"

#### Scenario: Filtrar por usuario y grupo a la vez
- **WHEN** el usuario marca "Ana" y el grupo "Soporte"
- **THEN** la tabla muestra las tareas asignadas a Ana O al grupo "Soporte"

#### Scenario: Grupo homónimo de un usuario
- **WHEN** el proyecto tiene un usuario y un grupo con el mismo nombre
- **THEN** el filtro ofrece las dos entradas y cada una se asocia a su propio ID

#### Scenario: Deduplicación entre varios proyectos
- **WHEN** dos proyectos seleccionados comparten el mismo grupo miembro
- **THEN** el filtro muestra ese grupo una sola vez

#### Scenario: Grupo que ya no es miembro
- **WHEN** un grupo marcado en el filtro deja de ser miembro de los proyectos seleccionados
- **THEN** la selección de ese grupo se descarta y no se envía su ID a la API

#### Scenario: Error al cargar las membresías de un proyecto
- **WHEN** falla la carga de membresías de uno de los proyectos seleccionados
- **THEN** se registra un aviso, el resto de proyectos sigue aportando miembros y la aplicación no falla

### Requirement: Grupos en los selectores de asignación
Los selectores de asignación SHALL ofrecer los grupos miembros del proyecto junto con los usuarios: el `TaskDialog` en creación, edición y copia de tarea, el `AssignDialog` y el menú contextual rápido de la tabla.

#### Scenario: Diálogo de crear tarea con grupos
- **WHEN** se abre el diálogo de nueva tarea para un proyecto con el grupo "Soporte"
- **THEN** el combo "Asignado a" ofrece el grupo "Soporte" después de "(Sin asignar)" y del usuario actual (si es miembro)

#### Scenario: Crear tarea asignada a un grupo
- **WHEN** el usuario selecciona el grupo "Soporte" y acepta el diálogo
- **THEN** la creación envía `assigned_to_id` con el ID del grupo (12)

#### Scenario: Editar tarea asignada a un grupo
- **WHEN** se abre para editar una tarea cuyo `assigned_to_id` es el grupo 12
- **THEN** el combo "Asignado a" muestra preseleccionado el grupo "Soporte"
- **AND** al aceptar sin cambios la asignación no se altera

#### Scenario: Copiar tarea a otro proyecto con grupos
- **WHEN** se copia una tarea a un proyecto destino que tiene grupos miembros
- **THEN** el combo "Asignado a" del destino incluye los grupos del proyecto destino

#### Scenario: Asignación desde `AssignDialog`
- **WHEN** el usuario abre `AssignDialog` para una tarea de un proyecto con el grupo "Soporte"
- **THEN** el combo de selección ofrece "Soporte" y no muestra ninguna entrada vacía con ID 0
- **AND** al confirmar con "Soporte" se llama a `assign_issue` con el ID 12

#### Scenario: Asignación desde el menú contextual rápido
- **WHEN** el usuario abre el menú de asignación rápida de una tarea cuyo proyecto tiene un ID frecuente que es el grupo "Soporte"
- **THEN** la opción del menú muestra "Soporte"
- **AND** al confirmar se llama a `assign_issue` con el ID 12

#### Scenario: ID frecuente que no es miembro del proyecto actual
- **WHEN** el menú contextual rápido muestra un ID frecuente que no es miembro del proyecto de la tarea
- **THEN** la opción conserva el respaldo actual y el menú no falla

### Requirement: Resolución de nombres de grupos
El sistema SHALL resolver el nombre visible de un asignado (usuario o grupo) en la tabla y en el menú contextual rápido, y SHALL NOT mostrar el respaldo "Usuario #<id>" cuando el ID corresponde a un miembro del proyecto.

#### Scenario: Mapa de nombres del contexto de la tabla
- **WHEN** `_update_task_table_context` carga los miembros de un proyecto con el grupo 12 "Soporte" y el usuario 7 "Ana"
- **THEN** el mapa de nombres contiene `12 -> "Soporte"` y `7 -> "Ana"`
- **AND** no contiene la entrada `0 -> ""`

#### Scenario: Tarea asignada a un grupo en la tabla
- **WHEN** una tarea está asignada al grupo 12
- **THEN** la columna "Asignado a" muestra el nombre de asignado que devuelve Redmine, sin "Usuario #12"

#### Scenario: Grupo homónimo en el mapa de nombres
- **WHEN** el proyecto tiene el usuario "Soporte" (id 3) y el grupo "Soporte" (id 12)
- **THEN** el mapa contiene `3 -> "Soporte"` y `12 -> "Soporte"` sin sobrescribirse entre sí

### Requirement: Filtrado y asignación por ID de grupo en el cliente Redmine
`RedmineClient` SHALL aceptar IDs de grupo en cualquier parámetro de asignado, sin distinguirlos de los IDs de usuario.

#### Scenario: Filtro por un solo grupo
- **WHEN** se llama a `get_issues(assigned_to_id=[12])`
- **THEN** la consulta envía `assigned_to_id=12`

#### Scenario: Filtro por varios asignados incluyendo un grupo
- **WHEN** se llama a `get_issues(assigned_to_id=[7, 12])`
- **THEN** el filtrado client-side (OR) conserva las tareas cuyo `assigned_to_id` es 7 o 12

#### Scenario: Grupo mezclado con "Sin asignar"
- **WHEN** se llama a `get_issues(assigned_to_id=["!*", 12])`
- **THEN** el resultado incluye las tareas sin asignar y las asignadas al grupo 12

#### Scenario: Asignación a un grupo con comentario
- **WHEN** se llama a `assign_issue(issue_id=42, assigned_to_id=12, notes="Asignado al equipo")`
- **THEN** se envía `PUT /issues/42.json` con `{"issue": {"assigned_to_id": 12, "notes": "Asignado al equipo"}}`

#### Scenario: Edición de tarea con grupos y usuarios en el payload
- **WHEN** se actualiza una tarea con `assigned_to_id=12`
- **THEN** el payload enviado a Redmine contiene el entero 12 sin transformación

### Requirement: Preservación de los listados de personas
El sistema SHALL seguir tratando como usuarios los listados de personas —"Usuarios implicados" del informe y su exportación— sin incluir grupos, y SHALL conservar sin cambios el resultado para las membresías de usuario.

#### Scenario: Informe sin grupos
- **WHEN** `_report_users()` carga un proyecto con el usuario "Ana" (id 7) y el grupo "Soporte" (id 12)
- **THEN** la lista devuelta contiene sólo a Ana

#### Scenario: Membresías de usuario sin cambios
- **WHEN** `get_project_memberships()` procesa membresías de usuario
- **THEN** el resultado conserva los mismos `user_id` y `user_name` que antes del cambio

#### Scenario: Selección persistida del filtro
- **WHEN** el filtro "Asignado a" tenía guardada una selección de IDs de usuario
- **THEN** al reabrir la aplicación se restaura igual que antes del cambio

#### Scenario: Miembros con objetos sin los atributos nuevos
- **WHEN** un consumidor recibe miembros que solo exponen `user_id` y `user_name`
- **THEN** el miembro se sigue tratando como usuario y no se produce ningún error

### Requirement: Orden y etiqueta de las entradas de asignación
Los selectores de asignación SHALL mantener "(Sin asignar)" en primera posición, el usuario actual autenticado en segunda (si es miembro) y a continuación el resto de miembros —usuarios y grupos mezclados— ordenados alfabéticamente por nombre sin distinguir mayúsculas, con desempate por ID ascendente. La etiqueta SHALL ser el nombre devuelto por Redmine, sin prefijos añadidos.

#### Scenario: Grupo junto al resto de miembros
- **WHEN** los miembros del proyecto son el usuario actual "Bob" (id 2), "Ana" (id 1) y el grupo "Soporte" (id 12)
- **THEN** el combo muestra "(Sin asignar)", "Bob", "Ana" y "Soporte" en ese orden

#### Scenario: Desempate entre homónimos
- **WHEN** el proyecto tiene el usuario "Soporte" (id 3) y el grupo "Soporte" (id 12)
- **THEN** ambas entradas aparecen y el orden entre ellas es determinista por ID ascendente

#### Scenario: Usuario actual no es miembro
- **WHEN** el usuario actual no pertenece al proyecto
- **THEN** no se añade entrada especial y todos los miembros, incluidos los grupos, quedan en orden alfabético
