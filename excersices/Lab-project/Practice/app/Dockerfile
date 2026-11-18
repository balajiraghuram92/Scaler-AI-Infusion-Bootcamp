# Stage 1: build the React app into static files (dist/)
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Production build talks to the real API (mock off).
ENV VITE_USE_MOCK=false
RUN npm run build

# Stage 2: serve the static files with nginx, and forward /api/* to the api container
FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Files in /etc/nginx/templates/ get ${ENV_VARS} filled in when the container starts.
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
# Override at run time: docker run -e API_UPSTREAM=http://host.docker.internal:8000 ...
# On Azure Container Apps: the api app's internal URL, e.g. http://api
ENV API_UPSTREAM=http://api:8000
EXPOSE 80
