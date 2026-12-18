-- PostgreSQL target; run on empty database.

CREATE TABLE buyers (
  id UUID PRIMARY KEY
);

CREATE TABLE buyer_preferences (
  buyer_id UUID NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(buyer_id,value)
);

CREATE TABLE stores (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL
);

CREATE TABLE plans (
  id UUID PRIMARY KEY,
  owner_id UUID NOT NULL REFERENCES buyers(id),
  series_id UUID NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0),
  budget_kop BIGINT NOT NULL CHECK(budget_kop>0),
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  region TEXT NOT NULL,
  CHECK(end_date>=start_date),
  UNIQUE(owner_id,series_id,revision)
);

CREATE TABLE plan_stores (
  plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  store_id UUID NOT NULL REFERENCES stores(id),
  PRIMARY KEY(plan_id,store_id)
);

CREATE TABLE plan_preferences (
  plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(plan_id,value)
);

CREATE TABLE restrictions (
  plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK(kind IN ('INGREDIENT','CATEGORY')),
  value TEXT NOT NULL,
  mandatory BOOLEAN NOT NULL DEFAULT TRUE CHECK(mandatory IN (TRUE,FALSE)),
  PRIMARY KEY(plan_id,kind,value)
);

CREATE TABLE needs (
  plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  min_grams BIGINT NOT NULL CHECK(min_grams>0),
  PRIMARY KEY(plan_id,category)
);

CREATE TABLE products (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  pack_grams INTEGER NOT NULL CHECK(pack_grams>0),
  composition_verified BOOLEAN NOT NULL DEFAULT FALSE CHECK(composition_verified IN (TRUE,FALSE)),
  energy_kcal_100g NUMERIC(10,3) CHECK(energy_kcal_100g>=0),
  protein_g_100g NUMERIC(10,3) CHECK(protein_g_100g>=0),
  fat_g_100g NUMERIC(10,3) CHECK(fat_g_100g>=0),
  carbs_g_100g NUMERIC(10,3) CHECK(carbs_g_100g>=0)
);

CREATE TABLE product_ingredients (
  product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(product_id,value)
);

CREATE TABLE offers (
  id UUID PRIMARY KEY,
  product_id UUID NOT NULL REFERENCES products(id),
  store_id UUID NOT NULL REFERENCES stores(id),
  price_kop BIGINT NOT NULL CHECK(price_kop>=0),
  available BOOLEAN NOT NULL CHECK(available IN (TRUE,FALSE)),
  checked_at TIMESTAMPTZ NOT NULL,
  supplier_until TIMESTAMPTZ,
  promo_until TIMESTAMPTZ,
  UNIQUE(id,price_kop)
);

CREATE TABLE catalog_snapshots (
  id UUID PRIMARY KEY,
  created_at TIMESTAMPTZ NOT NULL,
  source_complete BOOLEAN NOT NULL CHECK(source_complete IN (TRUE,FALSE))
);

CREATE TABLE snapshot_offers (
  snapshot_id UUID NOT NULL REFERENCES catalog_snapshots(id) ON DELETE CASCADE,
  offer_id UUID NOT NULL REFERENCES offers(id),
  PRIMARY KEY(snapshot_id,offer_id)
);

CREATE TABLE baskets (
  id UUID PRIMARY KEY,
  plan_id UUID NOT NULL REFERENCES plans(id),
  snapshot_id UUID NOT NULL UNIQUE REFERENCES catalog_snapshots(id),
  version INTEGER NOT NULL DEFAULT 1 CHECK(version>0),
  status TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','CONFIRMED')),
  calculated_at TIMESTAMPTZ NOT NULL,
  UNIQUE(id,snapshot_id)
);

CREATE TABLE positions (
  id UUID PRIMARY KEY,
  basket_id UUID NOT NULL,
  snapshot_id UUID NOT NULL,
  offer_id UUID NOT NULL,
  packs INTEGER NOT NULL CHECK(packs>0),
  unit_price_kop BIGINT NOT NULL CHECK(unit_price_kop>=0),
  FOREIGN KEY(basket_id,snapshot_id) REFERENCES baskets(id,snapshot_id) ON DELETE CASCADE,
  FOREIGN KEY(snapshot_id,offer_id) REFERENCES snapshot_offers(snapshot_id,offer_id),
  FOREIGN KEY(offer_id,unit_price_kop) REFERENCES offers(id,price_kop)
);

CREATE INDEX idx_plans_owner ON plans(owner_id);

CREATE INDEX idx_baskets_plan ON baskets(plan_id);

CREATE INDEX idx_positions_basket ON positions(basket_id);

CREATE INDEX idx_offers_product_store ON offers(product_id,store_id);

CREATE INDEX idx_snapshot_offer ON snapshot_offers(offer_id);

CREATE VIEW v_offers AS SELECT offers.*, LEAST(checked_at + interval '24 hours', COALESCE(supplier_until, checked_at + interval '24 hours'), COALESCE(promo_until, checked_at + interval '24 hours')) AS valid_until FROM offers;

CREATE VIEW v_basket_totals AS
SELECT b.id AS basket_id,b.version,b.status,p.owner_id,p.budget_kop,
       COALESCE(SUM(CAST(x.packs AS BIGINT)*x.unit_price_kop),0) AS total_kop,
       MIN(o.valid_until) AS valid_until,COUNT(x.id) AS position_count
FROM baskets b JOIN plans p ON p.id=b.plan_id
LEFT JOIN positions x ON x.basket_id=b.id
LEFT JOIN v_offers o ON o.id=x.offer_id
GROUP BY b.id,b.version,b.status,p.owner_id,p.budget_kop;
