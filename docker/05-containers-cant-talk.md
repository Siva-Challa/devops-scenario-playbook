# Two containers can't talk to each other

> **Level:** Beginner · **Topic:** Docker networking

---

## 🧩 Scenario

> You start a web app container and a database container on the same host. The app fails with `could not resolve host: db` or `connection refused`. How do you connect them properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Default bridge network** | The network containers join if you don't choose one. Containers here **can't find each other by name**. |
| **User-defined bridge network** | A network you create. Containers on it **can reach each other by name** (Docker provides DNS). |
| **EXPOSE** | Documentation in the Dockerfile saying which port the app uses. It doesn't open anything by itself. |
| **Publish (`-p host:container`)** | Opens a port on the **host machine** so things *outside* Docker can reach the container. |

> 💡 Containers talking **to each other** don't need `-p` at all. `-p` is only for traffic coming from **outside** (your browser, other machines).

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Which networks are the containers on?

```bash
docker network ls
docker inspect web --format '{{json .NetworkSettings.Networks}}' | python3 -m json.tool
docker inspect db  --format '{{json .NetworkSettings.Networks}}' | python3 -m json.tool
```

If both are on `bridge` (the default), name lookups won't work. If they're on **different** networks, they can't reach each other at all.

### Step 2 — Put them on the same user-defined network

```bash
docker network create appnet
docker run -d --name db  --network appnet -e POSTGRES_PASSWORD=example postgres:16
docker run -d --name web --network appnet -e DB_HOST=db -p 8080:3000 myapp
```

Now `web` can reach the database at `db:5432`.

Test it:
```bash
docker exec -it web sh -c "ping -c 2 db; nc -zv db 5432"
```

### Step 3 — Or let Docker Compose do it for you

Compose automatically creates a network for the project, and every **service name** becomes a hostname:

```yaml
services:
  web:
    build: .
    ports:
      - "8080:3000"      # only the web app is exposed to your browser
    environment:
      DB_HOST: db
      DB_PORT: "5432"
    depends_on:
      db:
        condition: service_healthy
  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: example
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      retries: 10
```

> 💡 `depends_on` with `condition: service_healthy` waits until the database is **ready**, not just started. Without it, the app may try to connect too early and crash.

### Step 4 — If you get `connection refused`

The name resolves, but nothing answers on that port:
- Is the target app listening on **`0.0.0.0`**, not `127.0.0.1`?
- Are you using the **container's internal port** (`db:5432`), not the host-published port?
- Is the database **still starting**? Check `docker logs db`.

### Step 5 — Reaching a service on the host machine

To reach something running on the **host** (not in a container), `localhost` won't work from inside a container. Use:
- `host.docker.internal` (Docker Desktop; on Linux add `--add-host=host.docker.internal:host-gateway`).

---

## 🔍 Common causes and fixes

| Symptom | Cause | Fix |
|---|---|---|
| `could not resolve host: db` | Containers on the default bridge, or on different networks | Use one user-defined network or Compose |
| `connection refused` | Target listens on 127.0.0.1, wrong port, or not started yet | Bind to 0.0.0.0; use the internal port; add a healthcheck + `depends_on` |
| Works with an IP, fails with the name | Default bridge has no DNS | User-defined network |
| Used `localhost` to reach the other container | `localhost` = the container itself | Use the service/container name |

---

## 🛡️ Prevention

- Use **Docker Compose** for multi-container apps, even in local development.
- Always configure hosts through **environment variables**.
- Publish **only** the ports that must be reachable from outside (don't expose the database to the host unless you need to).

---

### 🔗 Related
- ["It works on my machine" but fails in the container](03-works-locally-fails-in-container.md)
- [One app can't reach another app's Service (Kubernetes)](../kubernetes/06-service-not-reachable.md)
