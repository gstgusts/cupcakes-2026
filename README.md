# Cupcakes (Flask)

Server-rendered Flask web app with PostgreSQL, Alembic migrations (Flask-Migrate), Keycloak login and Tailwind CSS, run together with Docker Compose.

## Run

```sh
./start.sh        # macOS/Linux/Git Bash
.\start.ps1       # Windows PowerShell
```

Both scripts run `docker compose up -d --build` from the project folder. Stop everything with `docker compose down`.

To get the latest version first, use `update.sh` / `update.ps1` instead: it switches to `main`, pulls with `git pull --ff-only` and then runs the start script. It stops if you have uncommitted changes that block the switch, or if your local `main` has commits that are not on GitHub.

If PowerShell refuses to run the script because of the execution policy, run it like this:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

| Service  | URL                    | Notes                                             |
|----------|------------------------|---------------------------------------------------|
| Web      | http://localhost:5000  | Flask app; runs `flask db upgrade` on start       |
| React    | http://localhost:5173  | React app (`react-app`), Vite dev server          |
| Vue      | http://localhost:5174  | Vue app (`vue-app`), Vite dev server              |
| Keycloak | http://localhost:8080  | Admin console: `admin` / `admin`                  |
| Postgres | `localhost:5432`       | `cupcakes` / `cupcakes`, database `cupcakes`      |

Sample users in the `cupcakes` realm (see `keycloak/realm-cupcakes.json`):

| Username | Password       | Roles           | Has profile in DB                      |
|----------|----------------|-----------------|----------------------------------------|
| `user1`  | `sOhM^8s19eMp` | `admin`, `user` | yes                                    |
| `user2`  | `R4hoc6C_oth2` | `user`          | yes                                    |
| `user3`  | `5BRN7UC9Zs7@` | `user`          | no (shows the "no profile found" page) |

Realm roles are `admin` and `user`. Every new user gets `user` automatically (realm default role). The roles are included in the ID token as the `roles` claim.

The realm has two clients:

- `cupcakes-web` – confidential client (with a secret) used by the Flask app
- `cupcakes-spa` – public client (no secret, PKCE) for browser apps such as React and Vue, allowed on `http://localhost:5173` and `http://localhost:5174`

The realm is imported only on Keycloak's first start. After changing the realm file, reset it with `docker compose down -v` (this also wipes the database).

## Demo data

With the containers running, add demo cupcakes, prediction models, predictions and a sales history:

```sh
./seed-demo.sh        # macOS/Linux/Git Bash
.\seed-demo.ps1       # Windows PowerShell
```

It runs `flask --app run seed-demo` in the `web` container. The data is in `app/commands/seed_demo.py`:

- 5 cupcakes, one or two per type
- 8 prediction models at both stores, including the lecture examples "Case 3" (bake 141) and "Slide 9" (bake 142)
- a prediction for each model for today and the next 6 days (to confirm as plans in the app)
- a history for the last 28 days, for charts: for each model and day a prediction, a plan confirmed by `user1` (the recommended quantity, sometimes 5 or 10 more or fewer) and the sales. The demand of each day is random around the model's average d with deviation σ and 25 % higher on Saturdays and Sundays, so weekends often sell out. Sales are never more than was baked; revenue is sold × selling price. The random numbers depend only on cupcake, store and date, so every run and every database gets the same history.

Running it again adds only what is missing (a new day's history and predictions when the date changes). A plan that already exists for a past day is kept and only gets the sales if it has none. After `docker compose down -v`, run it again to get the demo data back.

## How login works

1. `/auth/login` redirects the browser to Keycloak (authorization code flow with PKCE, confidential client `cupcakes-web`).
2. Keycloak redirects back to `/auth/callback`. The app exchanges the code for tokens over the Docker network (`http://keycloak:8080`) and validates the ID token.
3. The Keycloak identity (username, email) is kept in the Flask session, and the user is sent to `/profile`.
4. `/profile` finds the `User` row whose `email` matches the Keycloak email (case-insensitive). Only verified emails are accepted.

## Pages

- `/` – welcome page (redirects to the profile when logged in)
- `/cupcakes` – cupcake list with search and type filter (any logged-in user)
- `/cupcakes/new` – add a cupcake (`admin` role only)
- `/cupcakes/<id>/edit` – edit a cupcake, upload and delete its images (`admin` role only)
- `/cupcakes/images/<id>` – an image from the database (any logged-in user)
- `/prediction-models` – prediction models with underage cost, overage cost and critical ratio (any logged-in user)
- `/prediction-models/new` – add a prediction model (`admin` role only)
- `/prediction-models/<id>/delete` – delete a prediction model after a confirmation dialog (`admin` role only, POST; not possible while it has predictions)
- `/predictions` – predictions, newest date first (any logged-in user)
- `/predictions/new` – calculate how many cupcakes to bake for a prediction model and date (any logged-in user)
- `/predictions/<id>` – the recommended quantity, the calculation steps and the plan confirmation form
- `/plans` – confirmed plans with recommended and confirmed quantity (any logged-in user)
- `/plans/new` – confirm a plan from a prediction (POST from the prediction page; needs a profile, one plan per cupcake, store and date)
- `/sales` – daily sales summaries: baked, sold, left over and revenue, with totals (any logged-in user)
- `/sales/new?plan=<id>` – record the sales summary of a plan (linked from the plans list; one per plan)
- `/profile` – profile details of the logged-in user
- `/users` – user list with search (`admin` role only)
- `/users/new` – add a user (`admin` role only)
- `/auth/login`, `/auth/callback`, `/auth/logout`

## React app

`react-app/` is a React 18 + TypeScript app built with Vite. It shows the prediction list and the "new prediction" form, using the JSON API below. `start.ps1` / `start.sh` start it in the `react-app` container: http://localhost:5173

- **Login:** `keycloak-js` with the public client `cupcakes-spa` (PKCE) in `src/keycloak.ts`. The app logs in before React starts (`src/main.tsx`).
- **API calls:** `src/api.ts` adds `Authorization: Bearer <token>` and refreshes the token when it expires within 30 seconds. `src/types.ts` has the TypeScript types of the API answers.
- **Components:** `App.tsx` (header, loading the data), `PredictionForm.tsx`, `PredictionList.tsx`. Styling with Tailwind, same colours as the Flask app (`src/index.css`).
- **Proxy:** the Vite dev server forwards `/api` to Flask (`vite.config.ts`, in Docker `API_PROXY_TARGET=http://web:5000`), so the browser stays on one origin and no CORS is needed.
- **Live reload:** the source is mounted into the container, so saved changes appear in the browser at once. `node_modules` is in a Docker volume, not in the project folder.

To run it without Docker (Node.js 22+): `cd react-app`, `npm install`, `npm run dev`. Check types and build with `npm run build`, lint with `npm run lint`.

## Vue app

`vue-app/` is the same app in Vue 3 + TypeScript (Vite, Composition API with `<script setup lang="ts">`), started by the start scripts in the `vue-app` container: http://localhost:5174

The file structure is the same as in `react-app`, so the two can be compared side by side:

| File | React | Vue |
|---|---|---|
| `src/types.ts`, `src/api.ts`, `src/keycloak.ts`, `src/index.css` | the same files in both apps | the same files in both apps |
| start | `src/main.tsx` | `src/main.ts` |
| components | `App.tsx`, `PredictionForm.tsx`, `PredictionList.tsx` (JSX) | `App.vue`, `PredictionForm.vue`, `PredictionList.vue` (template) |
| state | `useState` | `ref()` |
| loading data | `useEffect` | `onMounted` |
| form fields | `value` + `onChange` | `v-model` |
| child to parent | callback prop `onCreated` | event `@created` (`defineEmits`) |

Differences from `react-app` that come from the official Vite templates: the type check uses `vue-tsc` with TypeScript 6 (`vue-tsc` does not support TypeScript 7 yet), and there is no linter.

To run it without Docker (Node.js 22+): `cd vue-app`, `npm install`, `npm run dev`. Check types and build with `npm run build`.

## Charts

Two charts with [Chart.js](https://www.chartjs.org/), the same in all three apps:

- **Demand distribution** of a prediction: the bell curve of daily demand N(d, σ); the area up to the recommended quantity Q is filled, and its size is the critical ratio (the picture from the lecture).
- **Recommended, baked and sold** per day for the prediction's cupcake at its store, last 28 days (from plans and sales; `seed-demo` creates such a history).

The API calculates the chart data once (`/api/predictions/<id>/distribution`, `/api/prediction-models/<id>/history`); the apps only draw it. The Chart.js configuration `{type, data, options}` is made by two functions with the same names in every app:

| | Configuration | Drawn by |
|---|---|---|
| Flask | `app/static/js/charts.js` | `templates/predictions/show.html`: Chart.js from the CDN with a script tag, `fetch` with the Flask session, `new Chart(canvas, config)` |
| React | `react-app/src/charts.ts` | `PredictionDetails.tsx` with `react-chartjs-2` (`<Line>`, `<Chart>`) |
| Vue | `vue-app/src/charts.ts` (same file as React) | `PredictionDetails.vue` with `vue-chartjs` (`<Line>`, `<Chart>`) |

In React and Vue, click a prediction in the list to see its charts.

## JSON API

The React and Vue apps use a JSON API under `/api` (blueprint `app/api`, one module per entity like `app/web`).

| Method and URL | Answer |
|---|---|
| `GET /api/prediction-models` | prediction models with cupcake, store, d, σ, c, p, s and critical ratio |
| `GET /api/predictions` | predictions, newest date first, with cupcake, store, model, date and recommended quantity |
| `POST /api/predictions` | body `{"prediction_model_id": "...", "date": "YYYY-MM-DD"}`. **201** with the new prediction, **400** with `{"errors": {field: message}}`, **409** if the model already has a prediction for that date |
| `GET /api/predictions/<id>/distribution` | chart data: the demand curve N(d, σ) as points `{x, y}` from d − 3σ to d + 3σ (including x = Q), with d, σ, Q and the critical ratio |
| `GET /api/prediction-models/<id>/history?days=28` | chart data: per day recommended, baked (plan) and sold (sales, `null` until recorded) for the model's cupcake at its store, oldest first |

**Documentation:** http://localhost:5000/api/docs (Swagger UI) shows the API described in `app/api/openapi.yaml` (served at `/api/openapi.yaml`). To try the calls, either log in to the Flask app in the same browser first, or click **Authorize** and paste an access token of the `cupcakes-spa` client. When you add or change an endpoint, update `openapi.yaml` too: `tests/test_api_docs.py` fails if a route or a response field is missing from it.

Login (`app/services/token_auth.py`):

- **Browser apps** send a Keycloak access token: `Authorization: Bearer <token>`. The API checks the signature with the realm's public keys (JWKS, downloaded once and cached for an hour, again when Keycloak uses a new key), the issuer, the expiry, that it is an access token (`typ` = `Bearer`) and that it was issued to the `cupcakes-spa` client (`azp`).
- **Flask pages** can call the same API with their login session.
- Without a valid login the API answers **401** `{"error": "..."}`. Unknown `/api` URLs and methods answer with JSON too.

`POST` accepts only JSON bodies. A browser cannot send JSON to another site without CORS permission, which also protects the session login against cross-site requests.

## Adding users (Keycloak Admin API)

There is no self-registration: an admin adds users on `/users/new`.

1. The form is validated (required fields, lengths, email format).
2. The email must not exist yet, neither as a user profile in our database nor as a Keycloak account.
3. The app creates the Keycloak user through the Keycloak Admin REST API (`app/services/keycloak_admin.py`) with a generated temporary password, then saves the user profile. If saving the profile fails, the Keycloak user is deleted again.
4. The temporary password is shown once to the admin. Keycloak asks the new user to set their own password at first sign-in.

The app calls the Admin API as the service account of the `cupcakes-web` client (client credentials grant). In `keycloak/realm-cupcakes.json` the service account has only the `realm-management` roles `manage-users` and `view-users`.

## Project layout

- `app/models` – SQLAlchemy models with UUID ids: `User`, `CupcakeType`, `Cupcake`, `CupcakeImage`, `Store`, `PredictionModel`, `Prediction`, `Plan`, `Sales`. Tables are plural snake_case; constraint names follow PostgreSQL defaults (`<table>_pkey`, `<table>_<column>_key`, `<table>_<column>_fkey`, `<table>_<column>_idx`)
- `react-app` – React + TypeScript app (Vite) using the JSON API
- `vue-app` – the same app in Vue + TypeScript (Vite)
- `app/api` – JSON API for the React and Vue apps (`prediction`, `prediction_model`)
- `app/web` – blueprints (`auth`, `cupcake`, `cupcake_image`, `plan`, `prediction`, `prediction_model`, `profile`, `sales`, `user`)
- `app/validations` – form validation, one module per entity (`cupcake`, `cupcake_image`, `plan`, `prediction`, `prediction_model`, `profile`, `sales`, `user`)
- `app/services` – code used by the pages that is not a page itself:
  - `auth.py` – Keycloak client registration, `login_required` and `role_required`
  - `token_auth.py` – login for the JSON API: Keycloak access token (Bearer) or Flask session
  - `keycloak_admin.py` – Keycloak Admin REST API client (find, create, delete users)
  - `forecast.py` – newsvendor calculation: critical ratio, z-score, recommended quantity
- `app/templates` – Jinja templates styled with Tailwind
- `app/static/src/input.css` – Tailwind entry; compiled to `app/static/css/app.css` in the Docker build
- `migrations` – Alembic (Flask-Migrate)
- `keycloak` – realm imported on Keycloak's first start

## Alembic migrations

Migrations run automatically when the web container starts. To create a new one after changing models:

```sh
flask --app run db migrate -m "describe the change"
flask --app run db upgrade
```

Review the generated file in `migrations/versions` before committing it.

## Local development and debugging (Flask outside Docker)

Run PostgreSQL and Keycloak in Docker, and Flask itself on your machine so you can use the debugger.

```sh
.\setup-venv.ps1                # once; macOS/Linux/Git Bash: ./setup-venv.sh
.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate

.\start-deps.ps1                # macOS/Linux/Git Bash: ./start-deps.sh
flask --app run db upgrade      # first time and after pulling new migrations
flask --app run run --debug     # http://localhost:5000
```

`start-deps` does the following:

1. stops the `web` container if it is running (it would occupy port 5000),
2. starts `db` and `keycloak`,
3. builds the Tailwind CSS into `app/static/css/app.css` with a Node container (`docker compose run --rm css`), so Node.js is not needed locally,
4. waits until Keycloak is ready.

Run it again (or just `docker compose run --rm css`) after adding new Tailwind classes to templates.

Defaults in `config.py` point to Postgres and Keycloak on `localhost`, so no extra environment variables are needed.

### Debugging in VS Code

Select the `.venv` interpreter (*Python: Select Interpreter*), then press **F5** and pick **Flask (debug)**. It runs `start-deps` first (VS Code task *Start dependencies*) and then starts Flask under the debugger, so breakpoints work in Python code and Jinja templates. Use **Flask (debug, skip dependencies)** when the containers are already running.

### Python virtual environment

`setup-venv.ps1` / `setup-venv.sh` create `.venv` (if it does not exist yet) and install `requirements-dev.txt` (the app requirements plus pytest) into it. When finished, the script prints:

```text
Done. Activate the environment with:
  .\.venv\Scripts\Activate.ps1
```

A script cannot activate the environment in your terminal, so run the printed command yourself:

```sh
.\.venv\Scripts\Activate.ps1    # Windows PowerShell
source .venv/Scripts/activate   # Git Bash on Windows
source .venv/bin/activate       # macOS/Linux
```

The prompt then starts with `(.venv)`. Run `deactivate` to leave the environment. If PowerShell blocks `Activate.ps1` because of the execution policy, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Tests

Tests use pytest and need only PostgreSQL (Keycloak is not used: tests log in by writing the identity into the session, and the Keycloak Admin API calls are replaced with fakes).

```sh
docker compose up -d db
pytest
```

`setup-venv.sh` / `setup-venv.ps1` install pytest from `requirements-dev.txt`. The tests use their own database `cupcakes_test` (created automatically and rebuilt from the migrations on every run), so your data in `cupcakes` is not touched. Use a different server with `TEST_DATABASE_URL`.

- `tests/test_validation.py` – form validation and temporary password rules
- `tests/test_cupcakes.py` – cupcake list, search, type filter, add and edit
- `tests/test_cupcake_images.py` – image upload, checks, display and delete
- `tests/test_prediction_models.py` – seeded stores, prediction model constraints and critical ratio
- `tests/test_prediction_model_pages.py` – prediction model list, add form and delete
- `tests/test_forecast.py` – newsvendor calculation with the lecture examples
- `tests/test_predictions.py` – creating predictions, result page and list
- `tests/test_plans.py` – confirming plans and the plan list
- `tests/test_sales.py` – recording sales and the sales list
- `tests/test_api.py` – JSON API endpoints (including the chart data), access token checks (with a test signing key instead of Keycloak) and errors
- `tests/test_api_docs.py` – `openapi.yaml` describes every API route and response field, and the Swagger UI page works
- `tests/test_seed_demo.py` – the demo data command adds the data and the sales history, and can run again
- `tests/test_pages.py` – pages through the Flask test client: login redirects, profile, admin-only user list and user creation

GitHub Actions (`.github/workflows/build.yml`) runs the tests on every push and pull request, then builds the Docker image, smoke-tests it and pushes it to `ghcr.io` (on `main` only).

## Deployment (example: Azure VM)

The `deploy` job in `.github/workflows/build.yml` shows how the app can be deployed automatically after every push to `main`:

```text
test → build image, push to ghcr.io → deploy: SSH to the VM, docker compose pull, docker compose up -d
```

It is switched off, because no VM exists yet: the job is skipped unless the repository variable `DEPLOY_ENABLED` is `true`. The URL `cupcakes-demo.westeurope.cloudapp.azure.com` used in the files is a placeholder.

Files in `deploy/` (copied to `~/cupcakes` on the VM by the deploy job):

- `docker-compose.yml` – the production stack: the app image from `ghcr.io` (no build on the VM), PostgreSQL, Keycloak in production mode with its own PostgreSQL, and Caddy as the HTTPS reverse proxy
- `Caddyfile` – gets an HTTPS certificate automatically and routes `/idp/*` to Keycloak and everything else to the app
- `.env.example` – domain and passwords; copied once by hand to `~/cupcakes/.env` on the VM (never committed)

Only Caddy is exposed (ports 80 and 443). The app talks to Keycloak and the databases over the Docker network.

To switch it on:

1. Create an Ubuntu VM (Azure B2s, 4 GB RAM, is enough with Keycloak), set a DNS name label on its public IP, and allow ports 22, 80 and 443 in the network security group.
2. Install Docker on the VM and create `~/cupcakes/.env` from `deploy/.env.example` with real passwords.
3. Replace the placeholder URL in `.github/workflows/build.yml` and in the `redirectUris` of `keycloak/realm-cupcakes.json` with the VM's DNS name.
4. Create an SSH key pair for deployments. Add the public key to `~/.ssh/authorized_keys` on the VM.
5. In GitHub: *Settings > Secrets and variables > Actions*, add secrets `VM_HOST` (DNS name), `VM_USER` and `VM_SSH_KEY` (the private key), and the variable `DEPLOY_ENABLED` = `true`.

After the first deployment, change the `cupcakes-web` client secret in the Keycloak admin console (`https://<domain>/idp/admin`) and put the new value into `.env`. The realm file contains the dev secret and the sample users with known passwords, which should be removed for real use.
