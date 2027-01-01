"""Tests para app.utils.members.principal_de."""

from types import SimpleNamespace

from app.services.redmine_client import RedmineMembership
from app.utils.members import principal_de


class TestPrincipalDe:
    def test_principal_de_membresia_con_propiedades(self):
        """Una RedmineMembership de grupo devuelve su id y nombre de grupo."""
        m = RedmineMembership(
            id=4, group_id=12, group_name="Soporte", is_group=True
        )
        assert principal_de(m) == (12, "Soporte")

    def test_principal_de_objeto_legacy_sin_atributos_nuevos(self):
        """Un objeto con solo user_id/user_name se trata como usuario."""
        m = SimpleNamespace(user_id=1, user_name="Ana")
        assert principal_de(m) == (1, "Ana")

    def test_principal_de_descarta_principal_cero(self):
        """Una membresía sin principal devuelve (0, '') para poder filtrarla."""
        assert principal_de(RedmineMembership(id=9)) == (0, "")
        assert principal_de(SimpleNamespace(user_id=0, user_name="")) == (0, "")
