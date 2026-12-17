#!/bin/sh
# Sauvegarde de la base du mode démo (service « sauvegarde » de docker-compose.prod.yml).
#   sh /sauvegarde.sh            une sauvegarde au démarrage, puis une par jour
#   sh /sauvegarde.sh une-fois   une seule sauvegarde, tout de suite
# Garde les SAUVEGARDES_GARDEES plus récentes dans /sauvegardes. La connexion vient des
# variables PGHOST, PGUSER, PGPASSWORD et PGDATABASE.
set -eu

DOSSIER=/sauvegardes
GARDEES=${SAUVEGARDES_GARDEES:-7}
# Les sauvegardes contiennent les e-mails et les mots de passe hachés.
umask 077

sauvegarder() {
    nom="$DOSSIER/sonicband-$(date -u +%Y%m%d-%H%M%S).dump"
    if pg_dump --format=custom --file="$nom.partiel"; then
        mv "$nom.partiel" "$nom"
        echo "Sauvegarde faite : $(basename "$nom")"
    else
        rm -f "$nom.partiel"
        echo "Échec de la sauvegarde" >&2
        return 1
    fi
    # Les noms commencent par la date : l'ordre alphabétique est l'ordre chronologique.
    ls -1 "$DOSSIER"/sonicband-*.dump | sort -r | tail -n +"$((GARDEES + 1))" | while read -r ancien; do
        rm -f -- "$ancien"
    done
}

if [ "${1:-}" = "une-fois" ]; then
    sauvegarder
    exit
fi

trap 'exit 0' TERM INT
while true; do
    sauvegarder || true
    sleep 86400 &
    wait $!
done
