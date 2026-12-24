FROM node:22-bookworm-slim
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 NODE_ENV=production
COPY . .
RUN npm ci --include=dev --legacy-peer-deps && ./node_modules/.bin/next build --webpack
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0"]
ENV PORT=8080
USER 1001
EXPOSE 8080
