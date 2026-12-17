```markdown
# sales_oltp_mysql

## 1. Overview
A containerized Python data generator that populates a retail MySQL OLTP database with synthetic master and transactional sales data. It is designed to run locally or as an AWS Lambda function (packaged via Docker and Amazon ECR) to simulate realistic daily retail activity, incremental updates, and Slowly Changing Dimension (SCD) / Change Data Capture (CDC) scenarios.

## 2. Repository Structure
* `Dockerfile` — Builds the AWS Lambda container image using `public.ecr.aws/lambda/python:3.12`.
* `generate_daily_sales.py` — Main Python script and AWS Lambda handler (`lambda_handler`) for seeding master data, simulating updates, and generating daily orders and order items.
* `requirements.txt` — Python dependencies (`mysql-connector-python`, `faker`, `python-dotenv`).
* `push_docker_image.txt` — PowerShell commands to authenticate, build, and push the Docker image to Amazon ECR.
* `.gitignore` — Excludes local environment and generated files (`.env`, `.venv`, `__pycache__`).

## 3. Data Generation Workflow
When executed, `run_daily_job()` performs the following steps inside a single database transaction (rolling back automatically on error):
1. **Seed Initial Master Data (`seed_initial_master_data`)** — Inserts baseline records if the tables are empty:
   * 5 categories (`Electronics`, `Groceries`, `Apparel`, `Home & Kitchen`, `Health & Beauty`)
   * 5 stores across Myanmar (`Yangon`, `Mandalay`, `Naypyidaw`, `Taunggyi`, `Mawlamyine`)
   * 100 products with randomized cost and unit prices
   * 200 initial customers across loyalty tiers (`Bronze`, `Silver`, `Gold`, `Platinum`)
2. **Add New Customers (`add_new_customers`)** — Inserts 5 to 15 new synthetic customers per run.
3. **Simulate Master Data Updates (`simulate_master_data_updates`)** — Randomly adjusts the `unit_price` of 3 existing products to simulate SCD/CDC changes.
4. **Simulate Order Status Updates (`simulate_previous_order_updates`)** — Transitions up to 15 `PENDING` orders to `COMPLETED` (85% probability) or `CANCELLED` (15% probability).
5. **Generate Daily Sales (`generate_daily_sales`)** — Creates between 500 and 1,000 `order_items` rows grouped into `orders` (1 to 5 products per order) with realistic timestamps, payment methods (`CASH`, `CREDIT_CARD`, `MOBILE_WALLET`, `BANK_TRANSFER`), quantities, discounts, and calculated `total_amount` values.

## 4. Prerequisites
* Python 3.12+ (for local execution)
* MySQL database with the expected OLTP schema (`categories`, `stores`, `products`, `customers`, `orders`, `order_items`)
* Docker Desktop
* AWS CLI configured with permissions to push to Amazon ECR

## 5. Configuration
Create a `.env` file in the project root (do not commit this file) or configure the equivalent environment variables in AWS Lambda:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=retail_oltp

```

* `DB_PASSWORD` is required; the script raises a `ValueError` if it is missing.

## 6. Local Execution

1. Create and activate a virtual environment:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1

```


2. Install dependencies:
```powershell
pip install -r requirements.txt

```


3. Run the generator:
```powershell
python generate_daily_sales.py

```



## 7. Deployment (Docker and Amazon ECR)

The included `push_docker_image.txt` script provides the PowerShell commands to build and push the image to ECR (`ap-southeast-1`, repository `sales-oltp-generator`):

```powershell
$REGION = "ap-southeast-1"
$ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text)$REPO_NAME = "sales-oltp-generator"
$ECR_URI = "$ACCOUNT_ID.dkr.ecr.$[REGION.amazonaws.com/$REPO_NAME](https://REGION.amazonaws.com/$REPO_NAME)"

# 1. ECR Login
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

# 2. Build (Docker Schema 2 format for AWS Lambda)
docker build --provenance=false --platform linux/amd64 -t "${ECR_URI}:latest" .

# 3. Push
docker push "${ECR_URI}:latest"

```

## 8. AWS Lambda Invocation

* **Handler:** `generate_daily_sales.lambda_handler`
* **Default Event:** Runs for the current date (`datetime.now()`).
* **Backfill Event:** Pass an ISO-formatted `target_date` in the JSON payload to generate sales for a specific date:
```json
{
  "target_date": "2026-12-17"
}

```



```[cite: 2, 3, 4, 5]

```
