FROM node:18-alpine
WORKDIR /app
# Copy package.json and package-lock.json (this repo uses npm lockfile)
COPY package.json package-lock.json /app/
RUN npm ci --production=false
COPY . /app
EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]
