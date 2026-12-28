-- Farkı en az 40 yüzde puan olan komşu ilçe çiftleri.
SELECT x.ad AS ilce_a, y.ad AS ilce_b, ROUND(k.fark_pp,2) AS fark_puan
FROM komsu k
JOIN ilce x ON x.kod=k.a
JOIN ilce y ON y.kod=k.b
WHERE k.fark_pp >= 40
ORDER BY k.fark_pp DESC;
