# Etapa 1: compilar la aplicación con Node 26 LTS
FROM node:26.14.0-alpine AS construccion
WORKDIR /app
COPY package.json package-lock.json .npmrc ./
RUN npm ci
COPY . .
RUN npm run build

# Etapa 2: servir los archivos estáticos con nginx, sin privilegios de administrador
FROM nginx:1.30.8-alpine
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY nginx/cabeceras-seguridad.conf /etc/nginx/cabeceras-seguridad.conf
COPY --from=construccion /app/dist /usr/share/nginx/html
USER nginx
EXPOSE 8080
ENTRYPOINT ["nginx", "-g", "daemon off;"]
