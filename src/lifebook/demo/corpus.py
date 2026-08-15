"""The demo corpus: invented French journal prose, in the shapes the real backlog has.

Every name, place and event here is made up. Nothing in this file comes from the author's
writing, and nothing in it should ever be treated as data about a real person.

Each letter is one text block. A blank line separates paragraphs, which is what a .docx
paragraph is, so the block reads the way the source document does.

Lengths are deliberately uneven, the way a journal is: a lot of two-line days, a fair number
of two-hundred-word ones, and the occasional long entry. The 2019 fête is written month by
month and runs past 24 000 characters on purpose, so the classifier's truncation path is
exercised by the demo instead of only by a unit test.

The awkward shapes are deliberate and each one is documented at its letter: bare vs weekday
date headers, an inline day correction, a range, filing markers, a recap section, a
re-downloaded duplicate, an NFD filename, and a letter that cannot be dated at all.
"""

from __future__ import annotations

# ─────────────────────────── 2018: the bare-header era ───────────────────────────
# Early letters head each passage with a plain '12 septembre 2018', no weekday.

L2018 = """
Entrée #1

12 septembre 2018

Premier jour dans l'appartement de la rue des Peupliers. Il reste des boîtes partout, le
frigo fait un bruit de tracteur et la porte de la salle de bain ne ferme pas complètement,
mais c'est chez nous. Camille est passée avec deux cafés et on s'est assises par terre parce
qu'il n'y avait pas encore de chaises. On a fait la liste de ce qui manque et la liste était
plus longue que ce qu'on a.

Elle est repartie vers dix heures et j'ai fait le tour des pièces une deuxième fois, toute
seule, en allumant et en éteignant chaque lumière. C'est un geste de propriétaire et je ne
suis pas propriétaire, mais c'était ça pareil.

J'ai dormi avec la fenêtre ouverte. Ça sentait la pluie et le stationnement.

19 septembre 2018

Première semaine de cours finie. Le prof de méthodologie parle tellement vite que j'ai
arrêté de prendre des notes après vingt minutes et j'ai juste écouté, ce qui s'est avéré
être une meilleure idée. Ines dit que c'est la bonne stratégie et qu'elle fait ça depuis
deux ans, qu'il donne ses diapositives après, et que les gens qui écrivent tout ne repassent
jamais dessus de toute façon.

Il y a une fille dans le cours qui pose des questions que personne n'ose poser. Pas des
questions intelligentes pour avoir l'air intelligente, des vraies, du genre «attendez, je
n'ai pas compris l'étape d'avant». La moitié de la classe respire mieux chaque fois. Je ne
sais pas encore son nom. Je note ici que je veux lui parler, pour me forcer à le faire.

Sinon: l'horaire est mauvais, deux trous de trois heures le mardi, et la cafétéria ferme
avant mon dernier cours. Je vais devenir quelqu'un qui apporte son lunch. Je ne me
reconnais pas.

30 septembre 2018

Rien de spécial. J'ai fait du ménage et écouté trois épisodes de suite. Vers la fin de
l'après-midi j'ai réalisé que je n'avais parlé à personne de la journée et que ça ne me
dérangeait pas, ce qui m'a dérangée pendant environ dix minutes, puis plus du tout.

J'ai réparé la porte de la salle de bain avec un tournevis emprunté au voisin. Elle ferme.
C'est la première chose que je répare ici et je l'ai regardée trop longtemps après.

14 octobre 2018

Souper chez Danielle. Elle a fait le ragoût, celui avec trop de clous de girofle, et elle a
demandé quatre fois si je mangeais assez. J'ai dit oui quatre fois. Elle a demandé si
l'appartement était chauffé correctement, si le quartier était sûr le soir, si j'avais un
détecteur de fumée. J'ai dit oui, oui, et je vais vérifier.

On a fini par regarder des vieilles photos, celles de la boîte en métal qu'elle garde sur le
dessus de l'armoire. Il y en a une où j'ai six ans et un chandail jaune horrible, devant un
gâteau, avec l'air de quelqu'un qui vient de recevoir une mauvaise nouvelle. Elle dit que
j'avais peur des bougies. Je n'ai aucun souvenir d'avoir eu peur des bougies.

En repartant j'ai pensé que je devrais l'appeler plus souvent. Je pense ça chaque fois, en
descendant les mêmes marches, et il y a une version de moi qui trouve ça touchant et une
autre qui trouve ça un peu lâche de le noter au lieu de le faire.

27 octobre 2018

Rémi m'a texté à minuit pour me dire qu'il déménage à Montréal en janvier. Trois lignes, un
point d'exclamation, comme si c'était une nouvelle ordinaire.

Je ne sais pas encore quoi en penser. Content pour lui. Moins content pour moi, ce qui est
un sentiment qu'on n'a pas vraiment le droit d'avoir à voix haute, alors je l'écris ici où
personne ne va me demander de le justifier.

3 novembre 2018

Journée grise. J'ai marché jusqu'au fleuve et je suis revenue.

Il y avait un homme avec un chien qui refusait d'avancer, planté au milieu du trottoir, et
l'homme lui parlait comme à un collègue difficile. J'ai ri toute seule et il m'a vue rire et
il a levé les mains en signe d'impuissance. C'est tout ce qui s'est passé aujourd'hui et
c'est assez.

Je pense que j'ai besoin d'une routine. Pas d'un horaire, d'une routine, ce n'est pas pareil:
un horaire dit quoi faire à quelle heure et une routine dit juste dans quel ordre. Je vais
essayer de me lever à la même heure la semaine prochaine et voir si ça change quelque chose.

18 novembre 2018

Anniversaire de Sandrine au Café Ozone. On était huit, c'était trop bruyant, la table était
trop petite, et pourtant je suis restée jusqu'à la fermeture. Val a raconté l'histoire du
chien de son voisin pour la troisième fois et tout le monde a ri pareil, ce qui est la vraie
définition d'un groupe d'amis: des gens qui acceptent de rire deux fois à la même histoire.

Sandrine a soufflé ses bougies et a dit qu'elle ne souhaitait rien parce qu'elle avait déjà
tout. Elle disait ça sérieusement. Je l'ai regardée et j'ai essayé de voir si je pourrais
dire la même chose, et la réponse est non, pas encore, mais je n'ai pas trouvé ça
décourageant.

J'aime ce groupe de monde. Je ne leur dis jamais.

22 décembre 2018

Fin de session. J'ai dormi douze heures et je me suis réveillée avec l'impression d'avoir
manqué quelque chose, ce qui est exactement l'inverse de la vérité.

Bilan de la première session loin de chez Danielle: j'ai mangé correctement environ trois
jours sur sept, j'ai payé mes comptes à temps, je n'ai brûlé aucun repas au point de devoir
ouvrir les fenêtres. J'ai aussi passé une soirée complète à pleurer pour une raison que je
serais incapable de nommer aujourd'hui, un mardi de novembre, et le lendemain ça allait.

Je note ça parce que j'ai remarqué que je ne garde que les bonnes journées quand j'écris, et
qu'un cahier qui ne contient que des bonnes journées ment sur l'année.
"""

# The yearly fête: whole-number filename label ('Lettre 2..docx'), no parseable header.
# Deliberately the longest thing in the corpus.

L_FETE_2019 = """
2019

Vingt-sept ans. Je fais ce bilan-là chaque année depuis trois ans et c'est la première fois
que je le fais sans me forcer, alors je vais aller mois par mois pendant que j'ai encore la
patience.

Janvier. Rémi est parti. Je l'ai écrit sur le coup et je l'ai relu en juin et j'avais envie
de dire à cette version de moi que ça va aller, ce qui est facile à dire avec six mois
d'avance. Le reste du mois s'est passé dans une espèce de brouillard fonctionnel: j'allais
aux cours, je faisais les lectures, je répondais aux messages avec un décalage de deux
jours. J'ai compris cette année qu'il y a une différence entre être triste et être ralentie,
et que je confonds les deux systématiquement. La tristesse a une forme, elle vient et elle
part. Le ralentissement, lui, s'installe et se déguise en personnalité.

La tempête du 19 a été le meilleur moment du mois. Je n'ai pas mis le nez dehors, j'ai lu
presque tout un livre, et j'avais complètement oublié que je savais faire ça: rester assise
trois heures avec la même chose, sans vérifier autre chose entre les chapitres. J'ai noté ce
soir-là que je voulais recommencer à lire pour vrai. Ça m'aura pris jusqu'en avril 2020.

Février. Camille a eu la job. Elle a appelé en criant et j'ai crié aussi, dans l'épicerie,
devant les conserves, et un monsieur à côté a souri au lieu d'avoir l'air dérangé. Je repense
souvent à ce monsieur-là. Il y a des gens qui décident d'être contents pour des inconnus et
c'est gratuit et ça change une journée.

Le reste de février: une migraine qui a mangé une journée complète, et une conversation avec
Val sur le balcon, en plein hiver, en manteau, parce qu'elle voulait fumer et que je ne
voulais pas rentrer. Elle m'a dit qu'elle pensait retourner aux études. Je lui ai dit de le
faire. Elle a dit qu'elle avait trente et un ans. J'ai dit que dans cinq ans elle en aurait
trente-six avec ou sans le diplôme. C'est la seule chose vraiment utile que j'ai dite cette
année-là et je l'avais lue quelque part, alors je ne peux même pas la revendiquer.

Mars. Le travail long. Quatre-vingt-onze pages remises à seize heures cinquante-huit pour une
échéance de dix-sept heures. Je n'en suis pas fière, je suis soulagée, et j'ai passé une
partie de l'année à essayer de comprendre pourquoi je confonds ces deux affaires-là aussi. Je
pense que c'est parce que la fierté demande d'avoir une opinion sur son propre travail, et
que le soulagement demande juste que ce soit fini.

Il y a eu aussi le souper de Milo, sept personnes dans une cuisine faite pour deux, Théo qui
brûle les oignons, tout le monde qui mange quand même. Ces soirées-là ne se racontent pas
bien. Il ne s'y passe rien. Ce sont pourtant celles dont je me souviens.

Avril. Ravenne. Trois jours, décidé un mardi, parti le jeudi, ce qui ne me ressemble
absolument pas et c'est exactement pour ça que je l'ai fait. On a marché sans carte et on
s'est perdues deux fois, la première dans un quartier résidentiel sans intérêt, la deuxième
dans une rue tellement étroite qu'on a fini par rire parce qu'on la remontait pour la
troisième fois.

Le deuxième soir on a mangé des pâtes dans un endroit sans nom avec quatre tables, et la dame
nous a resservi sans demander. Camille a essayé de payer deux fois. La dame a fait non de la
main comme si c'était une insulte.

Je pense que c'est mon meilleur voyage, et pourtant il ne s'est rien passé. Je note ça parce
que je veux m'en souvenir la prochaine fois que je vais planifier quelque chose à la minute
près en croyant que c'est ça qui fait un bon voyage.

Mai. Le retour, le linge sale, la lumière du corridor, les mêmes boîtes jamais défaites. La
job d'été confirmée, pas celle que je voulais, payée, ce qui règle la question. Les soixante
ans de Danielle, la fête surprise ratée parce qu'elle avait deviné depuis trois semaines et
qu'elle a fait semblant d'être surprise pour nous. C'est très elle. Elle a même sursauté. Ma
mère est une actrice médiocre et une personne généreuse et les deux se voient en même temps.

Juin. La canicule, le ventilateur braqué sur la nuque, l'impression de travailler dans une
soupe. Et Val qui s'inscrit pour vrai. Elle m'a envoyé la capture d'écran de la confirmation
à onze heures du soir avec zéro texte autour.

Juillet. Le mois le plus vide de l'année. Je travaillais, je rentrais, je recommençais. J'ai
regardé une série au complet sans jamais être capable d'en résumer l'intrigue. J'ai compris
en écrivant ce bilan que je n'ai pas une seule note pour tout juillet, et que ce n'est pas
parce qu'il ne s'est rien passé, c'est parce que je n'écrivais pas. Il faut se méfier des
mois vides dans un journal: ils sont vides du journal, pas de la vie.

En reconstituant à partir des messages et des photos, je retrouve: deux soupers chez Camille,
une panne d'électricité de six heures un jeudi, une chicane avec un collègue dont je ne sais
plus l'objet, et une fin de semaine où j'ai repeint la chambre en blanc sur du blanc parce
que j'étais convaincue que ce n'était pas le même blanc. Ce n'était pas le même blanc. Rémi a
dit que oui c'était le même. Il a tort et j'ai la preuve sur une photo.

Ce que je retiens surtout, c'est que la reconstitution a pris vingt minutes et m'a donné plus
de choses que je n'en aurais eu si j'avais écrit trois lignes par jour sans y penser. Il y a
peut-être un argument là-dedans pour écrire moins souvent et mieux, et un autre pour écrire
tout le temps, et je ne sais pas lequel des deux est le bon.

Août. Une semaine au chalet, la première fois qu'on y allait tous ensemble. Milo a apporté
une guitare dont il ne joue pas. Théo a fait le feu chaque soir avec un sérieux de
professionnel. Le dernier soir, Val a dit qu'elle abandonnerait peut-être avant même d'avoir
commencé, et on lui a dit non pendant deux heures, à sept, à tour de rôle, jusqu'à ce qu'elle
rie. Elle n'a pas abandonné.

C'est la chose la plus utile que ce groupe-là ait faite et personne ne s'en souviendra à part
moi et peut-être elle.

Septembre. Rentrée. Un cours que j'ai failli abandonner à la troisième semaine et que j'ai
fini par aimer, ce qui arrive plus souvent que l'inverse et que j'oublie chaque session. La
raison pour laquelle j'ai failli l'abandonner: le prof donne les lectures dans le désordre et
ne dit jamais où on s'en va. La raison pour laquelle je l'ai aimé: c'était fait exprès, et
vers la sixième semaine tout se recolle d'un coup. Je ne sais pas si c'est de la pédagogie
brillante ou de la chance, mais l'effet est réel.

Une grippe qui a duré neuf jours. Neuf. J'ai manqué deux cours et un souper que j'attendais
depuis un mois, et j'ai passé la moitié du temps à calculer si j'étais assez malade pour être
excusée, ce qui est un calcul que je fais toujours et qui ne sert à personne.

Octobre. Le mois où j'ai compris que je n'avais pas parlé à Rémi depuis six semaines et que
ni lui ni moi n'avions rien fait pour. Ce n'est pas une chicane. C'est pire d'une certaine
façon: c'est le constat qu'une chose peut s'arrêter sans que personne la casse.

On s'est appelés le 22. Une heure quarante. Il travaille dans un endroit qu'il n'aime pas
avec du monde qu'il aime, ce qui est apparemment tenable plus longtemps que l'inverse. Il m'a
demandé si j'écrivais encore et j'ai dit oui sans préciser que je n'avais rien écrit depuis
juin. On a raccroché en disant qu'on se rappellerait la semaine suivante et on ne l'a pas
fait. J'y ai repensé chaque semaine pendant deux mois, chaque fois en me disant que ce serait
bizarre d'appeler maintenant, ce qui est exactement le mécanisme qui rend ça de plus en plus
bizarre.

Novembre. Anniversaire de Sandrine, encore au Café Ozone, encore trop bruyant, encore resté
jusqu'à la fin. Il y a des traditions qui se décident toutes seules: personne n'a jamais dit
«on fera ça chaque année», et pourtant si quelqu'un proposait un autre endroit cette année,
il y aurait un malaise que personne ne saurait expliquer.

Val est venue pour la première fois. Elle connaissait deux personnes sur huit et elle est
repartie en connaissant huit personnes sur huit, ce qui est un talent que je n'ai pas et que
je regarde avec un mélange d'admiration et de fatigue.

Décembre. Fin de session, douze heures de sommeil, Noël à cinq, la même nappe. Danielle a
demandé si j'avais des nouvelles de Rémi. J'ai dit oui, un peu, ce qui était faux et vrai en
même temps: faux pour les deux derniers mois, vrai si on prend l'année. Elle n'a pas insisté,
ce qui veut dire qu'elle savait.

Le 29, j'ai passé l'après-midi à ranger l'appartement et j'ai trouvé la liste des choses que
je voulais faire en 2019, écrite le 2 janvier sur un bout de papier. Sept affaires. J'en
avais fait deux, dont une par accident.

Ce que j'ai lu. Sept livres, ce qui est peu et représente quand même une multiplication par
trois sur l'an dernier. Le meilleur était celui de la tempête de janvier, que j'ai lu d'une
traite et dont je serais incapable de résumer l'intrigue aujourd'hui, ce qui me fait douter de
mon propre classement. Le pire était un essai que j'ai fini par entêtement pure, deux cent
quarante pages, en me disant à chaque chapitre que ça allait finir par démarrer. Ça n'a jamais
démarré. J'ai appris cette année qu'abandonner un livre est une compétence et que je ne l'ai
pas.

Deux que j'ai abandonnés quand même, et les deux à la même page environ, la quarantaine. Il
doit y avoir quelque chose vers la page quarante.

Ce que j'ai écouté. Beaucoup de la même chose. J'ai remarqué en décembre que je réécoute les
mêmes six albums depuis trois ans et que je les associe tous à des périodes précises, ce qui
veut dire que je ne peux plus les écouter sans convoquer autre chose. Il faudrait de la
musique neuve, pour avoir des endroits neufs où mettre les choses.

Ce que j'ai appris sur moi, en vrac et sans ordre. Que je ralentis au lieu d'être triste, et
que je devrais apprendre à reconnaître le ralentissement plus tôt, parce que quand je le
remarque il dure déjà depuis trois semaines. Que je confonds soulagement et fierté. Que je
n'ai aucune opinion sur mon propre travail et que ça m'arrange, parce qu'avoir une opinion
voudrait dire risquer d'être en désaccord avec quelqu'un.

Que je note les intentions au lieu de les exécuter. Il y a dans ce cahier, cette année, quatre
occurrences de «je devrais appeler Danielle plus souvent» et zéro augmentation mesurable du
nombre d'appels. Écrire une intention donne à peu près la même satisfaction que la réaliser,
pour beaucoup moins cher, et c'est un piège dans lequel je tombe avec une régularité
d'horloge.

Que les meilleures affaires qui me sont arrivées ont été décidées un mardi pour un jeudi.
Ravenne. Le souper de Milo. Le cours de septembre. Rien de tout ça n'était planifié et
presque tout ce que j'ai planifié cette année a été correct sans plus.

Ce que j'ai perdu. Contact avec deux personnes, sans que ce soit dramatique, juste par
distance. Je m'attendais à ressentir quelque chose en l'écrivant et je ne ressens rien, ce qui
est peut-être l'information. Une paire de gants, un parapluie, et la conviction que je vais
finir par avoir une routine stable.

Ce que je veux pour l'an prochain. Lire pour vrai, ce qui veut dire vingt minutes le soir et
pas trois heures un dimanche de tempête. Rappeler Danielle sans attendre qu'elle appelle, en
sachant que je vais écrire la même phrase l'an prochain. Arrêter de traiter juillet comme un
couloir entre deux pièces. Et écrire ici même quand il ne se passe rien, parce que les mois
que j'ai perdus sont exactement ceux où je jugeais qu'il n'y avait rien à noter, et que c'est
un jugement qu'on ne peut pas porter sur le coup.
"""

L2019_HIVER = """
Entrée #2

6 janvier 2019

Rémi est parti ce matin. On s'est dit au revoir dans le stationnement, à côté du camion, avec
ses parents qui attendaient dans l'auto en faisant semblant de regarder ailleurs. Il m'a
serrée trop fort et trop vite, comme quelqu'un qui a décidé d'avance combien de temps ça
allait durer.

J'ai attendu qu'il tourne le coin avant de rentrer. Le reste de la journée n'a pas existé.

11 janvier 2019

Reprise des cours. Le local est trop chaud, comme d'habitude, et personne n'ose ouvrir la
fenêtre parce qu'il fait moins vingt dehors, alors on cuit collectivement pendant trois
heures en faisant semblant que non.

J'ai parlé à la fille qui pose les vraies questions. Elle s'appelle Ines, ce que je savais
depuis septembre, sauf que je l'avais rangée dans ma tête comme «la fille des questions» et
que les deux ne s'étaient jamais rejoints. On a marché ensemble jusqu'au métro. Elle a une
façon de raconter les choses où elle commence par la fin.

19 janvier 2019

Tempête. Je n'ai pas mis le nez dehors. J'ai lu presque tout un livre, le premier depuis des
mois, et j'avais oublié que je savais faire ça: rester assise trois heures avec la même
chose. Vers seize heures il faisait déjà noir et je n'avais pas allumé, alors j'ai continué à
lire dans la lumière de la fenêtre jusqu'à ce que ce soit ridicule.

2 février 2019

Camille a eu la job. Elle a appelé en criant et j'ai crié aussi, dans l'épicerie, devant les
conserves. Le monsieur à côté a souri.

9 février 2019

Migraine toute la journée. Rideaux fermés, téléphone à l'envers, une débarbouillette froide
sur les yeux qui devient tiède en quatre minutes et qu'il faut aller remouiller, ce qui
implique de se lever, ce qui est le problème.

J'en ai environ une par mois depuis le secondaire et je n'ai toujours pas de système. Je
devrais noter ce que j'ai mangé, dormi, bu. Je note ça chaque fois et je ne le fais jamais.

23 février 2019

Longue conversation avec Val sur le balcon, en plein hiver, en manteau, parce qu'elle voulait
fumer et moi je ne voulais pas rentrer. Elle m'a dit qu'elle pense à retourner aux études.

Je lui ai dit de le faire. Elle a dit qu'elle a trente et un ans, qu'elle serait la plus
vieille de sa cohorte, que ça coûte cher, qu'elle a un emploi stable, et elle a énuméré tout
ça sur le ton de quelqu'un qui veut se faire contredire. J'ai dit que dans cinq ans elle aura
trente-six ans avec ou sans le diplôme.

Elle n'a rien dit pendant un bout et après elle a changé de sujet. C'est la seule chose
intelligente que j'ai dite ce mois-ci.

7 mars 2019

Rien.

15 mars 2019

Milo a organisé un souper avec la Kite Squad. Sept personnes dans une cuisine faite pour
deux, deux chaises et un banc de piano, et tout le monde debout de toute façon parce que
personne ne s'assoit avant que la nourriture soit prête.

Théo a brûlé les oignons. Il les a brûlés en expliquant à Ines pourquoi il ne faut pas les
brûler, ce qui a été le sommet comique de la soirée et sera raconté pendant des années. On a
mangé quand même. Ça goûtait le brûlé et personne ne l'a dit avant la fin.

Vers minuit la conversation est tombée sur ce qu'on ferait avec de l'argent qu'on n'a pas.
Milo achèterait un terrain. Ines ne travaillerait plus. Théo a dit qu'il ne changerait rien
et tout le monde lui a dit que c'était une réponse de menteur. Il a maintenu. Je pense qu'il
disait vrai et que c'est ça qui nous a énervés.

28 mars 2019

Remise du travail long. Quatre-vingt-onze pages, déposées à seize heures cinquante-huit pour
une échéance de dix-sept heures, ce qui n'est pas de la procrastination mais de
l'optimisation.

Je n'en suis pas fière, je suis juste soulagée, ce qui n'est pas la même chose et je commence
à voir la différence. La fierté demanderait que j'aie une opinion sur ce que j'ai écrit. Je
n'en ai aucune. Je serais incapable de dire si c'est bon.

30 mars 2019

Dormi. Vraiment dormi.
"""

L2019_PRINTEMPS = """
12 avril 2019

Première vraie journée de soleil. Tout le monde dehors en même temps, comme si la ville avait
été prévenue: les terrasses sorties de nulle part, les gens en manteau ouvert qui refusent
de l'enlever par superstition, trois personnes en shorts qui exagèrent.

J'ai fait mes lectures sur un banc et je n'ai rien retenu. Ce n'est pas grave. Il y a des
journées où l'objectif n'est pas la lecture, c'est le banc.

20 avril 2019

Visite à Ravenne avec Camille, trois jours, décidé mardi et parti jeudi. On a marché sans
carte et on s'est perdues deux fois. Le deuxième soir on a mangé des pâtes dans un endroit
sans nom avec quatre tables, et la dame nous a resservi sans demander.

Camille a voulu payer deux fois et la dame a fait non de la main comme si c'était une
insulte. On est sorties de là en riant sans trop savoir pourquoi.

Je pense que c'est mon meilleur voyage, et pourtant il ne s'est rien passé.

1 mai 2019

Retour. Le linge sale, la lumière du corridor, les mêmes boîtes jamais défaites.

Il y a un moment très précis, en ouvrant la porte, où l'appartement sent le vide et pas
encore le chez-soi. Ça dure une heure. Après on a rangé, on a mis de la musique, et il a
recommencé à sentir normal.

14 mai 2019

Job d'été confirmée. Ce n'est pas ce que je voulais mais c'est payé, c'est à quinze minutes,
et la personne qui m'a fait l'entrevue avait l'air correcte, ce qui compte plus que je
l'aurais cru à vingt ans.

27 mai 2019

Danielle a soixante ans. Fête surprise ratée: elle avait deviné depuis trois semaines, par
recoupement, parce que trois personnes différentes lui avaient demandé si elle était libre le
27. Elle a fait semblant d'être surprise pour nous. Elle a même sursauté, mal, avec une main
sur la poitrine.

Ma tante a pleuré, mon oncle a fait un discours qui n'en finissait plus, et Danielle a passé
la soirée à demander aux gens s'ils avaient assez mangé, à sa propre fête. On ne change pas
quelqu'un à soixante ans et il n'y a aucune raison d'essayer.

8 juin 2019

Canicule. J'ai travaillé avec un ventilateur braqué sur la nuque et j'ai bu quatre litres
d'eau sans jamais avoir l'impression d'avoir bu.

21 juin 2019

Val s'est inscrite. Elle commence en septembre. Capture d'écran de la confirmation à onze
heures du soir, aucun texte autour.

30 juin 2019

Fin du mois, rien à signaler, et c'est correct.
"""

# ─────────────────────────── 2020 ───────────────────────────

L2020 = """
Entrée #3

8 janvier 2020

Nouvelle année, même appartement. J'ai pris une résolution et je l'ai déjà oubliée, ce qui
est en soi un résultat reproductible.

Ce que je me rappelle: c'était une des trois habituelles. Bouger plus, écrire plus, appeler
plus. Chaque année les mêmes trois, chaque année abandonnées vers le 20 janvier, et chaque
année je les reprends comme si c'était une idée neuve.

Cette année je vais essayer une seule affaire et la plus petite possible: écrire ici le
dimanche. Pas chaque jour. Le dimanche.

22 janvier 2020

Rémi est venu pour la fin de semaine. On a parlé quatre heures d'affilée, d'abord de rien,
ensuite de tout, et à la fin je ne savais plus si on est des amis qui se sont aimés ou autre
chose. Il a dormi sur le divan. Le matin il a fait du café pour deux sans demander comment je
le prends, et il l'a fait correctement, ce qui m'a énervée d'une manière que je ne saurais
pas défendre devant un tribunal.

On n'a pas tranché. On ne tranche jamais.

3 février 2020

Grippe.

11 février 2020

Toujours la grippe, ou plutôt la traîne de la grippe, cette semaine où on n'est plus malade
mais où monter un escalier demande une décision.

J'ai regardé un documentaire complet sur les phares. Je ne sais pas pourquoi. Il y avait un
gardien retraité qui expliquait qu'il n'a jamais trouvé le métier solitaire parce qu'il y
avait toujours quelque chose à surveiller. J'y repense depuis deux jours.

29 février 2020

Journée bonus. J'ai fait exactement rien de spécial avec, et je trouve ça un peu triste
maintenant que je l'écris.

Il y a une version de moi qui aurait organisé quelque chose pour marquer le coup, et je ne
sais pas si elle me manque ou si je l'ai inventée. On se raconte souvent une personne qu'on
aurait pu être en la décrivant comme quelqu'un qu'on a été.

16 mars 2020

Tout ferme. C'est irréel. L'épicerie était vide dans les rangées qu'on n'aurait jamais
imaginé voir vides, et pleine ailleurs. Les gens se souriaient trop fort en se croisant, avec
cette politesse exagérée qu'on sort quand personne ne sait quoi faire.

J'ai acheté des affaires dont je n'ai pas besoin et j'ai laissé le dernier paquet de farine à
quelqu'un d'autre pour me sentir correcte.

2 avril 2020

Troisième semaine à la maison. Je parle à mes plantes, ce que je notais comme une blague il y
a deux semaines et que je note maintenant comme un fait. Noémie fait des appels vidéo tous
les soirs à sept heures et c'est devenu la structure de mes journées: il y a avant sept
heures et après sept heures.

On ne se dit rien d'important. C'est le point.

25 avril 2020

J'ai lu un livre papier au complet, en français, pour la première fois depuis le cégep.
Quatre cent douze pages. Je l'ai commencé un peu par obligation, parce que je l'avais dit à
Camille, et j'ai passé les cent premières pages à vérifier combien il en restait.

Après ça j'ai arrêté de vérifier. Je l'ai fini à deux heures du matin et j'ai eu envie
d'appeler quelqu'un pour le dire, sauf qu'il était deux heures du matin, alors je l'écris
ici, ce qui est probablement la raison d'être de ce cahier.

7 mai 2020

Anna-Lou a eu son bébé. Photo floue, minuscule bonnet, la fatigue dans les yeux de tout le
monde sur la photo. Je suis contente pour elle et un peu perdue pour moi, honnêtement, et je
me demande combien de fois je vais réécrire cette phrase-là dans les prochaines années.

19 mai 2020

Marche de deux heures. Personne à qui parler mais beaucoup de chiens à regarder.

J'ai fait le même trajet que d'habitude à l'envers et j'ai vu quatre choses que je n'avais
jamais vues, dont une murale sur un mur de garage qui doit être là depuis dix ans. C'est
inquiétant comme démonstration: je ne regarde rien, je reconnais seulement.

11 juin 2020

Reprise partielle. Retour au bureau deux jours semaine. J'avais oublié le bruit des autres:
les chaises, les claviers, quelqu'un qui rit dans une autre pièce pour une raison qui ne me
concerne pas.

Épuisée à quinze heures. Ce n'est pas le travail, c'est la présence. Je pense que j'ai perdu
une capacité pendant ces trois mois-là et que personne ne sait encore si elle revient.

30 juillet 2020

Le chalet avec la Kite Squad, une semaine. Milo a apporté une guitare dont il ne joue pas.
Théo a fait le feu chaque soir avec un sérieux de professionnel et n'a jamais accepté d'aide.

Le dernier soir Val a dit qu'elle abandonnerait peut-être. On lui a dit non pendant deux
heures, à tour de rôle, chacun avec son angle: Milo avec des chiffres, Ines avec de la
logique, moi avec rien du tout, juste en répétant que non. Elle a fini par rire et par dire
qu'on était fatigants.

Elle n'a pas abandonné.

14 septembre 2020

Rentrée bizarre, moitié en ligne. Rien ne ressemble à ce que ça devrait ressembler: des
cours dans une fenêtre, des gens en carrés noirs avec des initiales, un prof qui demande
«est-ce que vous m'entendez» toutes les huit minutes.

Le pire c'est qu'il n'y a plus d'avant et d'après le cours. Avant, on marchait vers le local
avec quelqu'un et on en repartait avec quelqu'un, et c'est là que se passait à peu près tout
ce qui comptait.

2 novembre 2020

Journée courte, ciel bas. J'ai acheté une lampe de luminothérapie que je n'utiliserai pas.

Elle est arrivée, je l'ai sortie de la boîte, je l'ai allumée deux minutes, j'ai trouvé ça
désagréable, et elle est maintenant sur la commode où elle sert de lampe ordinaire. J'ai
dépensé quatre-vingt-dix dollars pour une lampe ordinaire et pour la sensation d'avoir fait
quelque chose, ce qui était peut-être le vrai achat.

24 décembre 2020

Réveillon à quatre. Danielle a pleuré au dessert et a dit que c'était les oignons, alors
qu'il n'y avait pas d'oignons. Personne n'a relevé.

On a fait un appel vidéo avec ma tante et ça a duré onze minutes de gêne pure, tout le monde
souriant vers un téléphone appuyé sur une bouteille. On a raccroché soulagés et on a dit que
c'était une belle idée.
"""

# 2021: the inline day correction the author wrote by hand, '13(14) août 2021'.

L2021 = """
Entrée #4

9 janvier 2021

Résolution de l'année: écrire ici chaque semaine. On verra.

J'ai relu janvier 2020 avant d'écrire ça et j'y avais mis exactement la même résolution, en
plus modeste, en promettant le dimanche. J'ai tenu jusqu'au 26. Cette fois je ne mets pas de
jour, ce qui est soit une amélioration soit une échappatoire.

24 janvier 2021

Deux semaines sans écrire. Bon.

Ce n'est pas que je n'avais rien à dire, c'est que les soirs où j'ai quelque chose à dire
sont exactement les soirs où je suis trop fatiguée pour l'écrire, et les soirs où j'ai
l'énergie il ne s'est rien passé. Il faudrait écrire en différé, ce qui est précisément ce
que je fais chaque fois que je m'y remets, et qui fonctionne moins bien parce que je perds
les détails.

Ce que j'ai perdu des deux dernières semaines: une conversation avec Noémie dont je sais
qu'elle était importante et dont je ne retrouve pas le contenu.

6 février 2021

Camille et moi on a commencé un projet ensemble, une espèce de site pour classer nos
lectures. Ça ne servira à personne d'autre que nous et c'est exactement ça qui me plaît. On a
passé la soirée à se disputer sur la structure des catégories au lieu d'écrire une ligne de
code, ce qui est apparemment normal.

20 février 2021

Rien.

13 mars 2021

Val a réussi sa première session avec des notes qui font peur tellement elles sont bonnes.
Elle m'a envoyé le relevé en disant «c'est juste une session», et j'ai répondu que ce n'est
jamais juste une session, surtout la première, surtout à trente-trois ans, surtout quand on a
passé deux mois à expliquer à tout le monde pourquoi ce n'était pas une bonne idée.

Elle a dit qu'elle avait eu peur du premier examen au point de vomir. Elle ne me l'avait pas
dit sur le coup. Je pense qu'elle attendait d'avoir la note pour avoir le droit de le
raconter.

4 avril 2021

Pâques chez Danielle. Cinq personnes, trop de nourriture, la même nappe que depuis toujours,
avec la tache de vin de 2011 que personne n'a jamais enlevée et que tout le monde sait
placer.

29 avril 2021

Nuit blanche à cause du voisin d'en haut. J'ai composé trois messages passifs-agressifs et je
n'en ai envoyé aucun, ce que je considère comme de la croissance personnelle.

Le troisième était assez bon. Il y avait une phrase sur le fait que je connais maintenant sa
playlist mieux que lui. Je l'ai effacé à quatre heures du matin en sachant très bien que je
le regretterais, et je le regrette.

18 mai 2021

Vaccin. J'ai eu le bras mort pendant deux jours et une joie franchement disproportionnée.

Il y avait une file dehors, du monde de tous les âges, une dame qui distribuait des bouteilles
d'eau sans que personne le lui ait demandé. Une infirmière m'a dit «bienvenue» en me
piquant. Je ne sais pas pourquoi ça m'a fait quelque chose.

12 juin 2021

Rémi revient s'installer ici. Il me l'a annoncé au téléphone comme si c'était une nouvelle
ordinaire, entre deux autres affaires, du genre «ah pis en passant».

Je n'ai rien dit pendant trois secondes de trop et il l'a remarqué, parce qu'il a enchaîné
plus vite qu'il ne parle normalement. On a fait comme si de rien n'était pendant le reste de
l'appel.

3 juillet 2021

Canicule encore. Le ventilateur, la débarbouillette mouillée, la routine.

On a dormi sur le plancher du salon parce que c'est la pièce la moins pire. À trois heures du
matin il y avait encore trente degrés et j'ai pensé, très sérieusement, à aller m'asseoir
dans l'auto pour la climatisation. Je ne l'ai pas fait seulement parce qu'il aurait fallu
s'habiller.

13(14) août 2021

Je ne sais plus si c'était le 13 ou le 14, alors je mets les deux, comme d'habitude quand
j'écris trois jours après.

Cinq livres en une semaine, ce qui ne m'était jamais arrivé. J'ai découvert que je lis vite
quand je n'ai pas d'écran à portée de main, ce qui est une information désagréable parce
qu'elle implique une action.

2 septembre 2021

Nouvelle job. Premier jour: on m'a montré la machine à café avant de me montrer mon bureau,
et honnêtement c'était le bon ordre de priorité. Ma voisine de bureau s'appelle Maya et parle
à son ordinateur.

17 octobre 2021

Souper avec Milo et Ines. Milo a parlé de son ex pendant une heure et quart. On a compté,
sérieusement, avec le chronomètre du téléphone d'Ines sous la table.

À un moment il a dit «je sais que je parle juste de ça» et on a répondu non non, et il a
continué. C'est difficile de dire à quelqu'un qu'il tourne en rond sans avoir l'air de lui
dire de guérir plus vite. On n'a rien dit. Je ne sais pas si c'était de la gentillesse ou de
la lâcheté.

11 novembre 2021

Fatiguée d'une façon qui ne se règle pas en dormant. J'ai dormi neuf heures et je me suis
levée avec la même chose.

31 décembre 2021

Fin d'année tranquille, à trois, avec un casse-tête impossible qu'on n'a pas fini. Mille
pièces, un phare, ce qui est une coïncidence que j'ai remarquée seulement en écrivant ça.

On a mangé de la fondue, on a manqué de pain, et à minuit on était tellement concentrés sur
le ciel du casse-tête que personne n'a regardé l'heure. On s'en est rendu compte à minuit
huit. On s'est souhaité bonne année en retard, sans se lever, en continuant à chercher des
pièces bleues.

C'est la meilleure fin d'année que j'ai eue.
"""

# 2022: weekday-prefixed headers arrive, and one passage covers a range of days.

L2022 = """
Samedi, 1er janvier 2022

Nouvelle année. Le casse-tête est encore sur la table et on mange à côté, sur vingt
centimètres de nappe, plutôt que de le défaire.

Mardi, 11 janvier 2022

Retour au bureau. Trois réunions pour une décision qui tenait dans un courriel, et à la fin
de la troisième quelqu'un a proposé une quatrième rencontre pour valider.

J'ai remarqué que je ne dis plus rien dans ces réunions-là. Il y a deux ans je serais
intervenue. Je ne sais pas si j'ai appris quelque chose sur l'inutilité de la chose ou si je
me suis juste usée.

Dimanche, 6 février 2022

Longue conversation avec Rémi, la vraie cette fois. On l'a eue à la table de la cuisine, à
jeun, un dimanche après-midi, ce qui est le pire contexte possible pour ce genre de
conversation et probablement la raison pour laquelle elle a fonctionné: il n'y avait aucune
ambiance à protéger.

On a mis des mots. Pas des grands mots, des mots ordinaires, sur ce qu'on veut, sur ce qu'on
a évité pendant quatre ans. C'est moins romantique que dans ma tête et beaucoup plus
reposant.

Jeudi, 3 mars 2022

Rien à signaler.

Vendredi, 18 mars 2022

Val a eu une offre de stage. Elle a hésité deux jours pour la forme et a dit oui.

Ce qui m'a frappée, c'est qu'elle a hésité pour les mêmes raisons qu'en 2019: trop vieille,
trop tard, les autres sont meilleurs. Trois ans, une session parfaite, un diplôme en cours,
et exactement le même discours mot pour mot. Je pensais que les preuves changeaient les gens.
Apparemment elles s'accumulent à côté sans rien déplacer.

Samedi, 9 avril 2022

Ménage du printemps. J'ai enfin défait les dernières boîtes de 2018. Quatre ans. Dedans: des
câbles pour des appareils que je n'ai plus, trois chargeurs orphelins, un paquet de photos
imprimées que je ne me souviens pas d'avoir fait développer, et une carte d'anniversaire de
Sandrine que j'avais oubliée.

Elle avait écrit quelque chose de gentil et un peu maladroit à l'intérieur. Je l'ai relue
deux fois et je l'ai gardée, évidemment. C'est comme ça que les boîtes se remplissent.

Lundi, 2 mai 2022

Rendez-vous chez le médecin, rien de grave, mais on m'a dit de dormir plus, ce qui est le
conseil le plus inutile jamais donné à quelqu'un qui aimerait dormir plus.

1e novembre au 23 novembre 2022

Trois semaines de rush au travail, compressées ici en un seul bloc parce que je n'ai
strictement rien vécu d'autre. Je me levais, je travaillais, je mangeais devant l'écran, je
me couchais en pensant à la même affaire.

Le projet est sorti le 22. On a applaudi dans une salle de réunion, ce qui est la version
corporative d'un feu de camp: tout le monde regarde au centre et personne ne dit rien
d'important.

J'ai perdu six kilos et gagné une tendinite au poignet droit. Rémi a fait l'épicerie pendant
trois semaines sans le mentionner une seule fois, ce que je n'ai réalisé qu'après.

Jeudi, 1 décembre 2022

Première neige qui reste. Camille est venue souper et on a regardé par la fenêtre comme deux
personnes de quatre-vingts ans, en commentant la qualité des flocons.

Elle m'a annoncé qu'elle pense partir un jour, pas cette année, mais un jour, six mois
quelque part. Je l'ai encouragée avec une conviction qui m'a surprise moi-même, et j'ai eu
mal en même temps, et les deux étaient vrais en même temps sans se contredire, ce que je
n'aurais pas cru possible à vingt-cinq ans.

Samedi, 17 décembre 2022

Party de bureau. Parti tôt. Aucun regret.

Dimanche, 25 décembre 2022

Noël chez Danielle. Elle a demandé si Rémi et moi c'était sérieux, entre la dinde et le
dessert, du ton qu'elle prend pour demander l'heure.

J'ai dit qu'on ne mettait pas d'étiquette. Elle a dit «ah, donc oui», et elle est allée
chercher la tarte. Trente secondes en tout. Elle a obtenu l'information qu'elle voulait, elle
m'a laissée croire que je ne l'avais pas donnée, et personne n'a été mal à l'aise. Je devrais
prendre des notes.
"""

# 2023: filing markers mid-file, and a monthly recap header the parser must skip.

L2023 = """
Entrée #5

Lundi, 16 janvier 2023

Reprise. Rien de neuf sauf que je me suis inscrite à un cours de céramique, ce qui ne me
ressemble pas et c'est peut-être l'idée.

Je l'ai fait pour une raison que je trouve un peu honteuse: je voulais une activité dont je ne
sois pas capable. Tout ce que je fais depuis cinq ans, je le fais correctement. Le travail, la
cuisine, les conversations. Je voulais un endroit où être mauvaise sans que ça ait de
conséquence, et apparemment il faut payer cent quatre-vingts dollars pour ça.

Livres du mois :

Trois romans, un abandonné à la page quarante.

Mercredi, 8 février 2023

Deuxième cours. Mes bols penchent tous vers la gauche. La prof dit que c'est la pression du
pouce, que tout le monde fait ça au début, et qu'il faut arrêter de vouloir corriger en cours
de route parce que c'est ça qui déforme.

Je pense que c'est un défaut de caractère plus qu'une question de pouce.

Entrée #6 (suite)

Samedi, 11 mars 2023

Fin de semaine au chalet avec la Kite Squad. Zed est venu pour la première fois et s'est
intégré en quarante minutes, ce qui a vexé tout le monde parce que ça nous avait pris des
années.

Sa technique, que j'ai observée avec un intérêt scientifique: il pose des questions et il
écoute la réponse au complet. C'est tout. Personne ne fait ça. On attend son tour en
préparant ce qu'on va dire, et lui non, et l'effet sur un groupe de gens qui se connaissent
depuis dix ans est immédiat: tout le monde raconte des affaires qu'on ne s'était jamais
racontées.

Ines a parlé de son frère. Je ne savais pas qu'elle avait un frère.

Dimanche, 23 avril 2023

Anniversaire de Camille. Trente ans. Elle a dit qu'elle ne voulait rien et on a fait quelque
chose quand même, petit, huit personnes, chez elle. Elle a fait semblant d'être fâchée
pendant environ quatre minutes.

Samedi, 6 mai 2023 au lundi, 15 mai 2023

Dix jours à Ravenne, cette fois avec Rémi. Retourner au même endroit avec quelqu'un d'autre
est une expérience étrange: je reconnaissais des rues et lui découvrait tout, alors on
marchait à deux vitesses. Je voulais lui montrer des choses et il voulait en trouver, ce qui
n'est pas la même activité.

Le restaurant sans nom existe encore. La dame ne se souvenait pas de moi, évidemment, et j'ai
été plus déçue que ça ne le méritait.

Le quatrième jour on a arrêté d'essayer de faire les deux et on s'est séparés pour l'après-
midi. C'est le meilleur après-midi du voyage, pour lui comme pour moi, et on en a ri le soir.

Mardi, 20 juin 2023

Retour au travail après les vacances, ce moment précis où on comprend que rien ne s'est
effondré sans nous. Deux cent onze courriels, dont quatre qui exigeaient une réponse et un
seul qui l'exigeait encore.

Vendredi, 4 août 2023

Céramique: un bol droit. UN. Après sept mois.

La prof est passée derrière moi, a regardé, et a dit «tiens» sans s'arrêter. C'est le plus
beau compliment que j'ai reçu cette année et je suis parfaitement sérieuse.

Samedi, 16 septembre 2023

Val a fini. Diplômée. Elle avait trente-cinq ans et deux mois, exactement comme prévu par le
calcul qu'on avait fait sur un balcon en février 2019, en manteau, dans le froid.

Je le lui ai rappelé. Elle ne s'en souvenait pas du tout. Elle se souvenait du balcon, du
froid, de la cigarette, et pas de la phrase. Ça m'a fait quelque chose de bizarre: la chose
que j'ai gardée quatre ans comme un moment important n'existait pas de son côté.

Elle a dit que ce dont elle se souvenait, c'est que je n'avais pas essayé de la convaincre.
Ce n'est pas ce que j'ai fait. C'est ce qu'elle a entendu, et c'est celle-là qui a compté.

Jeudi, 12 octobre 2023

Rien.

Samedi, 18 novembre 2023

Sandrine se camille l'été prochain. Elle me l'a annoncé au téléphone en parlant très vite, sur
le ton de quelqu'un qui s'excuse, comme si annoncer une bonne nouvelle était une imposition.

WRAP UPS

Bilan de l'année en vrac, à trier plus tard.

Dimanche, 31 décembre 2023

Fin d'année à quatre. On a fini le casse-tête de 2022. Il manquait une pièce.
"""

L2024 = """
Mardi, 9 janvier 2024

Première journée de l'année au bureau. J'ai commencé une liste de choses à faire avant
quarante ans, ce qui est soit sain soit inquiétant.

Il y a dix-neuf affaires dessus. Trois sont des voyages, six sont des compétences, et le reste
est un mélange de choses concrètes et d'intentions déguisées en objectifs, du genre «être plus
présente», qui ne se coche pas et n'aurait jamais dû être écrit sur une liste.

Samedi, 3 février 2024

Don à un organisme, le premier d'une série que je veux tenir douze mois: un différent chaque
mois, choisi la veille, sans recherche exhaustive, parce que je me connais et que la recherche
exhaustive est ma façon préférée de ne rien faire.

On verra en décembre si j'ai tenu.

Dimanche, 17 mars 2024

Souper chez Anna-Lou. Son petit a quatre ans et parle sans arrêt d'un dinosaure précis, pas
des dinosaures en général, un seul, dont il connaît la longueur, le poids et le régime
alimentaire.

Anna-Lou a l'air fatiguée d'une façon différente de 2020: c'est devenu une texture plutôt
qu'un état. On a parlé une heure sans finir une seule phrase, interrompues à chaque fois, et
elle m'a dit en riant qu'elle a oublié comment on tient une conversation d'adulte. Elle
n'avait pas oublié. Elle n'a juste jamais deux minutes de suite.

Samedi, 20 avril 2024

Déménagement de Val. Six personnes, un divan, un escalier en colimaçon. Le divan a gagné,
puis a perdu. Il a fallu enlever une porte.

Samedi, 22 juin 2024

Mariage de Sandrine. Belle journée, discours trop longs, un DJ qui a fait exactement ce qu'on
craignait.

Le moment que je garde: elle a regardé la salle avant de parler et n'a rien dit pendant cinq
secondes. Tout le monde attendait. Elle a juste regardé, une table après l'autre, et j'ai eu
l'impression qu'elle comptait le monde pour être sûre.

Dimanche, 14 juillet 2024

Semaine de vacances qui commence. Aucun plan, c'est le plan.

Samedi, 24 août 2024

Le chalet, encore. C'est devenu une tradition sans qu'on décide jamais que c'en était une.

Lundi, 30 septembre 2024

J'ai atteint cent mille. Je l'écris ici parce que je ne peux le dire à personne sans que ça
sonne bizarre, mais je m'étais donné cet objectif à vingt-trois ans, sur un coin de table,
en pensant que c'était impossible.

Je pensais que je ressentirais quelque chose. J'ai regardé le chiffre, j'ai fermé
l'application, et je suis allée faire la vaisselle.

Vendredi, 15 novembre 2024

Douzième don. J'ai tenu. Ça compte pour le bingo aussi, apparemment.

Mardi, 31 décembre 2024

Rien de spécial et beaucoup de contentement, ce qui est nouveau.
"""

L2025 = """
Vendredi, 10 janvier 2025

Rémi et moi on cherche un appartement ensemble. Sept ans après le stationnement.

On en a parlé pendant trois mois par petites touches, jamais frontalement, chacun testant le
terrain avec des phrases hypothétiques. Puis un mercredi soir il a dit «on le fait ou on
arrête d'en parler» et c'était réglé en quarante secondes. Toutes les décisions importantes
de ma vie ont pris trois mois de préparation et quarante secondes d'exécution.

Samedi, 8 février 2025

Visites. Un avec de la lumière et pas d'espace, un avec de l'espace et pas de lumière, et un
troisième où le proprio a parlé de nous comme d'un «jeune couple» pendant vingt minutes en
nous regardant à peine.

Samedi, 15 mars 2025

Signé. Celui avec la lumière.

Samedi, 26 avril 2025

Déménagement. Camille, Milo, Théo, Zed, et le divan de Val qui me suit comme une malédiction
d'appartement en appartement depuis 2020.

Sept ans après la rue des Peupliers, je refais exactement le même geste: faire le tour des
pièces vides en allumant et en éteignant chaque lumière. Je ne m'en étais pas rendu compte
avant d'écrire ça et d'aller relire septembre 2018. C'est le genre de chose qu'un journal
donne et que la mémoire ne donne pas.

Camille est arrivée avec deux cafés. Elle ne l'a pas fait exprès.

Dimanche, 18 mai 2025

Première fois que je me réveille ici sans me demander où je suis. Trois semaines, c'est
apparemment le délai.

Samedi, 21 juin 2025

Fête d'été sur le balcon. Quatorze personnes, ce qui est douze de trop pour un balcon de
cette taille, et c'était parfait. Les gens débordaient dans le salon, il a fallu emprunter
des chaises au voisin d'en bas, celui du piano, qui est finalement resté.

Vers onze heures, Val et Anna-Lou se sont découvert une connaissance commune et ont passé
quarante minutes à reconstituer comment. C'est mon moment préféré de ce genre de soirée: deux
personnes de deux mondes différents qui trouvent un fil.

Mercredi, 3 septembre 2025

Rentrée. Nouveau projet au travail, celui dont on parle depuis deux ans et dont j'avais fini
par croire qu'il ne se ferait jamais. Il se fait. J'ai une équipe de cinq personnes et aucune
idée de ce que je fais, ce qui est apparemment normal et n'aide pas.

Mardi, 14 octobre 2025

Journée difficile. J'écris ça et rien d'autre.
"""

# A monthly file whose canonical copy and a re-downloaded '(1)' copy carry the same body.

L_DECEMBRE = """
Samedi, 6 décembre 2025

Souper de Noël du bureau, version tranquille. Je suis restée deux heures.

Mercredi, 24 décembre 2025

Réveillon chez Danielle, à six. Elle a fait le ragoût. Toujours trop de clous de girofle, et
je l'ai dit à voix haute pour la première fois en trente-trois ans.

Elle a ri, elle a dit qu'elle le savait, et qu'elle en mettait autant parce que c'est comme
ça que sa mère le faisait. Personne dans cette cuisine n'aime ce ragoût-là. On le mange
depuis trente ans pour une femme morte en 2004.
"""

# Filename carries a decomposed 'é' (NFD). The override that dates it is keyed in NFC.
# The letter itself has no parseable header: the date sits at the end, as prose.

L_ETE_SANS_ENTETE = """
L'été où on n'a rien fait

Trois semaines sans horaire. On s'est levés tard, on a mangé des tomates au-dessus de
l'évier, on a regardé une série au complet en quatre soirs.

Je n'ai pas écrit une ligne de tout le mois et je ne me suis pas sentie coupable, ce qui est
un progrès mesurable.

Écrit en juillet 2024, de mémoire, un peu après coup.
"""

# No date anywhere, no override: this one is held out to the report and never dropped.

L_SANS_DATE = """
Note retrouvée

Je ne sais plus quand j'ai écrit ça. C'était l'hiver, il faisait noir à quatre heures, et je
venais de raccrocher avec quelqu'un.

Je le garde parce que je n'ai pas envie de le jeter.
"""

# A titled special: structured content, deferred to a later pass rather than imported.

L_BINGO = """
Bingo 2023

Cases de l'année, cinq par cinq.

Faire de la céramique. Retourner à Ravenne. Lire vingt livres. Dormir dehors une nuit.
Apprendre à faire le pain.
"""

DRIVE: list[tuple[str, str]] = [
    ("Lettre 1 - automne 2018.docx", L2018),
    ("Lettre 2..docx", L_FETE_2019),
    ("Lettre 3.0.1 - hiver 2019.docx", L2019_HIVER),
    ("Lettre 3.0.2 - printemps 2019.docx", L2019_PRINTEMPS),
    ("Lettre 4 - 2020.docx", L2020),
    ("Lettre 5 - 2021.docx", L2021),
    ("Lettre 6_ - 2022.docx", L2022),
    ("Lettre 7 - 2023.docx", L2023),
    ("Lettre 8 - 2024.docx", L2024),
    ("Lettre 9 - 2025.docx", L2025),
    ("Lettre 9.1 - décembre.docx", L_DECEMBRE),
    # Same body, re-downloaded copy. Dedup must keep the canonical name, not this one.
    ("Lettre 9.1 - décembre (1).docx", L_DECEMBRE),
    ("Lettre 10 - été.docx", L_ETE_SANS_ENTETE),  # written NFD by the builder
    ("Lettre 11 - note.docx", L_SANS_DATE),
    ("Lettre bingo 2023.docx", L_BINGO),
]

# Keyed by filename in NFC. The file on disk is NFD, so a naive lookup misses it.
OVERRIDES = """\
# Manual date resolutions for letters the parser cannot place on its own.
# Keyed by source filename, dates DD-MM-YYYY.

# 'whole': the file is one entry at a fixed date. This letter carries its date in the
# prose at the end ("Écrit en juillet 2024"), which no header parser can be asked to find.
# The mode forces 'day' precision, so there is no point setting one here.
["Lettre 10 - été.docx"]
mode = "whole"
date = "01-07-2024"

# The yearly fête. Its only header is a bare '2019', which is not a parseable date, and a
# whole-number filename label makes it a birthday entry at year precision automatically.
["Lettre 2..docx"]
mode = "whole"
date = "31-12-2019"
"""

# ─────────────────────────── Notion, after the cutover ───────────────────────────
# Notion exports English dates and a property block. Only 'Lettres' pages dated on or
# after 2025-11-01 are prose to import; the rest are noise the collector must drop.

NOTION: list[tuple[str, str]] = [
    ("Lettres novembre 2025 a1b2.md", """\
# 7 novembre 2025

Date: November 7, 2025
Journal: Lettres (Journal)

Premier mois complet dans le nouvel appartement. Le voisin d'en bas joue du piano le dimanche
matin et je n'ai pas encore décidé si ça me dérange. Pour l'instant je dirais non, mais je me
connais.

J'ai recommencé à écrire ici après six semaines de silence. Ça revient vite, comme si le
muscle n'avait pas eu le temps de fondre.
"""),
    ("Lettres novembre 2025 c3d4.md", """\
# 23 novembre 2025

Date: November 23, 2025
Journal: Lettres (Journal)

Fin de semaine à Montréal chez Rémi pour voir sa famille. Sa mère m'a appelée par le nom de
son ex deux fois, puis s'est excusée quatre fois, ce qui était pire. Rémi trouvait ça drôle,
ce qui m'a aidée, et son père a changé de sujet avec une brutalité admirable en demandant si
je m'y connaissais en toitures.

Je ne m'y connais pas en toitures. On en a parlé quarante minutes.
"""),
    ("Lettres decembre 2025 e5f6.md", """\
# 31 décembre 2025

Date: December 31, 2025
Journal: Lettres (Journal)

Bilan rapide: une année où presque tout a changé de place sans que rien ne casse.
"""),
    ("Lettres juin 2026 g7h8.md", """\
# 12 juin 2026

Date: June 12, 2026
Journal: Lettres (Journal)

Camille part six mois. On s'est dit au revoir au Café Ozone, ce qui bouclait quelque chose
que je n'avais pas vu venir: c'est là qu'on s'était assises par terre en 2018, sauf que c'était
mon salon et pas un café, mais c'est le même geste.

Je lui ai dit de m'écrire de vraies lettres. Elle a dit oui en sachant très bien que non, et
j'ai dit d'accord en le sachant aussi.
"""),
    ("Lettres mars 2025 i9j0.md", """\
# 4 mars 2025

Date: March 4, 2025
Journal: Lettres (Journal)

Avant la coupure Notion: cette page double le fichier Word du même mois et ne doit pas être
importée deux fois.
"""),
    ("Abecedaire 2026 k1l2.md", """\
# Abécédaire 2026

Date: February 2, 2026
Journal: Abécédaires (Journal)

A comme aucune idée. B comme brouillon. Contenu structuré, pas de la prose: le collecteur
doit l'écarter.
"""),
]
