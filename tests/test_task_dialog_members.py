"""Tests para _populate_members en TaskDialog."""

from unittest.mock import MagicMock, patch

import pytest
from PyQt6.QtWidgets import QDialog

from app.dialogs.task_dialog import TaskDialog
from app.services.redmine_client import RedmineMembership


class TestPopulateMembers:
    """Tests para el orden de miembros en TaskDialog._populate_members."""

    @pytest.fixture
    def dialog(self, qapp):
        """Crea un TaskDialog con current_user_id=2."""
        dlg = TaskDialog(current_user_id=2)
        return dlg

    def test_current_user_first(self, dialog):
        """El usuario actual debe aparecer primero en la lista (después de 'Sin asignar')."""
        members = [(1, "Alice"), (2, "Bob"), (3, "Charlie")]
        dialog._populate_members(members)
        # Índice 0 = "(Sin asignar)", Índice 1 = usuario actual
        assert dialog._assigned_combo.itemText(0) == "(Sin asignar)"
        assert dialog._assigned_combo.itemText(1) == "Bob"

    def test_other_members_sorted_alphabetically(self, dialog):
        """Los demás miembros deben ordenarse alfabéticamente."""
        members = [(1, "Charlie"), (2, "Bob"), (3, "Alice")]
        dialog._populate_members(members)
        # Índice 0 = "(Sin asignar)", Índice 1 = Bob (actual), resto alfabético
        assert dialog._assigned_combo.itemText(0) == "(Sin asignar)"
        assert dialog._assigned_combo.itemText(1) == "Bob"
        assert dialog._assigned_combo.itemText(2) == "Alice"
        assert dialog._assigned_combo.itemText(3) == "Charlie"

    def test_current_user_not_in_members(self, dialog):
        """Si el usuario actual no está en miembros, solo orden alfabético."""
        members = [(1, "Charlie"), (5, "Alice")]
        dialog._populate_members(members)
        assert dialog._assigned_combo.itemText(0) == "(Sin asignar)"
        assert dialog._assigned_combo.itemText(1) == "Alice"
        assert dialog._assigned_combo.itemText(2) == "Charlie"

    def test_empty_members_list(self, dialog):
        """Lista vacía de miembros solo muestra '(Sin asignar)'."""
        dialog._populate_members([])
        assert dialog._assigned_combo.count() == 1
        assert dialog._assigned_combo.itemText(0) == "(Sin asignar)"

    def test_no_current_user_id(self, qapp):
        """Sin current_user_id, todos los miembros en orden alfabético."""
        dlg = TaskDialog(current_user_id=None)
        members = [(1, "Charlie"), (2, "Alice"), (3, "Bob")]
        dlg._populate_members(members)
        assert dlg._assigned_combo.itemText(0) == "(Sin asignar)"
        assert dlg._assigned_combo.itemText(1) == "Alice"
        assert dlg._assigned_combo.itemText(2) == "Bob"
        assert dlg._assigned_combo.itemText(3) == "Charlie"

    def test_populate_fields_precarga_assigned_to_id(self, qapp):
        """_populate_fields debe preseleccionar assigned_to_id del task_data."""
        task_data = {
            "assigned_to_id": 5,
            "subject": "Test",
            "description": "",
            "project_id": 1,
            "tracker_id": 1,
            "priority_id": 2,
            "category_id": 0,
            "start_date": "",
            "due_date": "",
            "done_ratio": 0,
            "status_id": 1,
        }
        members = [(5, "Juan"), (7, "Maria")]
        dlg = TaskDialog(
            task_data=task_data,
            members=members,
        )
        # _populate_fields se llama desde __init__, así que ya debe estar seleccionado
        assert dlg._assigned_combo.currentData() == 5


class TestGruposEnAsignacion:
    """Los grupos miembros del proyecto se ofrecen como un asignado más."""

    def test_grupo_en_lista_de_asignacion(self, qapp):
        """_load_members_for_project incluye el grupo devuelto por Redmine."""
        redmine = MagicMock()
        redmine.get_project_memberships.return_value = [
            RedmineMembership(id=1, user_id=1, user_name="Ana"),
            RedmineMembership(id=2, group_id=12, group_name="Soporte", is_group=True),
        ]
        dlg = TaskDialog(redmine_client=redmine, current_user_id=1)

        dlg._load_members_for_project(42)

        texts = [
            dlg._assigned_combo.itemText(i)
            for i in range(dlg._assigned_combo.count())
        ]
        assert texts == ["(Sin asignar)", "Ana", "Soporte"]
        assert dlg._assigned_combo.itemData(2) == 12

    def test_grupo_se_ordena_alfabeticamente_junto_al_resto(self, qapp):
        """El grupo se ordena alfabéticamente con el resto, tras el usuario actual."""
        dlg = TaskDialog(current_user_id=2)
        members = [(2, "Bob"), (12, "Soporte"), (1, "Ana"), (3, "Luis")]

        dlg._populate_members(members)

        texts = [
            dlg._assigned_combo.itemText(i)
            for i in range(dlg._assigned_combo.count())
        ]
        assert texts == ["(Sin asignar)", "Bob", "Ana", "Luis", "Soporte"]

    def test_homonimos_se_ordenan_por_id_ascendente(self, qapp):
        """Usuario y grupo con el mismo nombre coexisten y desempatan por ID."""
        dlg = TaskDialog(current_user_id=99)

        dlg._populate_members([(12, "Soporte"), (3, "Soporte")])

        data = [
            dlg._assigned_combo.itemData(i)
            for i in range(dlg._assigned_combo.count())
        ]
        assert data == [0, 3, 12]

    def test_precarga_de_tarea_asignada_a_grupo(self, qapp):
        """Una tarea con assigned_to_id de grupo preselecciona el grupo."""
        task_data = {
            "assigned_to_id": 12,
            "subject": "Test",
            "description": "",
            "project_id": 1,
            "tracker_id": 1,
            "priority_id": 2,
            "category_id": 0,
            "start_date": "",
            "due_date": "",
            "done_ratio": 0,
            "status_id": 1,
        }

        dlg = TaskDialog(task_data=task_data, members=[(12, "Soporte")])

        assert dlg._assigned_combo.currentData() == 12
        assert dlg.assigned_to_id == 12
