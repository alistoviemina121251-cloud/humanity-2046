# Mettre HUMANITY 2046 en ligne

## Pourquoi pas GitHub Pages seul ?

GitHub Pages n'héberge que des fichiers statiques. HUMANITY 2046 a besoin d'un serveur Python
(API, base de données, comptes, administration, quiz, AURA). La solution retenue :

- **GitHub** : code source public et intégration continue (`.github/workflows/ci.yml` lance les
  tests backend, les tests frontend et le build à chaque envoi) ;
- **Render** : héberge le site complet à partir du dépôt, grâce au blueprint `render.yaml`.

## Architecture en ligne

Un seul service web : l'image `Dockerfile` (à la racine) compile le frontend puis le fait servir
par l'API FastAPI (`FRONTEND_DIST`). Site et API partagent la même origine HTTPS : le cookie de
session httpOnly fonctionne sans CORS. La base est un fichier SQLite dans le conteneur : aucun coût,
aucune date d'expiration.

## Étapes

1. **Envoyer le code sur GitHub** (dépôt public).
2. Créer un compte sur <https://render.com> (connexion possible avec GitHub).
3. Dans Render : **New → Blueprint**, choisir le dépôt `humanity-2046`, puis **Apply**.
4. Render demande deux valeurs :
   - `ADMIN_INITIAL_PASSWORD` : **obligatoire**, un mot de passe que vous seul connaissez
     (12 caractères minimum, majuscule, minuscule, chiffre). Le mot de passe de développement
     figure dans le code public : l'application **refuse de démarrer** en production avec lui.
   - `ANTHROPIC_API_KEY` : facultatif. Vide, AURA fonctionne en mode local et l'affiche.
5. Attendre la fin du déploiement (quelques minutes au premier build), puis ouvrir l'adresse
   `https://humanity-2046-xxxx.onrender.com` donnée par Render.
6. Se connecter à `/connexion` avec `admin@humanity2046.org` et le mot de passe choisi, puis le
   changer (l'administration reste bloquée tant qu'il n'est pas changé).

`SECRET_KEY` est générée automatiquement par Render et n'apparaît jamais dans le dépôt.
Chaque envoi sur la branche `main` redéploie le site (`autoDeploy`).

## Limites de l'offre gratuite

Les conditions changent : vérifiez-les sur <https://render.com/pricing> avant la soutenance.
Points à connaître au moment de la rédaction :

- le service se met en veille après une période sans visite ; la première visite suivante prend
  alors plusieurs dizaines de secondes. **Ouvrez le site quelques minutes avant une démonstration** ;
- le disque du service n'est pas persistant : à chaque redémarrage (réveil après veille,
  redéploiement), la base SQLite est recréée. Les **47 expositions, quiz et salles reviennent
  automatiquement** (seed) ; les comptes créés, la progression, les propositions 2050 et les images
  téléversées sont perdus. Le mot de passe administrateur repart de `ADMIN_INITIAL_PASSWORD` ;
- pour des données persistantes : ajouter une base PostgreSQL (Render, Neon…) et définir
  `DATABASE_URL` ; l'application la prend en charge sans modification.

## Autres options

| Besoin | Solution |
|---|---|
| Tout sur votre machine, comme en production | `docker compose up --build` (nginx + API + PostgreSQL, voir README) |
| Autre hébergeur Docker (Railway, Fly.io, un VPS) | Même `Dockerfile` racine ; définir `ENVIRONMENT=production`, `SECRET_KEY`, `ADMIN_INITIAL_PASSWORD`, `DATABASE_URL`, `COOKIE_SECURE=true` |
