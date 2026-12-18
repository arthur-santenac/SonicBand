from backend.models import Inscription


def test_inscription_table_name():
    assert Inscription.__tablename__ == "inscription"


def test_inscription_columns():
    assert set(Inscription.__table__.columns.keys()) == {
        "email_insc",
        "nom_insc",
        "mdp_hash_insc",
        "jeton_hash_insc",
        "code_hash",
        "expire_le",
        "nb_essais",
        "nb_envois",
        "premier_envoi",
    }
