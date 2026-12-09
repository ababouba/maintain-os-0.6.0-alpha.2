# Development/demo image only. Production images require a separate hardening review.
FROM node:22-alpine
WORKDIR /app
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY . .
EXPOSE 3000
CMD ["sh", "-c", "npm run db:push && npm run dev -- --hostname 0.0.0.0"]
