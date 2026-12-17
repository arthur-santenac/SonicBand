from backend.models import Activite


def test_activite_columns():
    assert Activite.__tablename__ == "activite"
    assert set(Activite.__table__.columns.keys()) == {
        "id_activite",
        "id_grp",
        "id_user",
        "action",
        "cible",
        "date_activite",
    }
