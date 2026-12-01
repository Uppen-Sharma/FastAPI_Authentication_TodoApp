# FastAPI_Authentication_TodoApp

A todo app that shows login with an access token and a refresh token, built with FastAPI, React and json-server.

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

## Run it

Set up the `.env` files first (see Settings). Three terminals, start the database first.

```
cd db
npm install
cp db.seed.json db.json
npm start
```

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

This is a learning demo. `json-server` has no login of its own and stays on HTTP, so keep it on localhost where only the API calls it. The locks and rate limit counts live in memory, so run a single API process. For real use it also needs a real database and a certificate from a trusted authority.

## Settings

The `.env` files are not committed. Copy the examples and fill them in:

```
cp server/.env.example server/.env
cp client/.env.example client/.env
```

Fill in `ACCESS_TOKEN_SECRET_KEY` and `REFRESH_TOKEN_SECRET_KEY` in `server/.env` with two different long random values, for example `python -c "import secrets; print(secrets.token_hex(32))"`.

## Demo users

| Username | Password | Role |
|---|---|---|
| alice | alice123 | admin |
| bob | bob123 | client |
