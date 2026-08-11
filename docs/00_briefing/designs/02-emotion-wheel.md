# Emotion wheel

Replaces the emotion multiselect with a radial selector. The 35 emotions already sit in 9
named families, so a wheel is that grouping drawn honestly instead of hidden in a dropdown,
and radial distance carries the 0..1 intensity, so one gesture sets both the label and how
strongly it was felt.

Two things the prompt has to defend against:

- **The families are lopsided.** Joie holds 8 emotions, Tristesse 7, Surprise 1. Equal pie
  slices would misrepresent the vocabulary, so sectors are sized by how many emotions they
  hold.
- **Plutchik is what these tools already know.** Left alone they draw the classic eight
  primaries in English. The full list has to be given and the default explicitly forbidden.

The wheel is for choosing. The valence/éveil map is for looking back, and stays a separate
view; one component doing both jobs does neither well.

Family sizes come from `data/seed/emotions.csv`; recount there if the list changes.

Send after [01](01-app-prototype.md).

```
Replace the emotion multiselect with a radial selector, and use it everywhere an emotion is
picked.

It is built from this exact vocabulary and no other. Do NOT draw a standard Plutchik wheel,
do NOT use the eight classic primary emotions, and do NOT translate or invent labels. The
wheel has nine sectors, the nine families, each holding its own emotions:

  Joie (8)        Joie, Excitation, Émerveillement, Espièglerie, Curiosité, Fierté,
                  Courage, Confiance
  Tristesse (7)   Tristesse, Solitude, Déception, Blessure, Regret, Ennui, Impuissance
  Tendresse (4)   Affection, Appartenance, Gratitude, Respect
  Sérénité (4)    Sérénité, Soulagement, Espoir, Nostalgie
  Peur (3)        Peur, Anxiété, Submersion
  Colère (3)      Colère, Agacement, Jalousie
  Honte (3)
  Dégoût (2)
  Surprise (1)

The sectors are unequal on purpose: size each one by how many emotions it holds, so Joie is
a wide sector and Surprise is a thin one. Do not even them out.

Order the sectors so pleasant families sit together and unpleasant families sit together,
with the wheel reading as a continuous gradient around the circle rather than as nine
unrelated slices. Each family has its own hue; the emotions inside it are shades of that hue.
These hues belong to the emotion scale alone and must stay clear of the three highlighter
colors used for extraits, personnes and lieux in the reading view.

Distance from the center is intensity, from 0 at the rim to 1 at the center, exactly as a
Plutchik wheel reads: the closer to the center, the more strongly it was felt. Selecting an
emotion means clicking a point inside its wedge, which sets the label and the intensity in
one gesture. Show the resulting value discreetly ("Nostalgie · forte"), never as a raw
decimal.

Several emotions can be selected at once, each with its own intensity, and a real entry
often holds three or four contradictory ones. Selected wedges stay lit; unselected ones
stay legible but quiet. A hovered emotion shows its French definition.

Machine-proposed emotions appear on the wheel too, marked as provisional (outlined rather
than filled), and are accepted or rejected in place.

Then reuse the wheel, read-only and compact, in two places:
- Beside a read entry, showing what that one entry felt like at a glance.
- On statistics, filled by aggregate, showing what a year or a whole volume felt like.

The valence/éveil map is a separate, analytical view and must not be merged into the wheel.
The wheel is for choosing; the map is for looking back.
```
