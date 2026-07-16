# Deploying Dacoris ERP to a Linux Server (Docker)

Stack: Postgres 16, FastAPI backend, Next.js frontend, Nginx reverse proxy — all orchestrated via `docker-compose.yml`.

## 1. Prerequisites (on the server)

- Linux server (Ubuntu 22.04+ recommended) with SSH access
- Docker Engine and Docker Compose plugin installed:
  ```bash
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker $USER
  # log out/in for group change to apply
  docker compose version
  ```
- Open firewall ports for whatever you expose (typically 80/443 for nginx, or `NGINX_PORT` if not proxying through 80/443 elsewhere):
  ```bash
  sudo ufw allow 80/tcp
  sudo ufw allow 443/tcp
  ```

## 2. Get the code onto the server

```bash
git clone <your-repo-url> dacoris-erp
cd dacoris-erp
```
Or `scp`/`rsync` the project directory if it's not in git yet.

## 3. Configure environment variables

```bash
cp .env.example .env
nano .env
```

Set for production, at minimum:

- `POSTGRES_PASSWORD` — strong, unique password
- `SECRET_KEY` — strong random value (`openssl rand -hex 32`)
- `ENVIRONMENT=production`
- `CORS_ORIGINS=https://your-domain.com`
- `NEXT_PUBLIC_API_URL=/api/v1` (keep relative so it works behind nginx)
- `NGINX_PORT` — set to `80` if nginx is your public entry point

**Do not commit `.env` to git.**

## 4. Production-hardening notes before you build

The repo's Dockerfiles/compose file are currently dev-oriented. Two things worth fixing before a real deploy:

1. **Backend command** runs `uvicorn --reload` and bind-mounts `./backend:/app`. For production, drop `--reload` and remove the `volumes: - ./backend:/app` mount (it overrides the built image with host files). Same idea for the frontend's `./frontend/src` and `./frontend/public` mounts.
2. **Ports exposed directly** (`5432`, `8000`, `3001`) shouldn't be publicly reachable in production — only nginx (80/443) should be internet-facing. Remove or restrict those `ports:` entries for `db`, `backend`, and `frontend` once nginx is confirmed working, or bind them to `127.0.0.1` only, e.g. `"127.0.0.1:8000:8000"`.

If you want, a `docker-compose.prod.yml` override file is the cleaner way to keep dev and prod configs separate — ask if you'd like one generated.

## 5. Build and start the stack

```bash
docker compose build
docker compose up -d
```

This will, in order: start Postgres and wait for it to be healthy, build and start the backend (runs `alembic upgrade head` + seed script, then serves on :8000), build and start the frontend (Next.js on :3000), and build and start nginx (proxies to backend/frontend on :80).

## 6. Verify

```bash
docker compose ps
docker compose logs -f backend
```

Then hit `http://<server-ip>:${NGINX_PORT}` (or your domain) in a browser. Confirm the frontend loads and API calls under `/api/v1` succeed.

## 7. Add HTTPS (recommended)

Easiest path: put Caddy or Certbot + your existing nginx in front.

- **Caddy** (simplest, auto-renews certs): run Caddy as a separate reverse proxy container/service in front of the `nginx` service, pointing at your domain.
- **Certbot with existing nginx**: install certbot, obtain a cert for your domain, mount it into the `nginx` container, and update `nginx/nginx.conf` to listen on 443 with SSL and redirect 80 → 443.

## 8. Ongoing operations

- **Update/redeploy after a code change:**
  ```bash
  git pull
  docker compose build
  docker compose up -d
  ```
- **View logs:** `docker compose logs -f <service>`
- **Restart a service:** `docker compose restart backend`
- **Database backup:**
  ```bash
  docker exec dacoris_db pg_dump -U dacoris dacoris_erp > backup_$(date +%F).sql
  ```
- **Stop everything:** `docker compose down` (add `-v` only if you intend to wipe the Postgres volume — this deletes all data)

## 9. Troubleshooting

- Backend won't start: check `docker compose logs backend` — usually a migration or DB connection issue. Confirm `DATABASE_URL` and that `db` is healthy (`docker compose ps`).
- Frontend can't reach API: confirm `NEXT_PUBLIC_API_URL` is relative (`/api/v1`) and nginx is routing `/api/` to the backend container (check `nginx/nginx.conf`).
- Port conflicts: another process already using 80/8080/etc — change `NGINX_PORT` in `.env`.
