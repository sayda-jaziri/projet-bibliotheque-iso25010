-- Comptage des données en base (preuve de connexion application <-> PostgreSQL et de persistance)
SELECT (SELECT count(*) FROM livres)       AS livres,
       (SELECT count(*) FROM exemplaires)  AS exemplaires,
       (SELECT count(*) FROM utilisateurs) AS utilisateurs,
       (SELECT count(*) FROM prets)        AS prets,
       (SELECT count(*) FROM audit_log)    AS lignes_audit;
