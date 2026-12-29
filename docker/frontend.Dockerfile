FROM node:22.22.1-bookworm-slim@sha256:4f77a690f2f8946ab16fe1e791a3ac0667ae1c3575c3e4d0d4589e9ed5bfaf3d AS build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
ENV HUSKY=0 NG_CLI_ANALYTICS=false NG_BUILD_MAX_WORKERS=2
# The fork's lockfile uses GitHub SSH URLs for three public repositories.
RUN git config --global url.https://github.com/.insteadOf ssh://git@github.com/
COPY frontend/package.json frontend/package-lock.json frontend/.npmrc ./
# The Git dependencies already contain their built assets. Skip their nested
# development installs' lifecycle hooks (including the obsolete libvips downloader).
RUN --mount=type=cache,target=/root/.npm npm_config_ignore_scripts=true npm ci --no-audit --no-fund
COPY local-ui/hands/package*.json hands/
RUN --mount=type=cache,target=/root/.npm npm ci --prefix hands --ignore-scripts --no-audit --no-fund

# Local entry point: keep the fork's pinned viewer, theme and build tooling
# without starting its cloud app, SSR, analytics or service worker.
COPY frontend/tsconfig.json frontend/LICENSE.md ./
COPY frontend/src/theme/ionic-variables.scss src/theme/
COPY frontend/src/assets/icons/logo.svg src/assets/
COPY local-ui/ ./
RUN ./node_modules/.bin/ng build

FROM nginx:1.28-alpine@sha256:a8b39bd9cf0f83869a2162827a0caf6137ddf759d50a171451b335cecc87d236
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/sign-translate/browser/ /usr/share/nginx/html/sign/translate/
COPY --from=build /app/LICENSE.md /app/dist/sign-translate/3rdpartylicenses.txt /usr/share/nginx/html/sign/translate/
