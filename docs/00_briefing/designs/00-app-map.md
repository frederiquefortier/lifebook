# App map

Every screen the design prompts describe, and how they connect. The prompts in this folder
are the detail; this is the shape.

Three structural facts worth reading off the diagram.

**Lecture is the hub.** Writing, browsing, resurfacing, the year page and la relecture all
converge on the same reading screen, so it is the one surface worth getting exactly right.

**Le lexique is one section with three views**, not three screens. Personnes, culture and
lieux are one table filtered by kind, they share every action, and the main operation is
retyping a name from one kind to another. As separate screens that means an item vanishing
from a place you are looking at and appearing somewhere you are not; as views, it is a card
moving between tabs. The lieux view is the map and the personnes view carries the detail
panel, so the three share a section without sharing a layout.

**Each domain owns its own review flow, one level down.** *Révision des noms* belongs to the
lexique and *la relecture* belongs to les entrées; neither is a destination of its own. Both
feel central right now, with 2866 names and 1151 entries waiting, and both are work that
recedes: the name queue genuinely drains, and relecture settles into a trickle once the
backlog is cleared. Naming each section after the thing rather than after the chore keeps
that straight, and puts the flows you will eventually stop thinking about one level below the
screens you will keep using for years.

The left rail carries six things: Écriture, Entrées, Le lexique, Tableau de bord, Volumes,
Réglages. Everything else is reached from inside one of those, which is what the arrows show.

```mermaid
flowchart TD
    APP(["Lifebook · barre latérale"])

    subgraph ECRIRE["Écrire"]
        ED["Écriture<br/><i>surface nue, tiroir fermé</i>"]
        BQ["Banque de questions"]
    end

    subgraph LIRE["Les entrées · l'archive + sa file"]
        EN["Entrées<br/><i>recherche, filtres, tri</i>"]
        LE["Lecture<br/><i>tiroir ouvert, calques</i>"]
        MJ["Même jour<br/><i>date ou âge</i>"]
        RL["La relecture<br/><i>la file, par entrée</i>"]
        CD["Citations détachées"]
    end

    subgraph LEXIQUE["Le lexique · trois vues + sa file"]
        NP["Vue personnes<br/><i>+ groupes, arcs</i>"]
        NC["Vue culture"]
        NL["Vue lieux<br/><i>la carte</i>"]
        LX["Révision des noms<br/><i>la file, par nom</i>"]
    end

    AV["Composeur d'avatar"]

    subgraph RETOUR["Regarder en arrière"]
        TB["Tableau de bord<br/><i>année · âge · tout</i>"]
        AN["Une année"]
        PR["Présences<br/><i>bande des années</i>"]
        PF["Premières fois"]
    end

    VO["Volumes"]
    RG["Réglages"]

    APP --> ED
    APP --> EN
    APP --> LEXIQUE
    APP --> TB
    APP --> VO
    APP --> RG

    BQ --> ED
    EN -->|puis| RL
    ED -->|enregistrer| LE
    EN --> LE
    MJ --> LE
    TB --> MJ
    TB --> AN
    AN --> LE
    RL --> LE
    LE -.->|extrait perdu| CD
    CD --> LE

    LX -->|puis| RL
    LX -.->|alimente| NP
    LX -.->|alimente| NC
    LX -.->|alimente| NL

    NP --> AV
    NP --> PR
    NL --> LE
    PR --> AV
    PR --> PF
    VO -.->|extraits, catégories| LE
```

## Ce que fait chaque écran

**Tableau de bord**
- Les deux horloges côte à côte: la date du jour et l'âge.
- Un sélecteur de portée (année, âge, tout) qui recalcule toutes les statistiques.
- Le calendrier heatmap, coloré par la lentille choisie (climat émotionnel par défaut).
- Les croisements thèmes contre familles d'émotions, en écart à l'attendu et non en brut.
- Ce qui attend d'être révisé, assez visible pour y entraîner.

**Écriture**
- Surface d'écriture nue: en-tête, texte, rien d'autre.
- Date structurée avec sa précision, type d'entrée, titre facultatif.
- Un tiroir d'étiquetage fermé par défaut, pour la rare note à prendre en écrivant.
- Sauvegarde continue du texte; chaque décision d'étiquette persiste à l'instant même.

**Lecture**
- Le tiroir d'étiquetage ouvert: thèmes, émotions, personnes, lieux, événements.
- Trois marques dans le texte, comme trois surligneurs: extraits, personnes, lieux.
- Les calques, un interrupteur par marque, plus « texte seul ».
- Sélectionner du texte crée un extrait.

**Entrées**
- Recherche plein texte et filtres sur toutes les dimensions.
- Tableau dense par défaut, vue plus chaleureuse en alternative.
- La précision des dates respectée jusque dans les colonnes.

**La relecture** (sous-page des entrées)
- Travaille par entrée: confirmer ou rejeter ce que la machine a proposé.
- Une entrée n'est jamais « finie »: le tampon dit quand on a regardé la dernière fois.
- Signale une entrée modifiée depuis sa relecture.
- Garde à part la petite liste des citations détachées.
- Son propre dénominateur, jamais mêlé à celui du lexique.

**Le lexique** (trois vues et sa file)
- Une seule table filtrée par type; retyper un nom le fait passer d'une vue à l'autre, à vue.
- Actions communes aux trois: renommer, fusionner, séparer, ajouter un alias, écarter.
- *Vue personnes*: panneau de détail avec alias, relations datées, première et dernière
  mention, l'arc des mentions dans le temps, et les groupes définis à la main.
- *Vue culture*: catégorie facultative, tirée de la même liste que les tops annuels.
- *Vue lieux*: la carte, plus la liste de ce qui n'a pas de point.

**Révision des noms** (sous-page du lexique)
- Travaille par nom: une décision couvre toutes ses mentions.
- Au clavier, le plus fréquent d'abord, quelques phrases d'exemple pour trancher.
- Ce qu'une décision a récupéré: « retrouvé 41 fois de plus ».
- Son propre dénominateur, jamais mêlé à celui de la relecture.
- La file se vide avec le temps; les trois vues, elles, restent.

**Composeur d'avatar**
- Un visage assemblé à partir de pièces dessinées, jamais une photo.
- Chaque tête est datée: une personne garde toutes les allures qu'elle a eues.
- Deux gestes distincts à l'enregistrement: corriger la tête actuelle, ou en commencer une nouvelle.

**La carte** (la vue lieux)
- Tous les lieux situés, avec un curseur de temps sur toute la période.
- À côté, la liste des lieux sans coordonnées: « chez Camille » est un lieu, pas un point.
- Le géocodage est une action qu'on prend, jamais une file qui harcèle.
- Un événement daté se dessine en trajet.

**Une année**
- Le mot de l'année et la rétrospective.
- Les événements marquants, les tops, l'abécédaire, le bingo.
- Éditorial et non statistique: pas de bascule d'âge ici, ces artefacts sont par année civile.

**Présences**
- La bande des années: une ligne par année, tous les visages de qui on a écrit.
- Aucun classement, aucune taille variable, aucun seuil.
- Survoler quelqu'un l'allume dans toutes ses années.
- Premières fois: la première et la dernière mention de chaque nom.

**Même jour**
- Un jour du calendrier empilé sur toutes les années, les absences visibles.
- Bascule vers le même âge plutôt que la même date.
- Les entrées imprécises tenues dans une bande « ce mois-là », jamais posées sur un jour.

**Banque de questions**
- Des questions écrites à la main, les sans réponse d'abord.
- Répondre crée une entrée de type Prompt.
- Une question peut être répondue plusieurs fois; l'ancienne réponse n'apparaît qu'après la nouvelle.

**Volumes**
- Une plage de dates nommée, avec son aperçu: entrées, mots, portée.
- Le filtre de sensibilité par catégorie, avec ce qui en tombe, compté et listé.
- Tous les extraits marqués dans la plage, comme matière première.

**Réglages**
- Où vit le fichier, export, sauvegardes.
- La date de naissance dont dépend le temps personnel.
- Le mode privé, seul endroit où quelque chose est flouté.
