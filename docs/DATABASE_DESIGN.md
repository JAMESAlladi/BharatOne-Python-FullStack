# BharatOne - Database Design

## 1. Introduction

BharatOne uses PostgreSQL as its primary
relational database management system.

The database is designed to support multiple
digital services through a modular, normalized
and maintainable architecture.

Django ORM will manage database interactions,
relationships and schema migrations.

This document describes the proposed database
schema. Tables have not yet been implemented.

---

## 2. Database Technology Stack

| Technology | Purpose |
|------------|---------|
| PostgreSQL | Primary relational database |
| Django ORM | Object-relational mapping |
| Psycopg | PostgreSQL database adapter |
| Redis | Caching and temporary data |
| Django Migrations | Schema version management |
| pgAdmin | Optional database administration |
| SQL | Database queries |

---

## 3. Database Objectives

- Maintain data consistency.
- Reduce unnecessary data duplication.
- Enforce referential integrity.
- Support efficient database queries.
- Protect sensitive user information.
- Support transactional operations.
- Enable modular application development.
- Support future horizontal application scaling.
- Maintain reliable backups.

---

## 4. Database Naming Conventions

- Use lowercase snake_case table names.
- Use descriptive column names.
- Use id as the primary key.
- Use descriptive foreign key names.
- Use created_at for creation timestamps.
- Use updated_at for modification timestamps.
- Use is_active for applicable active records.
- Use UTC-aware timestamps.
- Use Decimal fields for monetary values.

---

## 5. Database Modules

| Module | Proposed Tables |
|--------|-----------------|
| Authentication | 3 |
| E-commerce | 8 |
| Food Delivery | 5 |
| Grocery | 3 |
| Job Portal | 4 |
| Digital Wallet | 2 |
| Hotel Booking | 3 |
| Healthcare | 3 |
| Notifications | 1 |
| Customer Support | 2 |
| Artificial Intelligence | 2 |
| Audit Logging | 1 |
| Total | 37 |

These are proposed business tables.
Django may create additional framework tables.

---

## 6. Authentication Module

### 6.1 Users Table

Table: users

| Column | Data Type | Constraint |
|--------|-----------|------------|
| id | BIGINT | Primary Key |
| username | VARCHAR(150) | Unique |
| email | VARCHAR(254) | Unique |
| password | VARCHAR(128) | Hashed |
| first_name | VARCHAR(150) | |
| last_name | VARCHAR(150) | |
| is_active | BOOLEAN | Default True |
| is_staff | BOOLEAN | Default False |
| is_superuser | BOOLEAN | Default False |
| last_login | TIMESTAMPTZ | Nullable |
| created_at | TIMESTAMPTZ | Required |
| updated_at | TIMESTAMPTZ | Required |

Passwords will be managed using Django's
built-in password hashing system.

A custom Django user model should be configured
before running the initial database migrations.

### 6.2 User Profiles

Table: user_profiles

| Column | Data Type | Constraint |
|--------|-----------|------------|
| id | BIGINT | Primary Key |
| user_id | BIGINT | Unique Foreign Key |
| phone_number | VARCHAR(20) | Optional |
| profile_image | VARCHAR(500) | Optional |
| bio | TEXT | Optional |
| created_at | TIMESTAMPTZ | Required |
| updated_at | TIMESTAMPTZ | Required |

### 6.3 User Addresses

Table: user_addresses

| Column | Data Type |
|--------|-----------|
| id | BIGINT |
| user_id | BIGINT |
| address_line_1 | VARCHAR(255) |
| address_line_2 | VARCHAR(255) |
| city | VARCHAR(100) |
| state | VARCHAR(100) |
| postal_code | VARCHAR(20) |
| country | VARCHAR(100) |
| is_default | BOOLEAN |
| created_at | TIMESTAMPTZ |

---

## 7. E-commerce Module

### 7.1 Categories

Table: categories

- id: BIGINT, Primary Key
- name: VARCHAR(150)
- slug: VARCHAR(180), Unique
- description: TEXT
- parent_id: BIGINT, Nullable Foreign Key
- is_active: BOOLEAN
- created_at: TIMESTAMPTZ

### 7.2 Products

Table: products

- id: BIGINT, Primary Key
- category_id: BIGINT, Foreign Key
- name: VARCHAR(255)
- slug: VARCHAR(280), Unique
- description: TEXT
- sku: VARCHAR(100), Unique
- price: DECIMAL(12,2)
- stock_quantity: INTEGER
- is_active: BOOLEAN
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### 7.3 Product Images

Table: product_images

- id: BIGINT, Primary Key
- product_id: BIGINT, Foreign Key
- image_url: VARCHAR(500)
- alt_text: VARCHAR(255)
- is_primary: BOOLEAN
- created_at: TIMESTAMPTZ

### 7.4 Shopping Carts

Table: carts

- id: BIGINT, Primary Key
- user_id: BIGINT, Unique Foreign Key
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### 7.5 Cart Items

Table: cart_items

- id: BIGINT, Primary Key
- cart_id: BIGINT, Foreign Key
- product_id: BIGINT, Foreign Key
- quantity: INTEGER
- created_at: TIMESTAMPTZ

Unique constraint:

(cart_id, product_id)

### 7.6 Orders

Table: orders

- id: BIGINT, Primary Key
- user_id: BIGINT, Foreign Key
- order_number: VARCHAR(50), Unique
- subtotal: DECIMAL(12,2)
- delivery_fee: DECIMAL(12,2)
- total_amount: DECIMAL(12,2)
- currency: CHAR(3)
- order_status: VARCHAR(30)
- payment_status: VARCHAR(30)
- shipping_address: JSONB
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

Order statuses:

- pending
- confirmed
- processing
- shipped
- delivered
- cancelled

### 7.7 Order Items

Table: order_items

- id: BIGINT, Primary Key
- order_id: BIGINT, Foreign Key
- product_id: BIGINT, Foreign Key
- product_name: VARCHAR(255)
- quantity: INTEGER
- unit_price: DECIMAL(12,2)
- total_price: DECIMAL(12,2)

Product names and prices are stored as historical
snapshots to preserve order information.

### 7.8 Product Reviews

Table: product_reviews

- id: BIGINT, Primary Key
- user_id: BIGINT, Foreign Key
- product_id: BIGINT, Foreign Key
- rating: SMALLINT
- comment: TEXT
- is_approved: BOOLEAN
- created_at: TIMESTAMPTZ

Rating must be between 1 and 5.

---

## 8. Food Delivery Module

### 8.1 Restaurants

Table: restaurants

- id
- name
- description
- address
- city
- cuisine_type
- opening_time
- closing_time
- is_active
- created_at

### 8.2 Menu Categories

Table: menu_categories

- id
- restaurant_id
- name
- description
- is_active

### 8.3 Food Items

Table: food_items

- id
- menu_category_id
- name
- description
- price
- image_url
- is_vegetarian
- is_available
- created_at

### 8.4 Food Orders

Table: food_orders

- id
- user_id
- restaurant_id
- order_number
- total_amount
- delivery_address
- order_status
- payment_status
- created_at

### 8.5 Food Order Items

Table: food_order_items

- id
- food_order_id
- food_item_id
- item_name
- quantity
- unit_price
- total_price

---

## 9. Grocery Module

### 9.1 Grocery Products

Table: grocery_products

- id
- name
- category
- description
- price
- stock_quantity
- unit
- expiry_date
- is_available
- created_at

### 9.2 Grocery Orders

Table: grocery_orders

- id
- user_id
- order_number
- total_amount
- delivery_address
- order_status
- payment_status
- created_at

### 9.3 Grocery Order Items

Table: grocery_order_items

- id
- grocery_order_id
- grocery_product_id
- product_name
- quantity
- unit_price
- total_price

---

## 10. Job Portal Module

### 10.1 Companies

Table: companies

- id
- name
- description
- website
- industry
- location
- logo_url
- is_verified
- created_at

### 10.2 Jobs

Table: jobs

- id
- company_id
- title
- description
- required_skills
- experience_level
- employment_type
- location
- salary_min
- salary_max
- application_deadline
- is_active
- created_at

### 10.3 Candidate Profiles

Table: candidate_profiles

- id
- user_id
- professional_title
- skills
- education
- experience
- resume_url
- portfolio_url
- created_at
- updated_at

### 10.4 Job Applications

Table: job_applications

- id
- job_id
- candidate_id
- cover_letter
- application_status
- applied_at
- updated_at

Unique constraint:

(job_id, candidate_id)

Application statuses:

- submitted
- under_review
- shortlisted
- interview
- selected
- rejected
- withdrawn

---

## 11. Digital Wallet Module

The wallet module is a simulation for
educational and demonstration purposes.

It does not hold or transfer real money.

### 11.1 Wallets

Table: wallets

- id: BIGINT, Primary Key
- user_id: BIGINT, Unique Foreign Key
- balance: DECIMAL(14,2)
- currency: CHAR(3)
- is_active: BOOLEAN
- created_at: TIMESTAMPTZ
- updated_at: TIMESTAMPTZ

### 11.2 Transactions

Table: transactions

- id: BIGINT, Primary Key
- wallet_id: BIGINT, Foreign Key
- transaction_reference: VARCHAR(100), Unique
- transaction_type: VARCHAR(20)
- amount: DECIMAL(14,2)
- transaction_status: VARCHAR(20)
- description: TEXT
- created_at: TIMESTAMPTZ

Transaction types:

- credit
- debit
- refund

Transaction statuses:

- pending
- completed
- failed
- reversed

Completed transaction records should not be
silently edited or deleted.

Wallet balance updates must use atomic database
transactions and appropriate row locking.

---

## 12. Hotel Booking Module

### 12.1 Hotels

Table: hotels

- id
- name
- description
- address
- city
- state
- country
- star_rating
- image_url
- is_active
- created_at

### 12.2 Rooms

Table: rooms

- id
- hotel_id
- room_number
- room_type
- capacity
- price_per_night
- description
- is_active

Unique constraint:

(hotel_id, room_number)

### 12.3 Hotel Bookings

Table: hotel_bookings

- id
- user_id
- room_id
- booking_reference
- check_in_date
- check_out_date
- number_of_guests
- total_amount
- booking_status
- payment_status
- created_at

Check-out date must be after check-in date.

Confirmed bookings must not overlap for
the same room.

---

## 13. Healthcare Module

The healthcare module is an educational
appointment scheduling simulation.

### 13.1 Hospitals

Table: hospitals

- id
- name
- address
- city
- contact_number
- website
- is_active

### 13.2 Doctors

Table: doctors

- id
- hospital_id
- name
- specialization
- experience_years
- consultation_fee
- is_available

### 13.3 Appointments

Table: appointments

- id
- user_id
- doctor_id
- appointment_start
- appointment_end
- appointment_status
- created_at

Overlapping confirmed appointments for the
same doctor must be prevented.

Real patient medical records will not be
stored in the initial portfolio implementation.

---

## 14. Notifications Module

Table: notifications

- id
- user_id
- title
- message
- notification_type
- is_read
- created_at
- read_at

Notification types:

- system
- order
- booking
- job
- support
- security

---

## 15. Customer Support Module

### 15.1 Support Tickets

Table: support_tickets

- id
- user_id
- ticket_number
- subject
- description
- priority
- status
- created_at
- updated_at

Ticket statuses:

- open
- in_progress
- resolved
- closed

### 15.2 Ticket Messages

Table: ticket_messages

- id
- ticket_id
- sender_id
- message
- created_at

---

## 16. Artificial Intelligence Module

### 16.1 AI Conversations

Table: ai_conversations

- id
- user_id
- title
- created_at
- updated_at

### 16.2 AI Messages

Table: ai_messages

- id
- conversation_id
- role
- content
- model_name
- token_count
- created_at

Message roles:

- user
- assistant
- system

Sensitive information should be minimized.

AI conversations must have appropriate
access controls and retention policies.

---

## 17. Audit Logging Module

Table: audit_logs

- id
- user_id
- action
- resource_type
- resource_id
- request_id
- metadata
- created_at

Audit records must not contain passwords,
access tokens, private API keys or unnecessary
personal information.

Access to audit logs must be restricted.

---

## 18. Entity Relationship Diagram

```mermaid
erDiagram

    USERS ||--o| USER_PROFILES : has
    USERS ||--o{ USER_ADDRESSES : owns

    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--o{ PRODUCT_IMAGES : has

    USERS ||--o| CARTS : owns
    CARTS ||--o{ CART_ITEMS : contains
    PRODUCTS ||--o{ CART_ITEMS : references

    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : references

    USERS ||--o{ PRODUCT_REVIEWS : writes
    PRODUCTS ||--o{ PRODUCT_REVIEWS : receives

    RESTAURANTS ||--o{ MENU_CATEGORIES : has
    MENU_CATEGORIES ||--o{ FOOD_ITEMS : contains
    USERS ||--o{ FOOD_ORDERS : places
    RESTAURANTS ||--o{ FOOD_ORDERS : receives
    FOOD_ORDERS ||--|{ FOOD_ORDER_ITEMS : contains
    FOOD_ITEMS ||--o{ FOOD_ORDER_ITEMS : references

    USERS ||--o{ GROCERY_ORDERS : places
    GROCERY_ORDERS ||--|{ GROCERY_ORDER_ITEMS : contains
    GROCERY_PRODUCTS ||--o{ GROCERY_ORDER_ITEMS : references

    COMPANIES ||--o{ JOBS : publishes
    USERS ||--o| CANDIDATE_PROFILES : has
    CANDIDATE_PROFILES ||--o{ JOB_APPLICATIONS : submits
    JOBS ||--o{ JOB_APPLICATIONS : receives

    USERS ||--o| WALLETS : owns
    WALLETS ||--o{ TRANSACTIONS : records

    HOTELS ||--o{ ROOMS : contains
    ROOMS ||--o{ HOTEL_BOOKINGS : receives
    USERS ||--o{ HOTEL_BOOKINGS : creates

    HOSPITALS ||--o{ DOCTORS : employs
    DOCTORS ||--o{ APPOINTMENTS : receives
    USERS ||--o{ APPOINTMENTS : schedules

    USERS ||--o{ NOTIFICATIONS : receives

    USERS ||--o{ SUPPORT_TICKETS : creates
    SUPPORT_TICKETS ||--o{ TICKET_MESSAGES : contains
    USERS ||--o{ TICKET_MESSAGES : sends

    USERS ||--o{ AI_CONVERSATIONS : starts
    AI_CONVERSATIONS ||--o{ AI_MESSAGES : contains

    USERS o|--o{ AUDIT_LOGS : generates
```

---

## 19. Database Normalization

The database will primarily follow Third
Normal Form (3NF).

### First Normal Form - 1NF

- Store atomic values.
- Avoid repeating column groups.
- Use primary keys.

### Second Normal Form - 2NF

- Follow First Normal Form.
- Ensure non-key attributes depend on
  the complete candidate key.

### Third Normal Form - 3NF

- Follow Second Normal Form.
- Avoid unnecessary transitive dependencies.
- Separate related business entities.

Historical order snapshots are intentional
denormalization for transaction integrity.

---

## 20. Database Indexing Strategy

Proposed indexes:

| Table | Indexed Columns |
|-------|-----------------|
| users | email, username |
| products | category_id, is_active |
| products | sku |
| orders | user_id, created_at |
| orders | order_status, created_at |
| jobs | company_id, is_active |
| jobs | location, created_at |
| job_applications | job_id, candidate_id |
| transactions | wallet_id, created_at |
| hotel_bookings | room_id, check_in_date |
| appointments | doctor_id, appointment_start |
| notifications | user_id, is_read |
| support_tickets | status, created_at |
| ai_messages | conversation_id, created_at |
| audit_logs | resource_type, resource_id |

Primary keys and unique constraints already
create supporting PostgreSQL indexes.

Additional indexes will be evaluated using
actual query patterns and EXPLAIN ANALYZE.

---

## 21. Data Integrity Constraints

### Primary Keys

Every business table must have a unique
primary key.

### Foreign Keys

Foreign keys maintain relationships between
related database entities.

### Unique Constraints

- Unique usernames
- Unique email addresses
- Unique product SKUs
- Unique order numbers
- Unique transaction references
- Unique booking references

### Check Constraints

- Product prices must be non-negative.
- Stock quantities must be non-negative.
- Order quantities must be positive.
- Transaction amounts must be positive.
- Ratings must be between 1 and 5.
- Wallet balances must be non-negative.
- Check-out dates must follow check-in dates.
- Appointment end times must follow start times.

### Deletion Policies

- Protect historical financial records.
- Restrict deletion of referenced products.
- Use cascading deletion for appropriate
  dependent records.
- Use account deactivation or controlled
  anonymization where appropriate.

---

## 22. Transaction Management

Django transaction.atomic() will be used for
operations that require atomicity.

Examples:

- Order creation
- Inventory updates
- Wallet simulation transactions
- Hotel reservations
- Appointment scheduling

PostgreSQL row locks and database constraints
will help prevent concurrent update conflicts.

Transaction retries and idempotency controls
will be implemented where required.

---

## 23. Database Security

- Use Django password hashing.
- Use parameterized database queries.
- Restrict database network access.
- Use least-privilege database accounts.
- Store credentials in environment variables.
- Enable encrypted connections in production.
- Restrict access to sensitive information.
- Implement appropriate retention policies.
- Maintain protected database backups.
- Never commit database credentials.

---

## 24. Backup and Recovery Strategy

Planned backup operations:

- Automated database backups
- Encrypted backup storage
- Backup retention policies
- Restore verification
- Disaster recovery testing

Backup frequency and recovery objectives
will be defined before production deployment.

---

## 25. Database Migration Strategy

Django migrations will manage schema changes.

Development commands:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py showmigrations
```

Migration files must be committed to GitHub.

Production migrations must be reviewed,
tested and backed up before execution.

---

## 26. Database Development Roadmap

- [x] Initial conceptual database design
- [ ] Configure PostgreSQL database
- [ ] Create custom Django user model
- [ ] Create authentication models
- [ ] Generate initial migrations
- [ ] Implement e-commerce models
- [ ] Implement food delivery models
- [ ] Implement grocery models
- [ ] Implement job portal models
- [ ] Implement wallet simulation models
- [ ] Implement hotel booking models
- [ ] Implement healthcare models
- [ ] Implement notification models
- [ ] Implement customer support models
- [ ] Implement AI conversation models
- [ ] Implement audit logging
- [ ] Add database constraints
- [ ] Add and evaluate indexes
- [ ] Write database tests
- [ ] Configure backup and recovery

---

## 27. Developer

James Alladi

Python Full-Stack Development
and Artificial Intelligence Project.

GitHub:
https://github.com/JAMESAlladi

Repository:
https://github.com/JAMESAlladi/BharatOne-Python-FullStack

---

## 28. License

MIT License.

---

BharatOne - One India. One Platform.
