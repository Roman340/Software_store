BEGIN;
INSERT INTO categories(name) VALUES ('Офисные'),('Графика') ON CONFLICT DO NOTHING;
INSERT INTO license_types(name) VALUES ('1 год'),('Бессрочная') ON CONFLICT DO NOTHING;
INSERT INTO products(category_id,name,version,developer,description)
SELECT c.id,v.name,v.version,'Softbox Demo',v.description
FROM (VALUES ('Офисные','Demo Office','1.0','Учебный офисный пакет'),
             ('Графика','Demo Draw','2.0','Учебный графический редактор')) AS v(category,name,version,description)
JOIN categories c ON c.name=v.category
WHERE NOT EXISTS (SELECT 1 FROM products p WHERE p.name=v.name AND p.developer='Softbox Demo');
INSERT INTO offers(product_id,license_type_id,price)
SELECT p.id,t.id,CASE WHEN t.name='1 год' THEN 990.00 ELSE 2490.00 END
FROM products p CROSS JOIN license_types t
WHERE p.developer='Softbox Demo' AND p.name IN ('Demo Office','Demo Draw') AND t.name IN ('1 год','Бессрочная')
ON CONFLICT DO NOTHING;
INSERT INTO license_keys(offer_id,code)
SELECT o.id,'DEMO-'||o.id||'-'||n
FROM offers o JOIN products p ON p.id=o.product_id CROSS JOIN generate_series(1,5) AS n
WHERE p.developer='Softbox Demo' AND p.name IN ('Demo Office','Demo Draw')
ON CONFLICT DO NOTHING;
COMMIT;
