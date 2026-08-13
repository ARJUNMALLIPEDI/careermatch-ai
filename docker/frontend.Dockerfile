# Multi-stage build: compile the Vite/React app, then serve the static
# output with nginx (which also reverse-proxies /api to the backend
# container -- see docker/nginx.conf). Built from the repo root (see
# docker-compose.yml's `context: ..`) so the build context matches the
# other two images consistently, even though this one only needs
# frontend/.
FROM node:20-slim AS build

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json* ./
# `npm ci` if a lockfile is present (reproducible), else fall back to
# `npm install` -- no package-lock.json is committed yet (see README),
# so this currently takes the install path; ci is preferred once one
# exists.
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY frontend .

# Baked in at build time (Vite inlines import.meta.env.* into the
# bundle) as a relative path so the built app works no matter which
# host port the frontend container is published on -- nginx.conf
# proxies this to the backend container.
ARG VITE_API_BASE_URL=/api
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

FROM nginx:1.27-alpine AS serve

COPY --from=build /app/dist /usr/share/nginx/html
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://localhost/ >/dev/null || exit 1
