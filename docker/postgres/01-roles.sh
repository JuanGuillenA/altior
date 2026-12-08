#!/bin/sh
# Crea los roles y la base de datos de Altior la primera vez que arranca el contenedor de PostgreSQL.
# - altior_propietario: dueño del esquema y de las tablas; solo lo usa Flyway.
# - altior_app: lo usa la aplicación. No es superusuario, no salta RLS y no es dueño de nada.
# Las contraseñas llegan por variables de entorno y psql las inserta como literales (:'variable'),
# así nunca pasan por la interpretación del shell ni quedan escritas en un archivo.
set -eu

: "${ALTIOR_BD_PROPIETARIO_CONTRASENA:?Falta ALTIOR_BD_PROPIETARIO_CONTRASENA}"
: "${ALTIOR_BD_APP_CONTRASENA:?Falta ALTIOR_BD_APP_CONTRASENA}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
	-v contrasena_propietario="$ALTIOR_BD_PROPIETARIO_CONTRASENA" \
	-v contrasena_app="$ALTIOR_BD_APP_CONTRASENA" <<'SQL'
CREATE ROLE altior_propietario LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
	PASSWORD :'contrasena_propietario';
CREATE ROLE altior_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT
	PASSWORD :'contrasena_app';
CREATE DATABASE altior OWNER altior_propietario ENCODING 'UTF8' TEMPLATE template0;
REVOKE ALL ON DATABASE altior FROM PUBLIC;
GRANT CONNECT ON DATABASE altior TO altior_app;
SQL
