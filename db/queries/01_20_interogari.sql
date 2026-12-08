SELECT simbol_ticker, denumire_companie, tip_activ
FROM ACTIVE
WHERE tip_activ = 'ACTIUNE'
ORDER BY simbol_ticker ASC;

SELECT id_portofoliu, denumire, moneda, sold_cash
FROM PORTOFOLII
WHERE moneda = 'USD' AND sold_cash > 10000
ORDER BY sold_cash DESC;

SELECT a.simbol_ticker, a.denumire_companie, s.nume_sector
FROM ACTIVE a
INNER JOIN SECTOARE s ON a.id_sector = s.id_sector
ORDER BY s.nume_sector, a.simbol_ticker;

SELECT u.nume AS investitor, u.email, p.denumire AS portofoliu, p.sold_cash, p.moneda
FROM UTILIZATORI u
INNER JOIN PORTOFOLII p ON u.id_utilizator = p.id_utilizator
WHERE u.rol = 'INVESTITOR';

SELECT o.id_ordin, p.denumire AS portofoliu, a.simbol_ticker, o.tip_ordin, 
       o.cantitate_solicitata, o.pret_limita, o.status, o.data_plasarii
FROM ORDINE o
JOIN PORTOFOLII p ON o.id_portofoliu = p.id_portofoliu
JOIN ACTIVE a ON o.id_activ = a.id_activ
ORDER BY o.data_plasarii DESC;

SELECT t.id_tranzactie, a.simbol_ticker, o.tip_ordin, t.cantitate_executata, 
       t.pret_executie, (t.cantitate_executata * t.pret_executie) AS valoare_bruta, t.comision
FROM TRANZACTII t
JOIN ORDINE o ON t.id_ordin = o.id_ordin
JOIN ACTIVE a ON o.id_activ = a.id_activ;

SELECT s.nume_sector, COUNT(a.id_activ) AS numar_active
FROM SECTOARE s
LEFT JOIN ACTIVE a ON s.id_sector = a.id_sector
GROUP BY s.nume_sector
ORDER BY numar_active DESC;

SELECT p.denumire AS portofoliu, 
       COUNT(pz.id_activ) AS nr_companii_detinute,
       SUM(pz.cantitate_totala * pz.pret_mediu_achizitie) AS valoare_investita
FROM PORTOFOLII p
JOIN POZITII pz ON p.id_portofoliu = pz.id_portofoliu
GROUP BY p.denumire;

SELECT a.simbol_ticker, a.denumire_companie, ROUND(AVG(c.volum), 0) AS volum_mediu
FROM ACTIVE a
JOIN COTATII_ZILNICE c ON a.id_activ = c.id_activ
GROUP BY a.simbol_ticker, a.denumire_companie
HAVING AVG(c.volum) > 30000000;

SELECT p.denumire AS portofoliu, COUNT(o.id_ordin) AS total_ordine
FROM PORTOFOLII p
JOIN ORDINE o ON p.id_portofoliu = o.id_portofoliu
GROUP BY p.denumire
HAVING COUNT(o.id_ordin) >= 2;

SELECT a.simbol_ticker, c.data_cotatie, c.pret_inchidere
FROM ACTIVE a
JOIN COTATII_ZILNICE c ON a.id_activ = c.id_activ
WHERE c.pret_inchidere > (SELECT AVG(pret_inchidere) FROM COTATII_ZILNICE);

SELECT nume, email
FROM UTILIZATORI
WHERE id_utilizator IN (
    SELECT p.id_utilizator
    FROM PORTOFOLII p
    JOIN PREDICTII_IA pr ON p.id_portofoliu = pr.id_portofoliu
    WHERE pr.directie_trend = 'BULLISH'
);

SELECT a.simbol_ticker, c.data_cotatie, c.pret_inchidere
FROM ACTIVE a
JOIN COTATII_ZILNICE c ON a.id_activ = c.id_activ
WHERE c.data_cotatie = (
    SELECT MAX(c2.data_cotatie)
    FROM COTATII_ZILNICE c2
    WHERE c2.id_activ = a.id_activ
);

SELECT p.denumire AS portofoliu, a.simbol_ticker, pz.cantitate_totala,
       pz.pret_mediu_achizitie AS pret_cumparare,
       c.pret_inchidere AS pret_curent,
       ROUND((c.pret_inchidere - pz.pret_mediu_achizitie) * pz.cantitate_totala, 2) AS profit_pierdere_usd
FROM POZITII pz
JOIN PORTOFOLII p ON pz.id_portofoliu = p.id_portofoliu
JOIN ACTIVE a ON pz.id_activ = a.id_activ
JOIN COTATII_ZILNICE c ON a.id_activ = c.id_activ;

SELECT p.denumire AS portofoliu, SUM(inc.suma_totala_incasata) AS total_dividende_incasate
FROM PORTOFOLII p
JOIN INCASARI_DIVIDENDE inc ON p.id_portofoliu = inc.id_portofoliu
GROUP BY p.denumire;

CREATE OR REPLACE VIEW V_SUMAR_PREDICTII_IA AS
SELECT pr.id_predictie, a.simbol_ticker, a.denumire_companie, 
       p.denumire AS portofoliu_evaluat, pr.clasa_risc, 
       pr.orizont_zile, pr.pret_estimat, pr.directie_trend
FROM PREDICTII_IA pr
JOIN ACTIVE a ON pr.id_activ = a.id_activ
LEFT JOIN PORTOFOLII p ON pr.id_portofoliu = p.id_portofoliu;

SELECT * FROM V_SUMAR_PREDICTII_IA
WHERE clasa_risc IN ('SCAZUT', 'MEDIU');

INSERT INTO ORDINE (id_portofoliu, id_activ, tip_ordin, cantitate_solicitata, pret_limita, status)
VALUES (2, 3, 'BUY', 15, 420.00, 'PLASAT');

UPDATE ORDINE
SET status = 'ANULAT'
WHERE id_ordin = 3 AND status = 'PLASAT';

DELETE FROM ORDINE
WHERE status = 'ANULAT';
