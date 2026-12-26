# Personal DevOps Home Lab

[![CI Pipeline](https://github.com/jouleee/personal-devops-home-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jouleee/personal-devops-home-lab/actions/workflows/ci.yml)

A hands-on DevOps project demonstrating how an Inventory Management REST API can be developed, tested, containerized, and continuously deployed to a local Windows laptop. The project connects application development, database administration, CI/CD automation, and infrastructure troubleshooting in a single home lab.

**Project status:** Working end-to-end CI/CD pipeline, verified through an automated deployment of version `0.2.1`.

## Project Highlights

| Area | Implementation |
| --- | --- |
| Application | FastAPI REST API for creating and retrieving inventory items |
| Database | PostgreSQL 16 with SQLAlchemy ORM and persistent Docker storage |
| Automated testing | 8 isolated API tests using Pytest and SQLite in-memory fixtures |
| Containerization | Non-root Python container, Docker Compose networking, and health checks |
| Continuous integration | GitHub Actions tests the application, builds the image, and tests it again inside the container |
| Continuous deployment | Verified commits are promoted to `deploy-ready`, then automatically deployed to the laptop |
| Automation | PowerShell deployment script and Windows Task Scheduler with a five-minute polling interval |

## Architecture

```mermaid
flowchart TD
    Dev[Developer / VS Code] -->|Git push| Main[GitHub: main]
    Main --> Test[Automated testing]
    Test -->|Pass| Build[Docker build and container tests]
    Build -->|Pass| Promote[Promote verified commit]
    Promote --> Ready[GitHub: deploy-ready]

    subgraph Laptop[Windows Home Lab]
        Scheduler[Windows Task Scheduler] -->|Every 5 minutes| Script[PowerShell deployment script]
        Script -->|Build and deploy exact commit| API[FastAPI container :8000]
        API -->|Internal Docker network| DB[(PostgreSQL container :5432)]
        DB --> Volume[(Persistent Docker volume)]
        Script -->|Verify health and record SHA| State[Deployment state and logs]
    end

    Ready -->|Git fetch| Script
    Client[Browser / REST client] -->|localhost:8000| API
```

The CI pipeline runs on GitHub-hosted Linux runners. The CD script runs locally on Windows, pulls only promoted commits, and deploys them through Docker Desktop. No public inbound access to the laptop or remote server is required.

## Technology Stack

| Component | Technology |
| --- | --- |
| Language and framework | Python 3.13, FastAPI, Pydantic |
| Data layer | PostgreSQL 16, SQLAlchemy, Psycopg |
| Testing | Pytest, FastAPI TestClient, HTTPX, SQLite |
| Infrastructure | Docker Desktop, Docker Compose, WSL 2 |
| Version control and CI | Git, GitHub, GitHub Actions |
| Local deployment | PowerShell, Windows Task Scheduler |

## Getting Started

### Prerequisites

- Git
- Docker Desktop running Linux containers
- Python 3.13 (for local development and tests outside Docker)
- Windows PowerShell (for the optional local CD setup)

### 1. Clone and configure the project

```powershell
git clone https://github.com/jouleee/personal-devops-home-lab.git
cd personal-devops-home-lab
```

Create a `.env` file in the project root with your own local development password:

```dotenv
POSTGRES_PASSWORD=replace-with-your-local-password
```

The `.env` file is excluded from Git and the Docker build context. Do not commit real credentials.

### 2. Build, initialize, and start the services

```powershell
docker compose up -d db
docker compose build api
docker compose run --rm api python -m app.init_db
docker compose up -d --wait
docker compose ps
```

The initialization script creates the database tables using SQLAlchemy. The API and PostgreSQL services should both become healthy.

### 3. Access the API

- API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health endpoint: [http://localhost:8000/health](http://localhost:8000/health)
- OpenAPI specification: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)
- PostgreSQL host port: `127.0.0.1:5433`

Both published ports are bound to localhost. Inside the Compose network, the API connects to PostgreSQL using `db:5432`.

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | API information |
| `GET` | `/health` | API and database connection health |
| `GET` | `/items` | Retrieve all inventory items |
| `POST` | `/items` | Create a new inventory item |
| `GET` | `/items/{item_id}` | Retrieve a specific inventory item |

Example request using PowerShell:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/items" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"name":"Keyboard Mechanical","quantity":15}'

Invoke-RestMethod -Uri "http://localhost:8000/items"
```

The API validates item names and non-negative quantities. Invalid input returns HTTP `422`; a missing item returns `404`. The health endpoint returns `503` when the database is unavailable.

## Automated Testing

The test suite uses a fresh SQLite in-memory database for each test. FastAPI dependency overrides replace the application's development database session, so tests do not modify PostgreSQL data or require a running PostgreSQL server.

| Test coverage | Cases |
| --- | --- |
| Availability | Root and health endpoints |
| Inventory behavior | Empty inventory, item creation, and item retrieval |
| Validation | Invalid quantity and empty item name |
| Error handling | Item not found |

Run the tests inside the API container:

```powershell
docker compose exec api python -m pytest -v
```

Or run them locally using a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
```

Expected result: **8 passed**.

## CI/CD Pipeline

### Continuous Integration

The workflow is defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml). It runs on pushes to `main`, pull requests targeting `main`, and manual workflow dispatches.

| Job | Responsibility |
| --- | --- |
| `test` | Install dependencies and run all eight automated tests. |
| `build` | Build the Docker image and run the test suite inside it. Requires a successful `test` job. |
| `promote` | Advance `deploy-ready` to a verified commit after `build` succeeds. Runs only on pushes to `main`. |

The promotion job uses full Git history, checks commit ancestry, and prevents concurrent promotion jobs. This avoids overwriting the deployment branch with an older or divergent commit. Pull requests can be validated without granting them deployment access.

### Pull-Based Continuous Deployment

The Windows laptop checks the `deploy-ready` branch every five minutes. The local deployment script:

1. Fetches the promoted commit SHA.
2. Skips deployment if that SHA was already deployed successfully.
3. Checks out the exact commit in a dedicated deployment workspace.
4. Builds the API image and starts the Compose services.
5. Waits for container health checks and verifies `/health`.
6. Records the deployed SHA and logs the result.

The workflow deliberately avoids an inbound deployment connection, a self-hosted runner on a public repository, and a personal GitHub access token on the laptop. The `deploy-ready` branch is trusted as the promotion marker and should only be updated by the CI workflow.

<details>
<summary>Reproduce the local CD setup on Windows</summary>

For your own deployment, use a repository that you control and ensure its CI workflow successfully creates the `deploy-ready` branch. Run the commands below from the development repository after completing the Docker quick start.

Create a separate deployment workspace and copy your local environment file:

```powershell
$origin = git remote get-url origin
$deployRoot = "$HOME\Documents\devops-home-lab-deploy"

New-Item -ItemType Directory -Path $deployRoot -Force
git clone $origin "$deployRoot\repo"
Copy-Item -LiteralPath ".env" -Destination "$deployRoot\repo\.env"
```

Save the following as `deploy.ps1` in the deployment workspace (outside the cloned `repo` directory):

```powershell
$ErrorActionPreference = "Stop"
$projectName = "personal-devops-home-lab"
$deployRoot = "$HOME\Documents\devops-home-lab-deploy"
$repoPath = Join-Path $deployRoot "repo"
$stateFile = Join-Path $deployRoot "last-deployed.txt"
$logFile = Join-Path $deployRoot "deployment.log"

Start-Transcript -Path $logFile -Append

try {
    git -C $repoPath fetch --no-tags origin deploy-ready
    if ($LASTEXITCODE -ne 0) { throw "Git fetch failed." }

    $sha = (git -C $repoPath rev-parse FETCH_HEAD).Trim()
    if ((Test-Path $stateFile) -and
        ((Get-Content $stateFile -Raw).Trim() -eq $sha)) {
        Write-Host "Application is already up to date."
        return
    }

    Write-Host "Verified deployment commit: $sha"
    $dirty = git -C $repoPath status --porcelain
    if ($dirty) { throw "Deployment repository has local changes." }

    git -C $repoPath switch --detach $sha
    if ($LASTEXITCODE -ne 0) { throw "Git checkout failed." }

    $composeArgs = @(
        "compose", "--project-name", $projectName,
        "--project-directory", $repoPath,
        "--env-file", (Join-Path $repoPath ".env"),
        "-f", (Join-Path $repoPath "compose.yaml")
    )

    docker @composeArgs build api
    if ($LASTEXITCODE -ne 0) { throw "Docker build failed." }

    docker @composeArgs up -d --wait --wait-timeout 120
    if ($LASTEXITCODE -ne 0) { throw "Deployment failed." }

    $health = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10
    if ($health.status -ne "healthy") {
        throw "Application health check failed."
    }

    Set-Content -Path $stateFile -Value $sha -Encoding ascii
    Write-Host "Deployment successful: $sha"
}
catch {
    Write-Host "ERROR: $_"
    exit 1
}
finally {
    Stop-Transcript
}
```

The Compose project name must match the existing development deployment so it reuses the same PostgreSQL volume. This example assumes the repository was cloned as `personal-devops-home-lab` and its database has already been initialized.

Test the deployment script manually before scheduling it:

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$HOME\Documents\devops-home-lab-deploy\deploy.ps1"
```

Configure Windows Task Scheduler to run `powershell.exe` every five minutes with the following arguments (replace the path with your actual user folder):

```text
-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "C:\Users\<username>\Documents\devops-home-lab-deploy\deploy.ps1"
```

Use the deployment workspace as the working directory, run only when the user is logged on, use limited privileges, and prevent overlapping task instances.

Verify deployment state and logs:

```powershell
Get-Content "$HOME\Documents\devops-home-lab-deploy\last-deployed.txt"
Get-Content "$HOME\Documents\devops-home-lab-deploy\deployment.log" -Tail 30
```

</details>

## Verification and Results

The following scenarios were completed during the home lab:

- [x] All eight automated tests passed locally and inside the Docker container.
- [x] Both API and PostgreSQL containers reported healthy status.
- [x] Inventory records remained available after restarting the application.
- [x] GitHub Actions completed testing, image verification, and commit promotion.
- [x] Re-running the deployment script for the same commit skipped the build.
- [x] A Git push changing the API version to `0.2.1` triggered automatic local deployment without a manual `docker compose up`.

The deployed application version can be verified through its OpenAPI metadata:

```powershell
(Invoke-RestMethod "http://localhost:8000/openapi.json").info
```

## Challenges and Troubleshooting

| Challenge | Resolution |
| --- | --- |
| Pytest could not discover the `client` fixture. | Corrected the test fixture configuration in `tests/conftest.py`. |
| Unauthenticated GitHub REST API requests exceeded the rate limit. | Replaced API polling with a dedicated Git promotion branch. |
| Promotion was skipped during a pull request. | Moved the workflow configuration to `main` and kept promotion restricted to main-branch pushes. |
| Invalid GitHub Actions workflow structure. | Corrected YAML job nesting and indentation. |
| Non-fast-forward promotion push. | Fetched complete Git history, checked commit ancestry, and serialized promotion jobs without force-pushing. |
| Local deployment was not immediately updated after CI. | Inspected scheduled task logs and compared the promoted and deployed commit SHAs to validate the polling cycle. |

## Repository Structure

```text
personal-devops-home-lab/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── database.py
│   ├── init_db.py
│   ├── init.py
│   ├── main.py
│   └── models.py
├── tests/
│   ├── conftest.py
│   └── test_main.py
├── .dockerignore
├── .gitignore
├── compose.yaml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Stop and Resume the Lab

To stop the services without deleting the database volume:

```powershell
docker compose stop
```

To resume:

```powershell
docker compose up -d --wait
```

If the services were deployed through the separate CD workspace, run Compose there using `-p personal-devops-home-lab`. Disable the scheduled task before shutting down Docker Desktop if automatic deployment is no longer needed.

## Scope and Future Improvements

This is a local educational project, not a production deployment. The current API supports create and read operations without authentication. Database tables are initialized directly rather than managed through versioned migrations. The isolated SQLite test suite does not cover every PostgreSQL-specific behavior.

The deployment rebuilds the Docker image locally from the verified commit; it does not yet deploy the exact image artifact produced in CI. Automatic rollback, image registry publishing, database migration tooling, and centralized monitoring are possible next steps. Local CD also requires the laptop to be powered on, logged in, connected to the internet, and running Docker Desktop.

## Author

**Julian Dwi Satrio** — [GitHub](https://github.com/jouleee)
