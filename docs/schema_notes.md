# Schema Notes

## Final table list

1. `vendors`
2. `customers`
3. `products`
4. `orders`
5. `order_items`
6. `transactions`

## Team coordination notes

- `vendors`, `customers`, and `products` are master data tables.
- `orders`, `order_items`, and `transactions` are business process tables.
- If someone wants to change a primary key or foreign key, the whole group should agree first.
- Everyone should add test data in `groupX_insert_sql.txt` instead of creating separate SQL files unless your leader decides otherwise.

## Recommended implementation order

1. Import the SQL schema.
2. Finish vendor and product functions.
3. Finish customer and order functions.
4. Finish transaction logic for multi-vendor orders.
5. Integrate everything into `src/main.py`.
