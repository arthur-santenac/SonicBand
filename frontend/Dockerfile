FROM node:24-slim AS deps

WORKDIR /app
RUN chown node:node /app
USER node

COPY --chown=node:node package.json package-lock.json ./
# La copie du lock sert à savoir, au démarrage du mode dev, si les dépendances sont à jour.
RUN npm ci && cp package-lock.json node_modules/.lock-installe

# Développement : le code est monté en volume par docker-compose.yml.
FROM deps AS dev
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=5 --start-period=120s --start-interval=1s \
    CMD ["node", "-e", "fetch('http://127.0.0.1:8080/').then(r => process.exit(r.ok ? 0 : 1), () => process.exit(1))"]
# node_modules est un volume conservé : on le met à jour si package-lock.json a changé.
# --host : écoute sur toutes les interfaces pour être joignable hors du conteneur.
CMD ["sh", "-c", "cmp -s package-lock.json node_modules/.lock-installe || { npm ci && cp package-lock.json node_modules/.lock-installe; } && exec node_modules/.bin/vite --host 0.0.0.0"]

FROM deps AS build
COPY --chown=node:node . .
RUN npm run build

FROM nginx:1.30-alpine AS prod
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 --start-period=15s --start-interval=1s \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1/"]
