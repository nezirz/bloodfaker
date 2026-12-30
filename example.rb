ActiveRecord::Schema[7.1].define(version: 1) do
  create_table "order_items", force: :cascade do |t|
    t.bigint "order_id", null: false
    t.bigint "product_id", null: false
    t.integer "quantity", null: false
    t.index ["order_id", "product_id"], unique: true
  end

  create_table "orders", force: :cascade do |t|
    t.bigint "buyer_id", null: false
    t.decimal "total", precision: 8, scale: 2
    t.timestamps
  end

  create_table "products", force: :cascade do |t|
    t.string "sku", null: false
    t.string "title"
    t.integer "price_cents"
    t.index ["sku"], unique: true
  end

  create_table "users", force: :cascade do |t|
    t.string "name"
    t.string "email", null: false
    t.boolean "active"
    t.date "birthday"
    t.index ["email"], unique: true
  end

  add_foreign_key "order_items", "orders"
  add_foreign_key "order_items", "products"
  add_foreign_key "orders", "users", column: "buyer_id"
end
