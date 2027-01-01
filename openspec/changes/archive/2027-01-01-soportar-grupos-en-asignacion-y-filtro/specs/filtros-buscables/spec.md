## MODIFIED Requirements

### Requirement: Filtro de Asignado a con multiselección
El sistema SHALL permitir seleccionar múltiples asignados en el filtro "Asignado a" del `FilterBar`, entendiendo por asignado tanto un usuario como un grupo miembro de los proyectos seleccionados. El widget de asignado SHALL mostrar checkboxes para cada miembro del proyecto y permitir marcar y desmarcar varios.

#### Scenario: Seleccionar múltiples asignados
- **WHEN** el usuario abre el dropdown de "Asignado a" y marca los checkboxes de "Ana" y "Carlos"
- **THEN** el botón del filtro muestra "2 seleccionados" o los nombres de los seleccionados
- **AND** la tabla se refresca mostrando tareas asignadas a Ana O a Carlos

#### Scenario: Incluir "Sin asignar" junto con miembros
- **WHEN** el usuario marca "Sin asignar" y también marca "Ana"
- **THEN** la tabla muestra tareas sin asignar Y tareas asignadas a Ana

#### Scenario: Incluir "Asignado a mí" junto con miembros
- **WHEN** el usuario marca "Asignado a mí" y también marca "Carlos"
- **THEN** la tabla muestra tareas asignadas al usuario actual Y tareas asignadas a Carlos

#### Scenario: Incluir un grupo miembro del proyecto
- **WHEN** el proyecto seleccionado tiene el grupo miembro "Soporte"
- **THEN** el dropdown de "Asignado a" ofrece "Soporte" como una opción marcable más

#### Scenario: Filtrar por un grupo
- **WHEN** el usuario marca sólo el grupo "Soporte"
- **THEN** la tabla muestra las tareas asignadas al ID de ese grupo

#### Scenario: Filtrar por un grupo y un usuario
- **WHEN** el usuario marca el grupo "Soporte" y el usuario "Ana"
- **THEN** la tabla muestra las tareas asignadas al grupo O a Ana

#### Scenario: Desmarcar todos los asignados
- **WHEN** el usuario desmarca todos los checkboxes en el filtro "Asignado a"
- **THEN** el filtro equivale a "(Todos)" — no se aplica filtro por asignado
- **AND** la tabla muestra tareas de cualquier asignado

#### Scenario: Persistencia de múltiples asignados
- **WHEN** el usuario selecciona "Ana" y "Carlos", cierra la app y la vuelve a abrir
- **THEN** el filtro "Asignado a" muestra a Ana y Carlos como seleccionados
- **AND** la tabla muestra las tareas filtradas por esos asignados
