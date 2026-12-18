-- Q1_own_basket
SELECT basket_id,version,total_kop,budget_kop,valid_until FROM v_basket_totals WHERE owner_id='624a3436-fd71-53f1-b5c8-6f43695b61e2';

-- Q2_positions
SELECT pr.name AS product,s.name AS store,x.packs,x.unit_price_kop,x.packs*x.unit_price_kop AS line_kop FROM positions x JOIN offers o ON o.id=x.offer_id JOIN products pr ON pr.id=o.product_id JOIN stores s ON s.id=o.store_id WHERE x.basket_id='a1a63525-26c8-5826-93c8-0d375fb4d6c9';

-- Q3_candidates
SELECT pr.name AS product,o.price_kop,pr.pack_grams,o.valid_until
FROM baskets b JOIN plans p ON p.id=b.plan_id
JOIN snapshot_offers so ON so.snapshot_id=b.snapshot_id
JOIN v_offers o ON o.id=so.offer_id JOIN products pr ON pr.id=o.product_id JOIN stores st ON st.id=o.store_id
WHERE b.id='a1a63525-26c8-5826-93c8-0d375fb4d6c9' AND p.owner_id='624a3436-fd71-53f1-b5c8-6f43695b61e2'
  AND o.available AND pr.composition_verified AND o.valid_until>'2026-12-17T10:00:00Z'
  AND st.region=p.region
  AND (NOT EXISTS (SELECT 1 FROM plan_stores ps WHERE ps.plan_id=p.id) OR EXISTS (SELECT 1 FROM plan_stores ps WHERE ps.plan_id=p.id AND ps.store_id=st.id))
  AND NOT EXISTS (SELECT 1 FROM restrictions r WHERE r.plan_id=p.id AND r.mandatory AND ((r.kind='CATEGORY' AND r.value=pr.category) OR (r.kind='INGREDIENT' AND EXISTS (SELECT 1 FROM product_ingredients i WHERE i.product_id=pr.id AND i.value=r.value))))
ORDER BY o.price_kop,pr.name;

-- Q4_needs
SELECT n.category,n.min_grams,COALESCE(SUM(CASE WHEN pr.category=n.category THEN x.packs*pr.pack_grams ELSE 0 END),0) AS selected_grams
FROM baskets b JOIN needs n ON n.plan_id=b.plan_id LEFT JOIN positions x ON x.basket_id=b.id LEFT JOIN offers o ON o.id=x.offer_id LEFT JOIN products pr ON pr.id=o.product_id WHERE b.id='a1a63525-26c8-5826-93c8-0d375fb4d6c9' GROUP BY n.category,n.min_grams;

-- Q5_expired
SELECT pr.name,o.valid_until FROM snapshot_offers so JOIN v_offers o ON o.id=so.offer_id JOIN products pr ON pr.id=o.product_id WHERE so.snapshot_id='42dbccdd-b4ea-5797-abdd-f58bee06a044' AND o.valid_until<='2026-12-17T10:00:00Z';

-- Q6_foreign
SELECT basket_id FROM v_basket_totals WHERE basket_id='3b0d826e-69a7-52d2-8db2-acd3a825544e' AND owner_id='624a3436-fd71-53f1-b5c8-6f43695b61e2';
