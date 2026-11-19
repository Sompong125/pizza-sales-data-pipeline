--  สร้างตาราง orders -
CREATE TABLE orders (
    order_id  INTEGER PRIMARY KEY,
    order_datetime  TEXT NOT NULL --รูปเเบบเวลา ISO 8601 YYYY-MM-DD HH:MM:SS 
) STRICT;

-- สร้างตาราง pizza_types -- 
CREATE TABLE pizza_types (
    pizza_type_id  TEXT PRIMARY KEY,
    name  TEXT NOT NULL,
    category  TEXT NOT NULL CHECK (category in ('Chicken','Classic','Supreme','Veggie')),
    ingredients  TEXT NOT NULL
) STRICT;

-- สร้างตาราง pizzas -- 
CREATE TABLE pizzas (
    pizza_id  TEXT PRIMARY KEY,
    pizza_type_id  TEXT NOT NULL REFERENCES pizza_types(pizza_type_id),
    size  TEXT NOT NULL CHECK (size in ('S','M','L','XL','XXL')),
    price_cents  INTEGER NOT NULL CHECK (price_cents > 0) --หน่วยเงินเป็น cents (1 dollar = 100 cents)
) STRICT;

-- สร้างตาราง order_details -- 
CREATE TABLE order_details (
    order_details_id  INTEGER PRIMARY KEY,
    order_id  INTEGER NOT NULL REFERENCES orders(order_id)  ,
    pizza_id  TEXT NOT NULL REFERENCES pizzas(pizza_id),
    quantity  INTEGER NOT NULL CHECK (quantity > 0)
) STRICT;