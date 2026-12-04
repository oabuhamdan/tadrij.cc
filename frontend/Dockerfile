# syntax=docker/dockerfile:1
# The Tadrij web image (spec feature 4 "Web image"): the Vite build served by unprivileged
# nginx, which proxies /api/ to the API. Headers and limits are rendered from the environment
# at start (nginx/entrypoint.sh), so one image serves any media host.

FROM node:22-alpine AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN node_modules/.bin/vite build

FROM nginxinc/nginx-unprivileged:1.30-alpine
COPY --chmod=0555 nginx/entrypoint.sh nginx/security-headers.sh /etc/tadrij/
COPY --chmod=0444 nginx/nginx.conf.template /etc/tadrij/
COPY --from=build /src/dist /usr/share/nginx/html
ENV MAX_REQUEST_BYTES=1048576 API_UPSTREAM=api:8000 DNS_RESOLVER=127.0.0.11
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=4s --start-period=5s --retries=3 \
  CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/index.html"]
ENTRYPOINT ["/etc/tadrij/entrypoint.sh"]
CMD ["nginx", "-c", "/tmp/nginx/nginx.conf", "-g", "daemon off;"]
