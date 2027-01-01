"""Tests del menú contextual rápido de asignación de TaskTable.

Cubren que un ID frecuente que es un grupo del proyecto se rotula con su
nombre (sin "Usuario #id") y que los homónimos no se sobrescriben.
"""

from PyQt6.QtWidgets import QMenu

from app.widgets.task_table import TaskTable


def _make_issue(issue_id):
    return {
        "id": issue_id,
        "subject": f"Tarea {issue_id}",
        "due_date": "",
        "start_date": "",
        "status_name": "Nueva",
        "assigned_to_name": "",
        "done_ratio": 0,
        "project_id": 1,
        "project_name": "Proyecto",
        "author_name": "",
        "tracker_name": "Bug",
        "priority_name": "Normal",
        "category_name": "",
        "url": f"https://redmine.example.com/issues/{issue_id}",
        "description": "",
        "created_on": "",
        "updated_on": "",
    }


def _open_assign_menu(table, issue_id, monkeypatch):
    """Abre el menú contextual de la celda 'Asignado a' sin bloquear."""
    captured = {}

    def fake_exec(self, *args, **kwargs):
        captured["menu"] = self
        return None

    monkeypatch.setattr(QMenu, "exec", fake_exec)

    row = table._row_for_issue_id(issue_id)
    assert row is not None
    monkeypatch.setattr(table, "rowAt", lambda y, r=row: r)
    monkeypatch.setattr(table, "columnAt", lambda x: table.COL_ASSIGNED_TO)

    table._show_context_menu(table.viewport().rect().center())
    return captured["menu"]


class TestMenuAsignacionRapidaGrupos:
    def test_menu_asignacion_rapida_muestra_nombre_de_grupo(self, qapp, monkeypatch):
        """Un ID frecuente 12 presente en el mapa se rotula "Soporte"."""
        table = TaskTable()
        table.set_issues([_make_issue(3)])
        table.set_context_data(
            [], current_user_id=2, frequent_people_ids=[12],
            member_names={7: "Ana", 12: "Soporte"},
        )
        emitted = []
        table.cambio_rapido.connect(lambda *args: emitted.append(args))

        menu = _open_assign_menu(table, 3, monkeypatch)
        texts = [a.text() for a in menu.actions()]

        assert "Soporte" in texts
        assert "Usuario #12" not in texts

        action = next(a for a in menu.actions() if a.text() == "Soporte")
        action.trigger()
        assert emitted == [(3, "asignado", 12)]

    def test_menu_asignacion_rapida_mantiene_respaldo_si_no_es_miembro(
        self, qapp, monkeypatch
    ):
        """Un ID frecuente ausente del mapa conserva el respaldo "Usuario #id"."""
        table = TaskTable()
        table.set_issues([_make_issue(3)])
        table.set_context_data(
            [], current_user_id=2, frequent_people_ids=[9],
            member_names={12: "Soporte"},
        )

        menu = _open_assign_menu(table, 3, monkeypatch)
        texts = [a.text() for a in menu.actions()]

        assert "Usuario #9" in texts

    def test_menu_asignacion_rapida_homonimos_no_se_sobrescriben(
        self, qapp, monkeypatch
    ):
        """Dos IDs (3 y 12) con el mismo nombre coexisten y emiten su propio ID."""
        table = TaskTable()
        table.set_issues([_make_issue(3)])
        table.set_context_data(
            [], current_user_id=2, frequent_people_ids=[3, 12],
            member_names={3: "Soporte", 12: "Soporte"},
        )
        emitted = []
        table.cambio_rapido.connect(lambda *args: emitted.append(args))

        menu = _open_assign_menu(table, 3, monkeypatch)
        soporte_actions = [a for a in menu.actions() if a.text() == "Soporte"]

        assert len(soporte_actions) == 2
        soporte_actions[0].trigger()
        soporte_actions[1].trigger()
        assert emitted == [(3, "asignado", 3), (3, "asignado", 12)]
