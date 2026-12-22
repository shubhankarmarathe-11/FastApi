# URL Shortner

A full-stack URL Shortener & Protected File Sharing platform built with a **Polyglot Microservices Architecture** combining **Python (FastAPI)** for the API Gateway, Auth, File, and Background Worker services with **Node.js / Express.js** for the Shortlink, Redirect, and Analytics service, and **React + Vite** for the frontend.

Users can shorten URLs with custom aliases and expirations, inspect real-time clickstream analytics, and upload files (up to 50 MB) to share via protected short links that stream files without exposing the underlying download endpoint.

[Visit Frontend Code ](https://github.com/shubhankarmarathe-11/UrlShortner.git)

---

## Features

### URL Shortening & Analytics (Express.js Service + FastAPI Gateway Proxy)

- **Custom Short Links**: Create short URLs with custom aliases or auto-generated 8-character random slugs.
- **Link Expiration**: Set expiration timestamps with automatic TTL index cleanup in MongoDB and Redis.
- **Fast Redirects**: Redis-cached redirect lookups (`GET /r/:slug`) with MongoDB fallback.
- **Real-Time Click Analytics**: Captures visitor IP, browser, OS, device type, referer, and click count (`ua-parser-js` + `LinkAnalyticsModel`) viewable at `/dashboard/:_id`.

### Protected File Upload & Sharing (FastAPI Gateway File Service + Express.js Streaming)

- **Chunked File Upload (`/upload`)**: Supports files up to **50 MB**, sliced into **5 MB** chunks, staged locally in **IndexedDB**, and uploaded sequentially via `fetch` with cancellation support.
- **Server-Side Chunk Assembly & Quota**: FastAPI `/api/file/upload_file` stores incoming chunks, enforces a per-user upload limit (`MAX_COUNT = 2`), merges chunks into a `.zip` archive, and records file metadata (`FileDescModel`) in MySQL.
- **Dashboard File Management**: List uploaded files (`GET /api/file/fetch_files_data`) and delete files along with their stored archives (`DELETE /api/file/delete_file/{file_id}`).
- **Hidden-URL File Short Links (`/r/f/:slug`)**: Share uploaded files via custom short links that stream the `.zip` payload through Express `RedirectFileController` (`GET /r/f/:slug` -> FastAPI `GET /api/file/download_file/{file_id}`) without exposing the download URL in the shortener UI, link list responses (`protected-file-share`), or browser redirects.

### Authentication, Rate Limiting & Email Workers (Python FastAPI)

- **JWT Cookie Sessions & Rotation**: HTTP-only `AccessToken` and `RefreshToken` cookies issued by the FastAPI Gateway, with automatic token refresh and MySQL/Redis token blacklisting (`BlackListTokens`).
- **Auth Methods**: Email/password signup & login (`bcrypt` hashing) and Google OAuth ID-token verification (`google-auth`).
- **Route Guards**: Authenticated users visiting `/sign-in` or `/register` are automatically redirected to `/dashboard`.
- **OTP Email Verification & Async Workers**: 6-digit OTP generation stored in Redis (60s TTL) and dispatched via BullMQ (`Workers` queue) to the Python worker (`Worker Functions/worker.py`) for SMTP email delivery and delivery logging.
- **Rate Limiting & Account Deletion Cleanup**: Per-user Redis sliding window rate limiting (`100` requests / `60s`), account suspension (`SuspendUser`), and asynchronous cleanup across BullMQ queues (`delete_account_data` in Express and `Workers` `"remove_files"` in Python).

---

## Architecture

```plaintext
Frontend (React + Vite — Url_Shortner/)
│
▼
FastAPI API Gateway & File Service (gateway/ — port 8000)
│  ├── Auth & Session Proxy  (/api/auth/*, /api/users/*)
│  ├── Shortlink Proxy       (/api/short/*)
│  ├── Email OTP Dispatch    (/api/email, /api/email/verifyotp)
│  └── File Upload/Download  (/api/file/*)
│
├──► FastAPI Auth Service (AuthService/) [x-internal-secret]
│    └── User CRUD, bcrypt auth, Google OAuth, email verification status
│
├──► Python Background Worker (Worker Functions/worker.py)
│    ├── BullMQ "Workers" -> "emails"       (SMTP delivery + MySQL logging)
│    └── BullMQ "Workers" -> "remove_files" (delete temp uploads & MySQL user/file rows)
│
└──► Express.js Shortlink Service (Backend/UrlShort/ — port 3000)
     ├── Internal Shortlink API (/api/short/link*) [x-internal-secret]
     ├── Public Redirects & File Streaming (/r/:slug, /r/f/:slug)
     └── BullMQ "delete_account_data" + Redis Pub/Sub "deleteRecord"

Storage & Queues
├── MySQL     (Auth users, BlackListTokens, FileDescModel, SuspendUser, email logs)
├── MongoDB   (urlmodels, linkanalyticsmodels with TTL expiration indexes)
└── Redis     (Redirect/slug cache, OTPs, rate limits, token blacklist cache, BullMQ)
```

---

## Project Structure

```plaintext
UrlShortner/
├── Url_Shortner/                     # React + TypeScript + Vite Frontend
│   └── src/
│       ├── App.tsx                   # Routes: /, /sign-in, /register, /dashboard, /dashboard/:_id, /upload
│       ├── components/
│       │   ├── CreateShortLinkForm.tsx
│       │   └── RedirectIfAuthenticated.tsx
│       ├── lib/
│       │   ├── api.ts                # Gateway API helpers, auth checks & file normalizers
│       │   └── indexedDbUpload.ts    # 5 MB chunking & IndexedDB staging (50 MB max)
│       └── pages/
│           ├── Auth/                 # Login, Signup, AuthenticateEmail, ForgetPass, ChangePass
│           ├── Landing/              # Home page (URL shortener + file sharing overview)
│           ├── Profile/              # Dashboard & AnalyticsPage
│           └── Upload/               # FileUpload page
│
├── Backend/
│   └── UrlShort/                     # Express.js Shortlink Microservice (TypeScript)
│       ├── index.ts                  # Express server, BullMQ worker, Redis subscriber
│       ├── SortingRoute.ts           # Shortlink API, /r/:slug, /r/f/:slug & analytics routes
│       ├── Short.middleware.ts       # Redis/Mongo lookup & entry guard middleware
│       ├── Short.controller.ts       # Link CRUD, masked listing, redirect & file stream handlers
│       ├── Sorting.services.ts       # MongoDB + Redis transactional persistence
│       ├── Sorting.model.ts          # Mongoose schemas (UrlModel, LinkAnalyticsModel)
│       └── config/                   # MongoDB, MySQL, Redis, and BullMQ connections
│
└── Python FastAPI Services (FastAPI Backend)
    ├── gateway/                      # FastAPI API Gateway, Token Guard, Rate Limiter & File Service
    │   ├── main.py                   # FastAPI app, /api/email*, BullMQ Workers queue, SQLModel init
    │   ├── Config/                   # envconfig.py, databaseConnection.py, redisConnection.py
    │   ├── Routes/                   # authroute.py, router.py, shortnerRouter.py, fileroute.py
    │   └── Services/                 # FileService.py, tokens.py, Ratelimitter.py, SuspendAccountService.py
    ├── AuthService/                  # Internal FastAPI Auth Microservice (x-internal-secret)
    │   ├── main.py                   # FastAPI app & SQLModel init
    │   ├── Config/                   # envConfig.py, dbConnection.py, redisConnection.py
    │   ├── Routes/authRoute.py       # /api/auth/* internal endpoints
    │   └── Services/AuthServices.py  # User persistence & bcrypt verification
    └── Worker Functions/             # BullMQ Async Worker ("Workers" queue)
        ├── worker.py                 # Processes "emails" and "remove_files" jobs
        ├── Config/                   # envConfig.py, dbConnection.py, redisConnection.py
        └── utils/                    # EmailFunction.py, Email_DB_Functions.py
```

---

## FastAPI Endpoints Overview

### Gateway (`gateway/`)

- **Auth (`/api/auth`)**: `POST /login`, `POST /signup`, `POST /update_password`, `POST /login/google`, `POST /signup/google`
- **User Account (`/api/users`, authenticated)**: `GET /is_authenticated`, `GET /is_password_added`, `POST /authenticate_email`, `POST /logout`, `PUT /add_account_password`, `DELETE /accountdelete`
- **Shortlink Proxy (`/api/short`, authenticated)**: `POST /link`, `GET /link`, `GET /link/{analytics_id}`, `DELETE /link/{link_id}`
- **Email & OTP (`/api/email`)**: `POST /api/email`, `POST /api/email/verifyotp`
- **File Service (`/api/file`)**: `GET /fetch_files_data`, `POST /upload_file`, `GET /download_file/{file_id}`, `DELETE /delete_file/{file_id}`

### Internal Auth Service (`AuthService/` — `/api/auth`, `x-internal-secret` required)

- `GET /is_authenticated`, `GET /is_password_added`, `POST /is_user`, `POST /signup`, `POST /login`, `POST /signup/google`, `POST /login/google`, `POST /update_password`, `PUT /add_account_password`, `PUT /update_verify_status`

---

## Tech Stack

### Frontend (`Url_Shortner`)

- React 19, TypeScript, Vite
- Tailwind CSS v4, shadcn/ui, Lucide Icons
- React Router DOM, Zustand, Axios, `@react-oauth/google`
- Browser IndexedDB (chunked file upload staging)

### Python FastAPI Services (`gateway`, `AuthService`, `Worker Functions`)

- Python 3.12+ / 3.14+, `uv` package manager
- FastAPI, Pydantic / `pydantic-settings`, SQLModel, PyMySQL
- `httpx`, `pyjwt`, `bcrypt`, `google-auth`, `authlib`
- `redis`, `bullmq` (Python), `emails` (SMTP)

### Express.js Shortlink Service (`Backend/UrlShort`)

- Node.js, TypeScript, Express.js
- Mongoose / MongoDB, `ioredis`, BullMQ, `ua-parser-js`, Axios

### Infrastructure & DevOps

- Docker (`Url_Shortner/dockerfile`, `Backend/UrlShort/dockerfile`)
- Kubernetes / Nginx / VPS deployment ready

---

## Local Setup

### 1. Frontend (`Url_Shortner`)

```bash
cd Url_Shortner
npm install
npm run dev
```

### 2. Express Shortlink Service (`Backend/UrlShort`)

```bash
cd Backend/UrlShort
npm install
npm run build
npm start
```

### 3. Python FastAPI Services (`gateway`, `AuthService`, `Worker Functions`)

Each Python service uses `pyproject.toml` and `uv`:

```bash
# AuthService (internal auth service)
cd AuthService
uv sync
uv run fastapi run main.py --port 8001

# Gateway & File Service (main API gateway)
cd gateway
uv sync
uv run fastapi run main.py --port 8000

# Background Worker (emails & file/account cleanup)
cd "Worker Functions"
uv sync
uv run python worker.py
```

---

## Environment Variables

### Frontend (`Url_Shortner/.env`)

```env
VITE_AUTH_URL='http://localhost:8000'
VITE_SHORT_URL='http://localhost:8000'
VITE_EMAIL_URL='http://localhost:8000'
VITE_HOST_URL='http://localhost:3000'
VITE_REDIRECT_URL='r'
VITE_GOOGLE_CLIENT_ID='<your-google-oauth-client-id>'
```

### FastAPI Gateway (`gateway/.env`)

```env
secret_key=<jwt-signing-secret>
authurl=<auth-service-base-url>
shorturl=<express-shortlink-service-base-url>
environment=development
internal_token=<shared-internal-secret>
google_client_id=<google-oauth-client-id>
mysql_user=<mysql-user>
mysql_pass=<mysql-password>
mysql_host=<mysql-host>
mysql_db=<mysql-database>
redis_host=<redis-host>
redis_port=6379
```

### FastAPI Auth Service (`AuthService/.env`)

```env
internal_token=<shared-internal-secret>
mysql_user=<mysql-user>
mysql_pass=<mysql-password>
mysql_host=<mysql-host>
mysql_db=<mysql-database>
redis_host=<redis-host>
redis_port=6379
```

### Python Background Worker (`Worker Functions/.env`)

```env
email_user=<smtp-email-address>
email_pass=<smtp-app-password>
internal_token=<shared-internal-secret>
mysql_user=<mysql-user>
mysql_pass=<mysql-password>
mysql_host=<mysql-host>
mysql_db=<mysql-database>
redis_host=<redis-host>
redis_port=6379
```

### Express Shortlink Service (`Backend/UrlShort/.env`)

```env
PORT=3000
NODE_ENV=development
INTERNAL_TOKEN=<shared-internal-secret>
MONGOOSEURI=<mongodb-connection-uri>
MONGODB_URI=<mongodb-connection-uri>
MONGO_DB_DBNAME=<mongodb-database-name>
```

---

## Docker

```bash
# Frontend image
docker build -t urlshortner-frontend ./Url_Shortner

# Express shortlink microservice image
docker build -t urlshortner-shortlink ./Backend/UrlShort
```

---

## Future Improvements

- Geo-location analytics (country & city enrichment)
- End-to-end CI/CD pipeline
- Containerized compose/Kubernetes manifests for all FastAPI and Express services

---

## Purpose

Built for learning and practicing:

- Polyglot Microservices Architecture (Python FastAPI Gateway/Auth/Worker + Express.js Shortlink Service)
- Distributed caching, rate limiting, Pub/Sub, and BullMQ job queues with Redis
- Chunked file uploads with IndexedDB, archive packaging, and hidden-URL stream proxying
- Containerization and production deployment

---

## License

Personal learning and portfolio project.
