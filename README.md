# Dekal

Application privée d'administration générale de l'écosystème DEKAL HOUSE.

## Principes
- Accès réservé au fondateur ; aucune inscription publique.
- Les plateformes restent autonomes et conservent leurs propres espaces d'administration.
- Le tableau de bord centralise uniquement des statistiques agrégées.
- Les données absentes ne sont jamais remplacées par des chiffres fictifs.

## Stack
Django, PostgreSQL (Neon), WhiteNoise et Render.

## Configuration
Le déploiement Render demande les variables `DATABASE_URL`, `FOUNDER_USERNAME` et `FOUNDER_PASSWORD`. Le compte fondateur est créé automatiquement au démarrage.
Le jeton `DEKAL_INGEST_TOKEN` protège l'API de réception des statistiques.

## API de statistiques
POST `/api/v1/metrics/` avec l'en-tête `X-Dekal-Token` et un JSON contenant `platform` (slug) et les compteurs agrégés : `visitors`, `unique_visitors`, `registered_users`, `active_users`, `projects`, `developers`, `reviews`.

Les plateformes doivent d'abord être enregistrées depuis l'administration Django à `/control/`. Aucune donnée nominative n'est collectée par cette API.
