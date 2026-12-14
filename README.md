<div align="center">

<img src=".github/readme/banner.svg" alt="Plant IT API: FastAPI on AWS Lambda with plant health scans from Amazon Bedrock" width="100%" />

<br />
<br />

<img src="https://img.shields.io/badge/Python-18181b?style=for-the-badge&logo=python&logoColor=fafafa" alt="Python" />
<img src="https://img.shields.io/badge/FastAPI-18181b?style=for-the-badge&logo=fastapi&logoColor=fafafa" alt="FastAPI" />
<img src="https://img.shields.io/badge/AWS%20Lambda-18181b?style=for-the-badge&logo=awslambda&logoColor=fafafa" alt="AWS Lambda" />
<img src="https://img.shields.io/badge/DynamoDB-18181b?style=for-the-badge&logo=amazondynamodb&logoColor=fafafa" alt="DynamoDB" />
<img src="https://img.shields.io/badge/Amazon%20S3-18181b?style=for-the-badge&logo=amazons3&logoColor=fafafa" alt="Amazon S3" />
<img src="https://img.shields.io/badge/Amazon%20Bedrock-18181b?style=for-the-badge" alt="Amazon Bedrock" />
<img src="https://img.shields.io/badge/Firebase%20Auth-18181b?style=for-the-badge&logo=firebase&logoColor=fafafa" alt="Firebase Auth" />

<br />
<br />

<a href="https://github.com/Iruobe/PlantIT_Android_Frontend"><b>The app</b></a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="https://www.iruobeakpatason.com/plant-it"><b>Privacy policy</b></a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="https://www.iruobeakpatason.com"><b>My portfolio</b></a>

</div>

<br />

## What this is

Plant IT is a plant care app I built and published on Google Play. You take a photo of a plant, and a few seconds later you get a health score, what looks wrong, and what to do about it. It also builds a care plan for each plant and tells you what needs doing today.

This repo is the backend behind it. It stores your plants and photos, keeps track of care tasks, and handles every conversation with the AI. It runs as a single FastAPI app on AWS Lambda, so there are no servers to look after and it costs next to nothing when nobody is using it.

The Android app lives in its own repo: [PlantIT_Android_Frontend](https://github.com/Iruobe/PlantIT_Android_Frontend).

<br />

## What it can do

<table>
  <tr>
    <td width="30%"><b>Health scans</b></td>
    <td>Send a plant photo and get back a score from 0 to 100, a health status, the issues it spotted and practical fixes, all from Claude on Amazon Bedrock.</td>
  </tr>
  <tr>
    <td><b>Care plans</b></td>
    <td>Generates tasks for each plant (watering, feeding, pruning, misting and so on), works out what is due today, and remembers what you have already done.</td>
  </tr>
  <tr>
    <td><b>Recommendations</b></td>
    <td>Suggests plants to grow based on your goals, location, space, sunlight and experience.</td>
  </tr>
  <tr>
    <td><b>Plant chat</b></td>
    <td>Lets you ask questions about your plants and keeps the conversation going until you clear it.</td>
  </tr>
  <tr>
    <td><b>Fair use limits</b></td>
    <td>The AI calls are the expensive part, so each user gets 10 scans, 10 care plans, 10 recommendation requests and 30 chat messages an hour. The counters live in DynamoDB and clean themselves up.</td>
  </tr>
</table>

<br />

## How it fits together

```mermaid
%%{init: {'theme':'neutral'}}%%
flowchart LR
    App["Plant IT app<br/>React Native"] -->|signs in| Auth["Firebase Auth"]
    App -->|HTTPS + ID token| GW["API Gateway<br/>HTTP API"]
    GW --> Fn["AWS Lambda<br/>FastAPI via Mangum"]
    Fn -->|checks the token| Auth
    Fn --> DB[("DynamoDB<br/>plants, care plans,<br/>completions, rate limits")]
    Fn --> AI["Amazon Bedrock<br/>Claude"]
    Fn -->|presigned upload URL| S3[("Amazon S3<br/>plant photos")]
    App -.->|uploads the photo| S3
```

Photos never pass through the API. The app asks for a presigned URL, uploads straight to S3, and then asks the API to scan the photo that is already there. That keeps Lambda fast and cheap.

<br />

## The API

Every route sits under `/api/v1` and needs a Firebase ID token in the `Authorization` header. Once it is running, FastAPI serves interactive docs at `/docs`.

<table>
  <tr><th align="left">Area</th><th align="left">Route</th><th align="left">What it does</th></tr>
  <tr><td>Plants</td><td><code>POST /plants</code></td><td>Add a plant</td></tr>
  <tr><td></td><td><code>GET /plants</code></td><td>List your plants</td></tr>
  <tr><td></td><td><code>GET /plants/{plant_id}</code></td><td>Get one plant</td></tr>
  <tr><td></td><td><code>DELETE /plants/{plant_id}</code></td><td>Remove a plant</td></tr>
  <tr><td></td><td><code>POST /plants/{plant_id}/upload-url</code></td><td>Get a presigned S3 upload URL</td></tr>
  <tr><td></td><td><code>POST /plants/{plant_id}/confirm-upload</code></td><td>Link the uploaded photo to the plant</td></tr>
  <tr><td>AI</td><td><code>POST /ai/scan</code></td><td>Run a health scan on a plant photo</td></tr>
  <tr><td></td><td><code>POST /ai/recommendations</code></td><td>Suggest plants to grow</td></tr>
  <tr><td></td><td><code>POST /ai/chat</code></td><td>Ask a question about your plants</td></tr>
  <tr><td></td><td><code>DELETE /ai/chat/{session_id}</code></td><td>Clear a chat</td></tr>
  <tr><td>Care plans</td><td><code>POST /care-plans/generate/{plant_id}</code></td><td>Build a care plan for a plant</td></tr>
  <tr><td></td><td><code>GET /care-plans/today</code></td><td>Everything due today</td></tr>
  <tr><td></td><td><code>GET /care-plans/plant/{plant_id}</code></td><td>One plant's care plan</td></tr>
  <tr><td></td><td><code>POST /care-plans/complete/{task_id}</code></td><td>Mark a task as done</td></tr>
  <tr><td></td><td><code>DELETE /care-plans/complete/{task_id}</code></td><td>Undo that</td></tr>
  <tr><td></td><td><code>GET /care-plans/history</code></td><td>What you have done so far</td></tr>
  <tr><td>Usage</td><td><code>GET /usage</code></td><td>How much of your hourly allowance is left</td></tr>
  <tr><td>Health</td><td><code>GET /health</code></td><td>Quick check that the API is up</td></tr>
</table>

<br />

## Testing and CI

Testing gets as much attention here as the features do.

* **123 tests** across unit and integration suites, with AWS mocked by moto so they run anywhere.
* **A 70% coverage gate.** GitHub Actions fails the build if coverage drops below it.
* **Black and Ruff** check formatting and lint on every push.
* **A nightly performance run** with Locust, which you can also start by hand with your own user count and duration.

<br />

## Running it yourself

<details>
<summary><b>Run it locally</b></summary>
<br />

You need Python 3.11 or newer, Docker, a Firebase project for sign in, and AWS credentials if you want real scans (Bedrock and S3).

```bash
git clone https://github.com/Iruobe/Plant-IT.git
cd Plant-IT

python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

docker compose up -d               # DynamoDB Local on port 8001
```

Create a `.env` file in the project root:

```env
ENVIRONMENT=development
AWS_REGION=eu-west-2
DYNAMODB_ENDPOINT_URL=http://localhost:8001
S3_BUCKET_NAME=your-bucket-name
```

For sign in, put your Firebase service account file in the project root as `firebase-service-account.json`, or pass the same JSON in a `FIREBASE_CREDENTIALS` environment variable. Then start the API:

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the endpoints.

</details>

<details>
<summary><b>Run the tests</b></summary>
<br />

```bash
pytest tests/unit
pytest tests/integration
```

</details>

<details>
<summary><b>Deploy to AWS</b></summary>
<br />

The whole stack (the Lambda function, the HTTP API and the four DynamoDB tables) is defined in `template.yaml` and deploys with AWS SAM:

```bash
sam build
sam deploy
```

`samconfig.toml` already points at the `plant-it-backend` stack in `eu-west-2`, and SAM shows you the change set before anything is applied.

</details>

<br />

## Project layout

```text
app/
  main.py              FastAPI app and router setup
  lambda_handler.py    Mangum handler that Lambda calls
  api/v1/              plants, ai, care_plans and usage routes
  services/            Bedrock calls for scans, chat and recommendations
  repositories/        DynamoDB and S3 access
  core/                config, Firebase auth, validation, rate limits
tests/
  unit/                fast tests with no outside services
  integration/         full API flows with AWS mocked
  performance/         API timing tests and the Locust load test
template.yaml          AWS SAM infrastructure
docker-compose.yml     DynamoDB Local for development
```

<br />

<div align="center">
<sub>Built by <a href="https://www.iruobeakpatason.com">Iruobe Akpatason</a>. If something breaks or you have an idea, open an issue and I'll take a look.</sub>
</div>
