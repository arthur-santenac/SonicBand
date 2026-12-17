from backend import seed_demo
from backend.models import Evenement, EvenementEquipement, Morceau, Participation
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def test_donnees_de_demo(engine, monkeypatch):
    """Le script remplit une base neuve une seule fois, sans accès à internet."""
    monkeypatch.setattr(seed_demo, "engine", engine)
    monkeypatch.setattr(seed_demo, "_photo_groupe", lambda _nom: ("image/png", b"x"))
    assert seed_demo.seed_demo_data() is True
    assert seed_demo.seed_demo_data() is False

    with Session(engine) as db:

        def nombre(condition):
            return db.scalar(select(func.count()).where(condition))

        assert nombre(Evenement.id_serie.is_not(None)) == 4
        assert nombre(Evenement.etat_event.is_not(None)) == len(seed_demo.ETATS)
        assert nombre(EvenementEquipement.apporte_par.is_not(None)) == len(
            seed_demo.CHECKLIST
        )
        assert nombre(Participation.commentaire.is_not(None)) == len(
            seed_demo.COMMENTAIRES
        )
        sans_duree = db.scalars(
            select(Morceau.titre_song).where(Morceau.duree_song.is_(None))
        )
        assert list(sans_duree) == ["'39"]
