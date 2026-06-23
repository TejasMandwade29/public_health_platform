FROM node:20-alpine

RUN apk add --no-cache curl

WORKDIR /app

# Expose Next.js development server port
EXPOSE 3000

# Set environment variable for Next.js to enable hot-reloading in Docker
ENV WATCHPACK_POLLING=true

# Copy package.json first to cache layers
COPY package.json* /app/

# Install dependencies if package.json is present
RUN if [ -f package.json ]; then npm install; fi

# Run the dev script (configured as a placeholder in package.json)
CMD ["npm", "run", "dev"]
