FROM node:24-slim

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 8080
# --host : écoute sur toutes les interfaces pour être joignable hors du conteneur
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
