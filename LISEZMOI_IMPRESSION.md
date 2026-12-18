# Modèles imprimables du CHU — Elegoo Saturn S

39 bâtiments séparés, un fichier STL par bâtiment, à l'échelle **1:2000**, avec détails ajoutés.
Plateau Saturn S : 196 × 122 × 210 mm. Les modèles sont limités à 190 × 116 mm pour garder une marge.

## Contenu
- `1_Grands/` : 10 bâtiments de 60 m ou plus (B07, B08, B09, B10, B13, B14, B21, B27, B33, B34).
- `2_Moyens/` : 13 bâtiments de 20 à 60 m.
- `3_Petits/` : 16 bâtiments de moins de 20 m.
- `plates/` : plaques déjà organisées pour imprimer plusieurs petits ou moyens bâtiments en une fois.
- `buildings.csv` : surface, hauteur, dimensions du modèle en mm et position de chaque bâtiment.
- `plan_numeros_batiments.png` : plan avec les numéros B## (ils correspondent aux noms de fichiers).
- `make_print_models.py` : script pour tout régénérer (autre échelle, autres hauteurs).

## Détails ajoutés (dimensions pensées pour l'impression résine)
- Socle de 1,2 mm qui dépasse de 1,5 mm autour du bâtiment : meilleure adhérence et assemblage plus simple.
- Bandeaux d'étage en relief (0,25 mm de saillie) tous les 3,2 m réels.
- Acrotère de 0,5 mm sur le pourtour du toit (bâtiments de plus de 6 mm).
- Unités techniques sur les toits (blocs de 1,6 mm) pour les grands bâtiments.
- Les cours intérieures de B27 sont conservées.

## Le grand bâtiment B33
Il mesure environ 185 × 180 mm à cette échelle, donc plus que la largeur utile du plateau. Il est coupé en 2 morceaux (`B33_grands_tileA1.stl` et `B33_grands_tileA2.stl`) à coller après impression.
B33 et B34 semblent se chevaucher sur le plan : vérifiez-les ensemble dans votre trancheur avant d'imprimer.

## À savoir avant d'imprimer
- **Les hauteurs viennent du fichier d'origine : 6 m pour presque tous les bâtiments, 12 m pour B24.** Ce sont probablement des valeurs par défaut, pas des mesures. À 1:2000, 6 m ne font que 3 mm.
- Les modèles sont étanches (vérifié par le script) et prêts pour ChiTuBox ou Lychee.
- Faites un premier test avec un petit bâtiment : les détails de 0,25 à 0,5 mm sont proches de la limite de résolution (environ 0,05 mm).
- Inclinez la pièce de 15 à 30° avec des supports automatiques pour limiter l'effet de succion.
- Le fichier ne contient ni terrain, ni routes, ni arbres.

## Changer l'échelle ou les hauteurs
`python make_print_models.py topoexport_3D_modeling.obj sortie 1000` génère du 1:1000. Les grands bâtiments devront alors être découpés en plusieurs morceaux. Pour des hauteurs réalistes, envoyez-moi le nombre d'étages par bâtiment (B33, B34, etc.) et je régénère les fichiers.
