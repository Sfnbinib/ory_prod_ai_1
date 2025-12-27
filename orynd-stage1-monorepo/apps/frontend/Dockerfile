
FROM node:20-alpine

WORKDIR /app
COPY apps/frontend /app/apps/frontend
WORKDIR /app/apps/frontend

ENV NEXT_TELEMETRY_DISABLED=1
RUN npm install --legacy-peer-deps
EXPOSE 3000
CMD ["npm", "run", "dev"]
