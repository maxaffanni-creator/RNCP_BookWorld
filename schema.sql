CREATE TABLE "orders" (
"order_id" TEXT,
  "order_date" TEXT,
  "book_id" TEXT,
  "country_code" TEXT,
  "channel_code" TEXT,
  "quantity" INTEGER,
  "discount_rate" REAL,
  "book_name" TEXT,
  "customer_id" TEXT
);
CREATE TABLE "acquisition_costs" (
"channel_code" TEXT,
  "channel_name" TEXT,
  "acquisition_cost_gbp" REAL
);
CREATE TABLE "category_margin" (
"category_name" TEXT,
  "margin_rate" REAL
);
CREATE TABLE "vat_rates" (
"country_code" TEXT,
  "country_name" TEXT,
  "standard_rate" INTEGER,
  "books_vat_rate" REAL,
  "currency_code" TEXT
);
CREATE TABLE "books" (
"title" TEXT,
  "price" REAL,
  "category" TEXT
);
CREATE TABLE "calendar_rates" (
"date" TEXT,
  "base" TEXT,
  "quote" TEXT,
  "rate" REAL
);
CREATE TABLE "stg_orders" (
"order_id" TEXT,
  "order_date" TEXT,
  "customer_id" TEXT,
  "country_code" TEXT,
  "country_name" TEXT,
  "channel_code" TEXT,
  "title" TEXT,
  "category" TEXT,
  "quantity" INTEGER,
  "unit_price_gbp" REAL,
  "discount_rate" REAL,
  "vat_rate_pct" REAL,
  "margin_rate" REAL,
  "margin_imputed" INTEGER,
  "acquisition_cost_gbp" REAL,
  "gbp_eur_rate" REAL,
  "GBP_sales_ht" REAL,
  "GBP_vat_collected" REAL,
  "GBP_sales_ttc" REAL,
  "GBP_gross_margin" REAL,
  "GBP_net_margin" REAL,
  "EUR_sales_ht" REAL,
  "EUR_vat_collected" REAL,
  "EUR_sales_ttc" REAL,
  "EUR_gross_margin" REAL,
  "EUR_net_margin" REAL
);
CREATE TABLE "mart_sales_by_country" (
"country_code" TEXT,
  "country_name" TEXT,
  "total_quantity" INTEGER,
  "total_orders" INTEGER,
  "total_sales_gbp" REAL,
  "total_margin_gbp" REAL,
  "total_sales_eur" REAL,
  "total_margin_eur" REAL
);
