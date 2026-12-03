# FastAPI_Authentication_TodoApp

A todo app that shows login with an access token and a refresh token, built with FastAPI, React and MySQL.

- Access token (short-lived) is sent with every request, and the refresh token (httpOnly cookie) quietly renews it.
- Sign up, logout that ends the session, a maximum session length and rate limiting on login and register.
- Reuse protection: using an old refresh token after the grace period ends that whole login.
- Protected routes, with separate `/client` and `/admin` API routes for the two roles.

## HTTPS certificate

The app and the API run on HTTPS. Create a local certificate once, from the project folder (in Git Bash on Windows):

```
mkdir -p certs
MSYS_NO_PATHCONV=1 openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
  -keyout certs/localhost-key.pem -out certs/localhost.pem -subj "/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1" \
  -addext "basicConstraints=critical,CA:FALSE" \
  -addext "extendedKeyUsage=serverAuth"
```

The `certs` folder is not committed. The certificate is self-signed, so the browser shows a warning.

## Database

MySQL 8 is needed. Run `server/schema.sql` once with an admin account, for example in MySQL Workbench. It creates the `todo_app` database, the tables and the demo data.

Then create the app user with your own password:

```sql
CREATE USER IF NOT EXISTS 'todo_user'@'localhost' IDENTIFIED BY 'YOUR_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE ON todo_app.* TO 'todo_user'@'localhost';
```

## Settings

The `.env` files are not committed. Copy the examples and fill them in:

```
cp server/.env.example server/.env
cp client/.env.example client/.env
```

In `server/.env`:

- Fill in `ACCESS_TOKEN_SECRET_KEY` and `REFRESH_TOKEN_SECRET_KEY` with two different long random values, for example `python -c "import secrets; print(secrets.token_hex(32))"`.
- Put the app user password in `MYSQL_URL`. Use letters and numbers only, as symbols like `@` need encoding.

## Run it

Two terminals, with MySQL running.

```
cd server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 3000 --ssl-keyfile ../certs/localhost-key.pem --ssl-certfile ../certs/localhost.pem
```

```
cd client
npm install
npm run dev
```

First open https://localhost:3000/docs and accept the certificate warning, then open https://localhost:5173 and do the same. If login shows "Failed to fetch", open the API link again.

## Limits

This is a learning demo. The refresh lock and the rate limit counts live in memory, so run a single API process. For real use it also needs a certificate from a trusted authority.

## Demo users

| Username | Password | Role   |
| -------- | -------- | ------ |
| alice    | alice123 | admin  |
| bob      | bob123   | client |
