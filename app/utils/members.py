"""Utilidades para membresías de proyecto Redmine (usuarios y grupos).

Centraliza la extracción del principal de una membresía (decisión D2 del
cambio soportar-grupos-en-asignacion-y-filtro): usa ``principal_id`` y
``display_name`` cuando el objeto los expone y cae a ``user_id``/``user_name``
para objetos legacy o mocks que solo tienen esos atributos.
"""


def principal_de(membresia) -> tuple[int, str]:
    """Devuelve ``(principal_id, display_name)`` de una membresía.

    Tolera objetos sin ``principal_id``/``display_name`` (mocks, datos
    antiguos o ``SimpleNamespace`` de tests) cayendo a ``user_id``/``user_name``.

    Args:
        membresia: Objeto con la identidad de un miembro de proyecto.

    Returns:
        tuple[int, str]: ID del principal (usuario o grupo) y su nombre visible.
            ``(0, "")`` si no tiene principal válido.
    """
    principal_id = getattr(membresia, "principal_id", None)
    display_name = getattr(membresia, "display_name", None)
    if principal_id is None or display_name is None:
        return (
            getattr(membresia, "user_id", 0),
            getattr(membresia, "user_name", ""),
        )
    return principal_id, display_name
