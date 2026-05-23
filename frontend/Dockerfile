FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

EXPOSE 5173
# Vite dev server with HMR; proxies /api to the backend service (BACKEND_URL).
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
