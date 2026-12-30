# Containers

An image has an operating system and its weaknesses. A container shares the kernel with its host.

## Build a small image, and run as a normal user

The build tools and the package cache stay in the image. A person who breaks into the app is `root`.

**Incorrect (a moving tag, all files, and root):**

```dockerfile
FROM python:latest
WORKDIR /app
COPY . .
RUN pip install .
CMD ["python", "-m", "app"]
```

**Correct (a fixed digest, two stages, and a user with a number):**

```dockerfile
FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 AS build
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN python -m venv /venv && /venv/bin/pip install --no-cache-dir .

FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
COPY --from=build /venv /venv
USER 10001
CMD ["/venv/bin/python", "-m", "app"]
```

Get the digest from the registry, never from memory: `docker buildx imagetools inspect python:3.14-slim`. A fixed digest gets no fixes alone. So let the tool for updates change it.

**Prove it:** `docker run --rm --entrypoint id <image>` shows `uid=10001`.

Reference: [Docker: Building best practices](https://docs.docker.com/build/building/best-practices/)

## Give a build its secret as a mount

`ARG`, `ENV` and `COPY` write the value into the image. A later `rm` does not remove it from the earlier layer.

**Incorrect (`docker history` shows the token):**

```dockerfile
FROM node:26-slim
WORKDIR /app
ARG NPM_TOKEN
COPY package.json package-lock.json .npmrc ./
RUN npm ci
```

**Correct (the value exists only while this line runs):**

```dockerfile
FROM node:26-slim
WORKDIR /app
COPY package.json package-lock.json .npmrc ./
RUN --mount=type=secret,id=npm_token,env=NPM_TOKEN npm ci
USER node
```

Build it with `docker build --secret id=npm_token,env=NPM_TOKEN .`. Put `.env`, `.git` and key files into `.dockerignore`.

**Prove it:** build with a made-up value. `docker save <image> | tar xO | grep -ac <value>` gives 0.

Reference: [Docker: Build secrets](https://docs.docker.com/build/building/secrets/)

## Start a container with the fewest rights

With the default settings, a break of the app can write to its files and use many functions of the kernel.

**Incorrect (all rights, and the control of Docker):**

```yaml
services:
  app:
    image: example/app:1.4.0
    privileged: true
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
```

**Correct (no extra right, and only one folder to write):**

```yaml
services:
  app:
    image: example/app:1.4.0
    read_only: true
    tmpfs:
      - /tmp
    cap_drop: [ALL]
    security_opt: ["no-new-privileges=true"]
    mem_limit: 512m
    pids_limit: 200
```

In Kubernetes, the same settings are in `securityContext`: `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]` and `seccompProfile`. The level `restricted` of the namespace refuses a pod without most of them.

**Prove it:** `docker compose exec app touch /x` fails, and the tests of the app pass.

Reference: [OWASP: Docker Security](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)

## Also

- Scan the image that you release, after the build and again each week. New weaknesses appear in an old image.
- Bind a port for local work to `127.0.0.1`. Docker opens a port before the firewall of the host.
- The registry of the images is private, and only the pipeline can write to it.
