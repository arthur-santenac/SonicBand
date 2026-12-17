#!/usr/bin/env python3
"""Journal de bord de Claude Code pour SonicBand.

Écrit dans .claude/journal/journal.md, pour lecture humaine uniquement :
la date et l'heure de chaque demande, les sous-agents et skills utilisés,
les hooks qui ont réagi, les fichiers modifiés, la durée et le résumé final.

Appelé par les hooks de .claude/settings.json (UserPromptSubmit, PreToolUse,
PostToolUse, Stop), ou depuis un autre hook :
    python3 journal.py hook "message"
Ne bloque jamais Claude : toute erreur est ignorée et le script sort en 0.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
DOSSIER = ROOT / ".claude" / "journal"
JOURNAL = DOSSIER / "journal.md"
ETAT = DOSSIER / ".etat.json"

OUTILS_FICHIERS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
OUTILS_AGENTS = {"Task", "Agent"}


def heure() -> str:
    return datetime.now().strftime("%H:%M")


def ecrire(texte: str) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(texte)


def lire_etat() -> dict:
    try:
        return json.loads(ETAT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def sauver_etat(etat: dict) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    ETAT.write_text(json.dumps(etat, ensure_ascii=False), encoding="utf-8")


def relatif(chemin: str) -> str:
    try:
        return str(Path(chemin).resolve().relative_to(ROOT.resolve()))
    except (ValueError, OSError):
        return chemin


def couper(texte: str, limite: int) -> str:
    texte = texte.strip()
    return texte if len(texte) <= limite else texte[:limite].rstrip() + " […]"


def citer(texte: str) -> str:
    return "\n".join("> " + ligne for ligne in texte.splitlines()) or ">"


def dernier_message(transcript: str) -> str:
    """Dernier texte écrit par Claude dans la conversation principale."""
    texte = ""
    try:
        with open(transcript, encoding="utf-8") as f:
            for ligne in f:
                try:
                    entree = json.loads(ligne)
                except ValueError:
                    continue
                if entree.get("type") != "assistant":
                    continue
                contenu = entree.get("message", {}).get("content", [])
                if isinstance(contenu, str):
                    morceaux = [contenu]
                else:
                    morceaux = [
                        c.get("text", "")
                        for c in contenu
                        if isinstance(c, dict) and c.get("type") == "text"
                    ]
                bloc = "\n".join(m for m in morceaux if m.strip())
                if bloc.strip():
                    texte = bloc
    except (OSError, TypeError):
        pass
    return texte


def debut_demande(donnees: dict) -> None:
    maintenant = datetime.now()
    sauver_etat({"debut": maintenant.isoformat(), "fichiers": []})
    demande = couper(donnees.get("prompt", ""), 600)
    ecrire(
        f"\n---\n\n## {maintenant.strftime('%d/%m/%Y à %H:%M')}\n\n"
        f"**Demande :**\n\n{citer(demande)}\n\n"
    )


def outil_avant(donnees: dict) -> None:
    nom = donnees.get("tool_name", "")
    entree = donnees.get("tool_input", {}) or {}
    if nom in OUTILS_AGENTS:
        agent = entree.get("subagent_type") or "general-purpose"
        but = entree.get("description", "")
        ecrire(f"- {heure()} · Sous-agent **{agent}** : {but}\n")
    elif nom == "Skill":
        ecrire(f"- {heure()} · Skill **/{entree.get('skill', '?')}**\n")


def outil_apres(donnees: dict) -> None:
    if donnees.get("tool_name") not in OUTILS_FICHIERS:
        return
    entree = donnees.get("tool_input", {}) or {}
    chemin = entree.get("file_path") or entree.get("notebook_path")
    if not chemin:
        return
    etat = lire_etat()
    fichiers = etat.setdefault("fichiers", [])
    chemin = relatif(chemin)
    if chemin not in fichiers:
        fichiers.append(chemin)
        sauver_etat(etat)


def fin_demande(donnees: dict) -> None:
    etat = lire_etat()
    lignes = []

    if donnees.get("stop_hook_active"):
        lignes.append(f"- {heure()} · Reprise après le blocage d'un hook")

    fichiers = etat.get("fichiers", [])
    if fichiers:
        lignes.append(f"- Fichiers modifiés ({len(fichiers)}) :")
        lignes += [f"  - `{f}`" for f in fichiers]

    duree = ""
    try:
        minutes = (datetime.now() - datetime.fromisoformat(etat["debut"])).seconds // 60
        duree = f" · durée {minutes} min" if minutes else " · moins d'une minute"
    except (KeyError, ValueError):
        pass

    resume = couper(dernier_message(donnees.get("transcript_path", "")), 1500)
    texte = "\n".join(lignes) + ("\n" if lignes else "")
    texte += f"\n**Fin à {heure()}{duree}. Ce que Claude a fait :**\n\n"
    texte += (citer(resume) if resume else "> (pas de résumé)") + "\n"
    ecrire(texte)

    etat["fichiers"] = []
    sauver_etat(etat)


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "hook":
        ecrire(f"- {heure()} · Hook : {sys.argv[2]}\n")
        return

    donnees = json.load(sys.stdin)
    evenement = donnees.get("hook_event_name")
    actions = {
        "UserPromptSubmit": debut_demande,
        "PreToolUse": outil_avant,
        "PostToolUse": outil_apres,
        "Stop": fin_demande,
    }
    if evenement in actions:
        actions[evenement](donnees)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # le journal ne doit jamais gêner Claude
        pass
    sys.exit(0)
