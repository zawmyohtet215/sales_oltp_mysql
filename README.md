# Sales OLTP MySQL

## 1. Overview

A containerized Python data generator that populates a retail MySQL OLTP database with synthetic master and transactional sales data.

The application is designed to run locally or as an **AWS Lambda function**, packaged using Docker and deployed through Amazon Elastic Container Registry (ECR).

It simulates realistic daily retail operations, incremental data updates, and **Slowly Changing Dimension (SCD)** / **Change Data Capture (CDC)** scenarios for data engineering and analytics projects.

## 2. Repository Structure

```text
sales_oltp_mysql/
│
├── Dockerfile
├── generate_daily_sales.py
├── requirements.txt
├── push_docker_image.txt
├── .gitignore
└── .env
```

| File | Description |
|---|---|
| `Dockerfile` | Builds the AWS Lambda container image using `public.ecr.aws/lambda/python:3.12`. |
| `generate_daily_sales.py` | Main Python application and AWS Lambda handler (`lambda_handler`). |
| `requirements.txt` | Python dependencies. |
| `push_docker_image.txt` | PowerShell commands for Docker image authentication, building, and pushing to Amazon ECR. |
| `.gitignore` | Excludes local environment and generated files. |
| `.env` | Stores local database configuration. |

## 3. Data Generation Workflow

When executed, `run_daily_job()` performs the following operations within a single database transaction. If an error occurs, the transaction is rolled back.

### Step 1: Seed Initial Master Data

**Function:** `seed_initial_master_data()`

Inserts baseline records if the corresponding tables are empty.

| Entity | Initial Records |
|---|---:|
| Categories | 5 |
| Stores | 5 |
| Products | 100 |
| Customers | 200 |

**Categories:**
- Electronics
- Groceries
- Apparel
- Home & Kitchen
- Health & Beauty

**Stores:**
- Yangon
- Mandalay
- Naypyidaw
- Taunggyi
- Mawlamyine

Customers are assigned randomized loyalty tiers:
`Bronze`, `Silver`, `Gold`, and `Platinum`.

### Step 2: Add New Customers

**Function:** `add_new_customers()`

Generates and inserts **5–15 new synthetic customers** per execution to simulate incremental customer acquisition.

### Step 3: Simulate Master Data Updates

**Function:** `simulate_master_data_updates()`

Randomly adjusts the `unit_price` of 3 existing products.

This simulates changes in product master data and provides scenarios for practicing SCD and CDC implementation.

### Step 4: Simulate Order Status Updates

**Function:** `simulate_previous_order_updates()`

Updates up to 15 existing `PENDING` orders:

- `COMPLETED`: 85% probability
- `CANCELLED`: 15% probability

This simulates changes in transactional data over time.

### Step 5: Generate Daily Sales

**Function:** `generate_daily_sales()`

Generates **500–1,000 order item records** per execution, grouped into customer orders.

| Attribute | Generation Logic |
|---|---|
| Order Items | 500–1,000 records |
| Products per Order | 1–5 products |
| Order Timestamps | Randomized realistic timestamps |
| Payment Methods | CASH, CREDIT_CARD, MOBILE_WALLET, BANK_TRANSFER |
| Quantities | Randomized |
| Discounts | Randomized |
| Total Amount | Calculated based on order items |

The generated records simulate daily retail sales activities and provide continuously changing transactional data.

## 4. Prerequisites

Make sure the following tools and services are available:

- Python 3.12+
- MySQL database
- Docker Desktop
- AWS CLI
- Amazon ECR access
- AWS credentials with appropriate permissions

### Required MySQL Tables

The MySQL database must contain the following tables:

- `categories`
- `stores`
- `products`
- `customers`
- `orders`
- `order_items`

## 5. Configuration

Create a `.env` file in the project root directory for local execution.

**Environment Variables:**

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=retail_oltp
```

> **Important:** Never commit your `.env` file or expose database credentials in your GitHub repository.

For AWS Lambda deployment, configure the equivalent environment variables in the Lambda function configuration.

## 6. Dependencies

The application uses the following Python libraries:

| Package | Purpose |
|---|---|
| `mysql-connector-python` | MySQL database connectivity |
| `faker` | Synthetic data generation |
| `python-dotenv` | Local environment variable management |

Install dependencies:

```bash
pip install -r requirements.txt
```

## 7. Execution

### Local Execution

Run the Python application:

```bash
python generate_daily_sales.py
```

### Docker Deployment

The application uses the AWS Lambda Python 
