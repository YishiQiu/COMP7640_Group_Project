# COMP7640 E-Commerce Marketplace

A command-line e-commerce platform built with Python, PyMySQL, and MySQL for the COMP7640 Database Systems & Administration group project.

This project models a multi-vendor marketplace where customers can browse products, search by tags, place orders, modify orders before shipping, and manage transaction records.

## Overview

The system is designed around the core requirements in the course project:

- multi-vendor marketplace support
- customer and order management
- product catalog management
- product discovery by name or tags
- order placement and order modification
- transaction tracking for vendor-level payments

## Features

- Display all vendors
- Onboard new vendors
- Display all customers
- Add new customers
- Display all products
- Browse products by vendor
- Search products by product name or tags
- Add new products to a vendor catalog
- Place new orders
- Remove products from an order before shipping
- Cancel an order before shipping
- Display all transactions
- Create, update, and delete transaction records
- Initialize or reset the database from the shared SQL file

## Tech Stack

- Python 3
- PyMySQL
- MySQL 8
- Optional Docker / Docker Compose for local setup

## Database Design

The project uses the following relational tables:

- `vendors`
- `customers`
- `products`
- `orders`
- `order_items`
- `transactions`

### Relationship Summary

- One vendor can have many products.
- One customer can place many orders.
- One order can contain many order items.
- One product can appear in many order items.
- One order can generate multiple transactions when products come from different vendors.

### Design Note

`order_items` is used to represent the product list inside each order. This keeps the design normalized and allows one order to contain multiple products with different quantities.

## Project Structure

- `groupX_insert_sql.txt`: schema creation, constraints, and sample data
- `.env.example`: environment variable template
- `docker-compose.yml`: optional Docker-based MySQL setup
- `requirements.txt`: Python dependencies
- `src/main.py`: CLI entry point
- `src/db.py`: database helper functions
- `src/modules/vendor_service.py`: vendor-related features
- `src/modules/customer_service.py`: customer-related features
- `src/modules/product_service.py`: product-related features
- `src/modules/order_service.py`: order placement and modification
- `src/modules/transaction_service.py`: transaction logic

## Quick Start

### Option A: Local Python + Docker MySQL

1. Copy `.env.example` to `.env`
2. Start MySQL:

```bash
docker compose up -d db
```

3. Set up the Python environment:

```bash
bash scripts/setup_local.sh
```

4. Run the program:

```bash
source .venv/bin/activate
python src/main.py
```

5. Inside the CLI, choose menu option `16` to initialize the database from `groupX_insert_sql.txt`

### Option B: Manual MySQL Setup

If MySQL is already installed locally:

1. Copy `.env.example` to `.env`
2. Update the MySQL connection values in `.env`
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the program:

```bash
python src/main.py
```

5. Inside the CLI, choose menu option `16` to initialize the database

## Environment Variables

Example `.env` file:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=comp7640_root_password
DB_NAME=comp7640_marketplace
DB_CHARSET=utf8mb4
```

## Main Menu

After startup, the CLI provides these main functions:

- `1` List all vendors
- `2` Add a new vendor
- `3` List all customers
- `4` Add a new customer
- `5` List all products
- `6` Browse products by vendor
- `7` Search products by tag or name
- `8` Add a new product
- `9` List all orders
- `10` Place a new order
- `11` Modify an existing order
- `12` List all transactions
- `13` Create a transaction manually
- `14` Update a transaction
- `15` Delete a transaction
- `16` Initialize or reset the database

## Sample Data

The SQL file includes sample:

- vendors
- customers
- products
- orders
- order items
- transactions

It also includes:

- a shipped order example
- a cancelled order example
- a cross-vendor order example
- refund-related transaction data

## Notes

- The default schema file is `groupX_insert_sql.txt`. Before final submission, rename it using your actual group number if required by the course instructions.
- If you change the SQL file and are using Docker volumes, rebuild the database with:

```bash
docker compose down -v
docker compose up -d db
```

## License

This repository was created for academic course project use.
