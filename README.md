# exam01 — E-commerce Microservices (Django + DB per service)

## 1) Overview
This repository implements a microservices-style e-commerce backend built with:

- Django + Django REST Framework (DRF)
- JWT authentication (inside `customer-service`)
- Separate data stores per domain:
  - `staff-service`: MySQL (Inventory)
  - `customer-service`: MySQL (Users/Cart)
  - `laptop-service`: PostgreSQL (Laptop catalog)
  - `mobile-service`: PostgreSQL (Mobile catalog)
  - `recommend-service`: MongoDB (Reviews) + Redis (Recommendation cache)
- API Gateway: Nginx reverse proxy (single entry point)

Gateway base URL (local): `http://localhost:8080`

## 2) Services & ports
When running with Docker Compose:

- API Gateway: `http://localhost:8080`
- `staff-service`: internal `http://staff-service:8000` (not exposed directly)
- `customer-service`: internal `http://customer-service:8000` (not exposed directly)
- `laptop-service`: internal `http://laptop-service:8000` (not exposed directly)
- `mobile-service`: internal `http://mobile-service:8000` (not exposed directly)
- `recommend-service`: internal `http://recommend-service:8000` (not exposed directly)

Database ports (exposed for convenience):

- MySQL staff: `localhost:3307`
- MySQL customer: `localhost:3308`
- Postgres laptop: `localhost:5433`
- Postgres mobile: `localhost:5434`
- MongoDB reviews: `localhost:27017`
- Redis: `localhost:6379`

## 3) Prerequisites (Ubuntu / Debian)
Install Docker + Docker Compose:

```bash
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-plugin
sudo systemctl enable --now docker
```

Install Git (for pushing to GitHub):

```bash
sudo apt-get install -y git
```

Optional but recommended:

```bash
sudo usermod -aG docker "$USER"
# Log out/in if needed
```

## 4) Local setup & run (Docker Compose)

### 4.1 Configure environment
Copy the example env file:

```bash
cd /home/anhnt9/exam01
cp -n .env.example .env || true
```

> Note: Compose already has default values if `.env` is missing, but using `.env` makes it explicit.

### 4.2 Start all services
Run:

```bash
cd /home/anhnt9/exam01
docker compose up -d --build
```

Check status:

```bash
docker compose ps
docker compose logs --tail=50
```

### 4.3 Smoke test
Gateway health:

```bash
curl -s http://localhost:8080/health
```

Expected:

```text
ok
```

## 5) API quick examples (via Gateway)

### 5.1 Inventory (Staff / MySQL)
Set inventory quantity (absolute value):

```bash
curl -s -X POST 'http://localhost:8080/api/staff/inventory/set/' \
  -H 'Content-Type: application/json' \
  -d '{"product_type":"laptop","product_id":1,"quantity":10}'
```

Get inventory:

```bash
curl -s 'http://localhost:8080/api/staff/inventory/?product_type=laptop&product_id=1'
```

### 5.2 Laptop catalog (Postgres)
Search:

```bash
curl -s 'http://localhost:8080/api/catalog/laptops/search/?q=&limit=5'
```

Detail:

```bash
curl -s 'http://localhost:8080/api/catalog/laptops/1/'
```

### 5.3 Mobile catalog (Postgres)
Search:

```bash
curl -s 'http://localhost:8080/api/catalog/mobiles/search/?q=&limit=5'
```

### 5.4 Reviews (MongoDB)
Get reviews summary:

```bash
curl -s 'http://localhost:8080/api/reviews/?product_type=laptop&product_id=1'
```

Add a review:

```bash
curl -s -X POST 'http://localhost:8080/api/reviews/' \
  -H 'Content-Type: application/json' \
  -d '{"product_type":"laptop","product_id":1,"user_id":1,"rating":5,"comment":"great"}'
```

### 5.5 Customer (JWT + Cart + Inventory check + Recommendations)
Register:

```bash
curl -s -X POST 'http://localhost:8080/api/auth/register/' \
  -H 'Content-Type: application/json' \
  -d '{"email":"u1@example.com","password":"pass1234","first_name":"U","last_name":"One"}'
```

Login (get JWT access token):

```bash
TOKEN="$(curl -s -X POST 'http://localhost:8080/api/auth/login/' \
  -H 'Content-Type: application/json' \
  -d '{"email":"u1@example.com","password":"pass1234"}' | python3 -c "import sys, json; print(json.load(sys.stdin)['access'])")"
echo "$TOKEN"
```

Add to cart:

```bash
curl -s -X POST 'http://localhost:8080/api/cart/items/' \
  -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"product_type":"laptop","product_id":1,"qty":2}'
```

## 6) How database connection works (and how to view data)

### 6.1 Mapping: service -> database

1. `staff-service` (inventory)
   - Django DB config file: `services/staff_service/staff_service/settings.py`
   - Uses MySQL:
     - `MYSQL_HOST=mysql-staff`
     - `MYSQL_DB=staff_db`
     - `MYSQL_USER=staff_user`
     - `MYSQL_PASSWORD=staff_pass`

2. `customer-service` (auth + cart)
   - Django DB config file: `services/customer_service/customer_service/settings.py`
   - Uses MySQL:
     - `MYSQL_HOST=mysql-customer`
     - `MYSQL_DB=customer_db`
     - `MYSQL_USER=customer_user`
     - `MYSQL_PASSWORD=customer_pass`

3. `laptop-service` (catalog)
   - Django DB config file: `services/laptop_service/laptop_service/settings.py`
   - Uses PostgreSQL:
     - `POSTGRES_HOST=postgres-laptop`
     - `POSTGRES_DB=laptop_db`

4. `mobile-service` (catalog)
   - Django DB config file: `services/mobile_service/mobile_service/settings.py`
   - Uses PostgreSQL:
     - `POSTGRES_HOST=postgres-mobile`
     - `POSTGRES_DB=mobile_db`

5. `recommend-service` (reviews + recommendation cache)
   - In code it connects directly to:
     - MongoDB: `MONGO_HOST`, `MONGO_PORT`, `MONGO_DB`
     - Redis: `REDIS_HOST`, `REDIS_PORT`
   - Django `recommend_service` DB is sqlite-only for core Django components.

Environment variables are wired by `docker-compose.yml` and passed to each container.

### 6.2 View MySQL data (staff + customer)

#### 6.2.1 staff-service DB: `staff_db`
Open a MySQL shell inside the container:

```bash
docker compose exec -T mysql-staff \
  mysql -u"staff_user" -p"staff_pass" -D"staff_db"
```

Then run:

```sql
SHOW TABLES;
SELECT * FROM staff_inventory ORDER BY updated_at DESC LIMIT 20;
```

If you prefer non-interactive:

```bash
docker compose exec -T mysql-staff \
  mysql -u"staff_user" -p"staff_pass" -D"staff_db" \
  -e "SHOW TABLES; SELECT * FROM staff_inventory ORDER BY updated_at DESC LIMIT 20;"
```

#### 6.2.2 customer-service DB: `customer_db`
```bash
docker compose exec -T mysql-customer \
  mysql -u"customer_user" -p"customer_pass" -D"customer_db" \
  -e "SHOW TABLES;"
```

Cart tables are expected to be:
- `customer_cart`
- `customer_cart_items`

To inspect:

```bash
docker compose exec -T mysql-customer \
  mysql -u"customer_user" -p"customer_pass" -D"customer_db" \
  -e "SELECT * FROM customer_cart_items ORDER BY updated_at DESC LIMIT 50;"
```

### 6.3 View PostgreSQL data (laptop + mobile catalog)

#### 6.3.1 laptop catalog DB: `laptop_db`
List tables:

```bash
docker compose exec -T postgres-laptop \
  psql -U"laptop_user" -d"laptop_db" -c "\dt"
```

Query:

```bash
docker compose exec -T postgres-laptop \
  psql -U"laptop_user" -d"laptop_db" -c "SELECT * FROM laptop_catalog ORDER BY created_at DESC LIMIT 20;"
```

If you want to seed sample data:

```bash
docker compose exec -T postgres-laptop \
  psql -U"laptop_user" -d"laptop_db" -c \
"INSERT INTO laptop_catalog(name, brand, price, specs, created_at)
 VALUES ('ROG Zephyrus', 'ASUS', 1999.99, '{\"cpu\":\"i7\" ,\"ram\":\"16GB\"}'::jsonb, NOW());"
```

#### 6.3.2 mobile catalog DB: `mobile_db`
List tables:

```bash
docker compose exec -T postgres-mobile \
  psql -U"mobile_user" -d"mobile_db" -c "\dt"
```

Query:

```bash
docker compose exec -T postgres-mobile \
  psql -U"mobile_user" -d"mobile_db" -c "SELECT * FROM mobile_catalog ORDER BY created_at DESC LIMIT 20;"
```

Seed sample:

```bash
docker compose exec -T postgres-mobile \
  psql -U"mobile_user" -d"mobile_db" -c \
"INSERT INTO mobile_catalog(name, brand, price, specs, created_at)
 VALUES ('Pixel 9', 'Google', 799.99, '{\"screen\":\"6.3\" ,\"battery\":\"5000mAh\"}'::jsonb, NOW());"
```

### 6.4 View MongoDB reviews

Mongo has no auth in this compose setup, so you can connect directly:

List collections:

```bash
docker compose exec -T mongo-reviews \
  mongosh --quiet --eval "db.getCollectionNames()"
```

Inspect reviews:

```bash
docker compose exec -T mongo-reviews \
  mongosh --quiet --eval "db.reviews.find({}).sort({created_at:-1}).limit(20).pretty()"
```

Aggregation summary (avg rating + count):

```bash
docker compose exec -T mongo-reviews \
  mongosh --quiet --eval \
"db.reviews.aggregate([
  {$match:{product_type:'laptop', product_id:1}},
  {$group:{_id:null, avg_rating:{$avg:'$rating'}, count:{$sum:1}}}
]).toArray().forEach(print);"
```

### 6.5 View Redis recommendation cache
Ping:

```bash
docker compose exec -T redis redis-cli ping
```

Check keys:

```bash
docker compose exec -T redis redis-cli keys "reco:*"
```

Get recommendation for a user id (example `1`):

```bash
docker compose exec -T redis redis-cli get "reco:1"
```

### 6.6 (Optional) Connect directly from the host machine
If you have database client tools installed locally, you can connect using the exposed ports from `docker-compose.yml`.

#### MySQL staff (host)
```bash
mysql -h 127.0.0.1 -P 3307 -u"staff_user" -p"staff_pass" -D"staff_db" \
  -e "SHOW TABLES; SELECT * FROM staff_inventory ORDER BY updated_at DESC LIMIT 20;"
```

#### MySQL customer (host)
```bash
mysql -h 127.0.0.1 -P 3308 -u"customer_user" -p"customer_pass" -D"customer_db" \
  -e "SHOW TABLES; SELECT * FROM customer_cart_items ORDER BY updated_at DESC LIMIT 50;"
```

#### PostgreSQL laptop catalog (host)
```bash
psql -h 127.0.0.1 -p 5433 -U"laptop_user" -d"laptop_db" \
  -c "\dt"
psql -h 127.0.0.1 -p 5433 -U"laptop_user" -d"laptop_db" \
  -c "SELECT * FROM laptop_catalog ORDER BY created_at DESC LIMIT 20;"
```

#### PostgreSQL mobile catalog (host)
```bash
psql -h 127.0.0.1 -p 5434 -U"mobile_user" -d"mobile_db" \
  -c "SELECT * FROM mobile_catalog ORDER BY created_at DESC LIMIT 20;"
```

#### Redis (host)
```bash
redis-cli -h 127.0.0.1 -p 6379 ping
redis-cli -h 127.0.0.1 -p 6379 keys "reco:*"
redis-cli -h 127.0.0.1 -p 6379 get "reco:1"
```

MongoDB reviews can also be inspected from host, but the compose setup usually works easiest via `docker compose exec ... mongosh ...` (see section 6.4).

## 7) Push to GitHub (step-by-step)

### 7.1 Create `.gitignore`
You should already have `.gitignore` committed (recommended). If not, create it (see repository root).

### 7.2 Initialize git (if repo is not a git repo yet)
Run:

```bash
cd /home/anhnt9/exam01
git init
git branch -M main
```

### 7.3 Add remote
Replace `YOUR_GITHUB_REPO_URL`:

```bash
git remote add origin YOUR_GITHUB_REPO_URL
```

### 7.4 Commit & push
Before committing:

- Do **not** commit `.env` (secrets)
- Do **not** commit `venv/`

Commands:

```bash
cd /home/anhnt9/exam01
git add .
git commit -m "feat: e-commerce microservices with multi-database backend"
git push -u origin main
```

If you use HTTPS token auth and `git push` asks for credentials, paste your GitHub token.

## 8) Useful debug commands
Logs for one service:

```bash
docker compose logs -f --tail=200 customer-service
```

Shell inside a running service (example):

```bash
docker compose exec -it customer-service sh
```

## 9) What to do next
- Add seed data via admin or dedicated “admin endpoints”
- Add production configuration (secrets, TLS, gunicorn settings)
- Add CI (lint + test + docker build)

