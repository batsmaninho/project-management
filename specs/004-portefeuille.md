# 004 — Fiche projet et vue portefeuille

Statut : **Implémentée** (API) — interface : voir [010-interface.md](010-interface.md)

Objectif : donner à la DSI et à la direction une vision consolidée de tous les projets,
ce qui manquait dans Monday (ou était payant).

## Fiche projet (sur chaque tableau)

| Champ | Valeurs |
|---|---|
| Chef de projet | un membre de l'espace |
| Commanditaire | texte libre (direction métier) |
| Phase | Idée, Cadrage, Réalisation, Clôture, Terminé, En pause |
| Météo | Vert, Orange, Rouge + commentaire |
| Priorité | Basse, Moyenne, Haute, Critique |
| Dates | début, fin prévue |
| Budget | prévu et consommé (€) |

- PORT-01 : Un membre de l'espace peut modifier la fiche projet ; un lecteur la consulte.
- PORT-02 : Le chef de projet doit être membre de l'espace.
- PORT-03 : La date de début doit précéder la date de fin.

## Indicateurs calculés

- PORT-10 : **Avancement** = éléments terminés ÷ total, d'après la **première** colonne statut (étiquettes « compte comme terminé »).
- PORT-11 : **Éléments en retard** = éléments non terminés dont une date est dépassée.
- PORT-12 : **Projet en retard** = date de fin dépassée et phase différente de « Terminé ».

## Vue portefeuille

- PORT-20 : Liste tous les projets des espaces dont l'utilisateur est membre (filtre possible par espace).
- PORT-21 : Pour chaque projet : espace, nom, chef de projet, phase, météo, priorité, dates, avancement, retards, budget.
- PORT-22 : Un utilisateur ne voit jamais les projets d'un espace dont il n'est pas membre.

## Questions ouvertes

- La DSI doit-elle voir **tous** les projets de l'entreprise, sans être membre des espaces ? (rôle « lecteur portefeuille » global)
- Indicateurs supplémentaires : charge / ressources, jalons, risques, ROI ?
- Historique de la météo (évolution semaine par semaine) ?
- Export du portefeuille (Excel, PDF pour un comité) ?
