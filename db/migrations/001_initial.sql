BEGIN;

CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login text NOT NULL CHECK (btrim(login) <> ''),
    password_hash text NOT NULL,
    role text NOT NULL DEFAULT 'customer'
        CHECK (role IN ('customer', 'manager', 'admin'))
);

CREATE UNIQUE INDEX users_login_unique ON users (lower(login));

CREATE TABLE categories (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE CHECK (btrim(name) <> '')
);

CREATE TABLE products (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_id bigint NOT NULL REFERENCES categories (id),
    name text NOT NULL CHECK (btrim(name) <> ''),
    version text NOT NULL,
    developer text NOT NULL,
    description text NOT NULL DEFAULT '',
    is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE system_requirements (
    product_id bigint PRIMARY KEY REFERENCES products (id) ON DELETE CASCADE,
    min_windows_version smallint CHECK (min_windows_version IN (10, 11)),
    min_ram_mb integer CHECK (min_ram_mb > 0),
    min_disk_mb integer CHECK (min_disk_mb > 0)
);

CREATE TABLE license_types (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE CHECK (btrim(name) <> '')
);

CREATE TABLE offers (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id bigint NOT NULL REFERENCES products (id),
    license_type_id bigint NOT NULL REFERENCES license_types (id),
    price numeric(12, 2) NOT NULL
        CHECK (price >= 0 AND price <> 'NaN'::numeric),
    is_active boolean NOT NULL DEFAULT true,
    UNIQUE (product_id, license_type_id)
);

CREATE TABLE orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users (id),
    request_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, request_id)
);

CREATE TABLE order_items (
    order_id bigint NOT NULL REFERENCES orders (id),
    offer_id bigint NOT NULL REFERENCES offers (id),
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(12, 2) NOT NULL
        CHECK (unit_price >= 0 AND unit_price <> 'NaN'::numeric),
    PRIMARY KEY (order_id, offer_id)
);

CREATE TABLE license_keys (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    offer_id bigint NOT NULL REFERENCES offers (id),
    code text NOT NULL UNIQUE CHECK (btrim(code) <> ''),
    -- NULL means the key is available. An issued key must match the item's offer.
    order_id bigint,
    FOREIGN KEY (order_id, offer_id) REFERENCES order_items (order_id, offer_id)
);

CREATE INDEX products_category_idx ON products (category_id);
CREATE INDEX offers_license_type_idx ON offers (license_type_id);
CREATE INDEX orders_history_idx ON orders (user_id, created_at DESC);
CREATE INDEX orders_report_idx ON orders (created_at);
CREATE INDEX order_items_offer_idx ON order_items (offer_id);
CREATE INDEX license_keys_stock_idx ON license_keys (offer_id, order_id, id);
CREATE INDEX license_keys_order_idx ON license_keys (order_id, offer_id)
    WHERE order_id IS NOT NULL;

COMMIT;
