-- SQLite executable prototype; foreign_keys must be enabled per connection.
PRAGMA foreign_keys=ON;

CREATE TABLE buyers (
  id TEXT NOT NULL PRIMARY KEY
);

CREATE TABLE buyer_preferences (
  buyer_id TEXT NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(buyer_id,value)
);

CREATE TABLE stores (
  id TEXT NOT NULL PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL
);

CREATE TABLE plans (
  id TEXT NOT NULL PRIMARY KEY,
  owner_id TEXT NOT NULL REFERENCES buyers(id),
  series_id TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0) CHECK(typeof(revision)='integer'),
  budget_kop INTEGER NOT NULL CHECK(budget_kop>0) CHECK(typeof(budget_kop)='integer'),
  start_date TEXT NOT NULL,
  end_date TEXT NOT NULL,
  region TEXT NOT NULL,
  CHECK(end_date>=start_date),
  UNIQUE(owner_id,series_id,revision)
);

CREATE TABLE plan_stores (
  plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  store_id TEXT NOT NULL REFERENCES stores(id),
  PRIMARY KEY(plan_id,store_id)
);

CREATE TABLE plan_preferences (
  plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(plan_id,value)
);

CREATE TABLE restrictions (
  plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK(kind IN ('INGREDIENT','CATEGORY')),
  value TEXT NOT NULL,
  mandatory INTEGER NOT NULL DEFAULT TRUE CHECK(mandatory IN (TRUE,FALSE)) CHECK(typeof(mandatory)='integer'),
  PRIMARY KEY(plan_id,kind,value)
);

CREATE TABLE needs (
  plan_id TEXT NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  min_grams INTEGER NOT NULL CHECK(min_grams>0) CHECK(typeof(min_grams)='integer'),
  PRIMARY KEY(plan_id,category)
);

CREATE TABLE products (
  id TEXT NOT NULL PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  pack_grams INTEGER NOT NULL CHECK(pack_grams>0) CHECK(typeof(pack_grams)='integer'),
  composition_verified INTEGER NOT NULL DEFAULT FALSE CHECK(composition_verified IN (TRUE,FALSE)) CHECK(typeof(composition_verified)='integer'),
  energy_kcal_100g NUMERIC(10,3) CHECK(energy_kcal_100g>=0),
  protein_g_100g NUMERIC(10,3) CHECK(protein_g_100g>=0),
  fat_g_100g NUMERIC(10,3) CHECK(fat_g_100g>=0),
  carbs_g_100g NUMERIC(10,3) CHECK(carbs_g_100g>=0)
);

CREATE TABLE product_ingredients (
  product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  value TEXT NOT NULL,
  PRIMARY KEY(product_id,value)
);

CREATE TABLE offers (
  id TEXT NOT NULL PRIMARY KEY,
  product_id TEXT NOT NULL REFERENCES products(id),
  store_id TEXT NOT NULL REFERENCES stores(id),
  price_kop INTEGER NOT NULL CHECK(price_kop>=0) CHECK(typeof(price_kop)='integer'),
  available INTEGER NOT NULL CHECK(available IN (TRUE,FALSE)) CHECK(typeof(available)='integer'),
  checked_at TEXT NOT NULL,
  supplier_until TEXT,
  promo_until TEXT,
  UNIQUE(id,price_kop)
);

CREATE TABLE catalog_snapshots (
  id TEXT NOT NULL PRIMARY KEY,
  created_at TEXT NOT NULL,
  source_complete INTEGER NOT NULL CHECK(source_complete IN (TRUE,FALSE)) CHECK(typeof(source_complete)='integer')
);

CREATE TABLE snapshot_offers (
  snapshot_id TEXT NOT NULL REFERENCES catalog_snapshots(id) ON DELETE CASCADE,
  offer_id TEXT NOT NULL REFERENCES offers(id),
  PRIMARY KEY(snapshot_id,offer_id)
);

CREATE TABLE baskets (
  id TEXT NOT NULL PRIMARY KEY,
  plan_id TEXT NOT NULL REFERENCES plans(id),
  snapshot_id TEXT NOT NULL UNIQUE REFERENCES catalog_snapshots(id),
  version INTEGER NOT NULL DEFAULT 1 CHECK(version>0) CHECK(typeof(version)='integer'),
  status TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','CONFIRMED')),
  calculated_at TEXT NOT NULL,
  UNIQUE(id,snapshot_id)
);

CREATE TABLE positions (
  id TEXT NOT NULL PRIMARY KEY,
  basket_id TEXT NOT NULL,
  snapshot_id TEXT NOT NULL,
  offer_id TEXT NOT NULL,
  packs INTEGER NOT NULL CHECK(packs>0) CHECK(typeof(packs)='integer'),
  unit_price_kop INTEGER NOT NULL CHECK(unit_price_kop>=0) CHECK(typeof(unit_price_kop)='integer'),
  FOREIGN KEY(basket_id,snapshot_id) REFERENCES baskets(id,snapshot_id) ON DELETE CASCADE,
  FOREIGN KEY(snapshot_id,offer_id) REFERENCES snapshot_offers(snapshot_id,offer_id),
  FOREIGN KEY(offer_id,unit_price_kop) REFERENCES offers(id,price_kop)
);

CREATE INDEX idx_plans_owner ON plans(owner_id);

CREATE INDEX idx_baskets_plan ON baskets(plan_id);

CREATE INDEX idx_positions_basket ON positions(basket_id);

CREATE INDEX idx_offers_product_store ON offers(product_id,store_id);

CREATE INDEX idx_snapshot_offer ON snapshot_offers(offer_id);

CREATE VIEW v_offers AS SELECT offers.*, min(strftime('%Y-%m-%dT%H:%M:%SZ',checked_at,'+24 hours'), coalesce(supplier_until,strftime('%Y-%m-%dT%H:%M:%SZ',checked_at,'+24 hours')), coalesce(promo_until,strftime('%Y-%m-%dT%H:%M:%SZ',checked_at,'+24 hours'))) AS valid_until FROM offers;

CREATE VIEW v_basket_totals AS
SELECT b.id AS basket_id,b.version,b.status,p.owner_id,p.budget_kop,
       COALESCE(SUM(CAST(x.packs AS BIGINT)*x.unit_price_kop),0) AS total_kop,
       MIN(o.valid_until) AS valid_until,COUNT(x.id) AS position_count
FROM baskets b JOIN plans p ON p.id=b.plan_id
LEFT JOIN positions x ON x.basket_id=b.id
LEFT JOIN v_offers o ON o.id=x.offer_id
GROUP BY b.id,b.version,b.status,p.owner_id,p.budget_kop;
