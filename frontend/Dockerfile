FROM node:22-alpine AS build

WORKDIR /app

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
# Lockfile may be generated on Windows and omit Rollup's Linux native binary (npm optional-deps bug #4828)
RUN npm install --no-save --no-package-lock "@rollup/rollup-linux-x64-musl@$(node -p "require('rollup/package.json').version")"

COPY frontend/ ./
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.27-alpine AS runtime
COPY deploy/nginx/frontend-spa.conf /etc/nginx/conf.d/default.conf
RUN chmod 644 /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
