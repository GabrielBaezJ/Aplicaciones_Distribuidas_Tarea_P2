# Demo de autenticación y roles con Keycloak

Aplicación web de ejemplo que permite iniciar y cerrar sesión con **Keycloak**,
protege una página para usuarios autenticados y limita el panel de administración
al rol `admin`. Flask realiza el flujo OpenID Connect; Keycloak administra las
cuentas y roles.

## Tecnologías

- Python 3.12 y Flask para la aplicación web.
- Authlib como cliente OpenID Connect.
- Keycloak 26.8.2 como proveedor de identidad.
- Redis y Flask-Session para guardar sesiones en el servidor.
- Docker Compose para levantar los tres servicios.
- PKCE con S256 para proteger el flujo de autorización del cliente público.

## Requisitos

- Docker Desktop instalado y en ejecución, con Docker Compose.
- Puertos `5000` y `8080` libres.

## Configuración y ejecución con Docker

1. Clona el repositorio y entra en su carpeta:

   ```sh
   git clone <URL_DEL_REPOSITORIO>
   cd keycloak-role-demo
   ```

2. Crea el archivo local de variables de entorno:

   En PowerShell:

   ```powershell
   Copy-Item .env.example .env
   $secret = python -c "import secrets; print(secrets.token_hex(32))"
   (Get-Content .env) -replace '^FLASK_SECRET_KEY=.*$', "FLASK_SECRET_KEY=$secret" |
     Set-Content .env
   ```

   En macOS o Linux:

   ```sh
   cp .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Copia el valor generado y reemplaza `FLASK_SECRET_KEY` en `.env`. Este archivo
   está excluido de Git.

3. Construye y levanta la aplicación:

   ```sh
   docker compose up --build
   ```

   La primera ejecución descarga las imágenes. La aplicación espera a que el
   realm de Keycloak esté listo antes de iniciar el servidor web.

4. Abre <http://localhost:5000>. Keycloak estará disponible en
   <http://localhost:8080>.

Para detener los servicios, pulsa `Ctrl+C` y ejecuta:

```sh
docker compose down
```

Los datos de Keycloak y las sesiones se conservan en volúmenes de Docker. Para
reiniciar desde cero, se pueden borrar deliberadamente con
`docker compose down -v`; esto elimina las cuentas y datos locales del demo.

## Cuentas y roles de demostración

El realm `curso` se importa automáticamente al iniciar Keycloak por primera
vez. Incluye estas cuentas locales de **solo demostración**:

| Usuario | Contraseña | Roles | Acceso |
|---|---|---|---|
| `estudiante` | `EstudianteDemo2026!` | `user` | Área privada |
| `administrador` | `AdministradorDemo2026!` | `user`, `admin` | Área privada y administración |

Flujo recomendado para comprobar la autorización:

1. Entra como `estudiante` y abre el área privada.
2. Comprueba que el enlace de administración no aparece. Si se visita
   `/administracion` directamente, la aplicación responde `403 Forbidden`.
3. Cierra sesión e inicia con `administrador`; el panel protegido estará
   disponible.

Las contraseñas incluidas son públicas y existen solo para facilitar la prueba
local. **No uses esta configuración ni estas cuentas en producción.** Cambia las
cuentas, credenciales, hostname, HTTPS y configuración de seguridad para un
despliegue real.

## Capturas de pantalla

Las capturas de la ejecución local se guardan en `screenshots/`:

![Página inicial de la aplicación](screenshots/inicio.png)

![Página principal con una sesión autenticada](screenshots/sesion-activa.png)

![Formulario de inicio de sesión de Keycloak](screenshots/login-keycloak.png)

La segunda imagen muestra la aplicación con el usuario `estudiante` autenticado.
Para documentar también las rutas protegidas durante una demostración, abre
`/area-privada` y luego `/administracion` con la cuenta `administrador`. La cuenta
`estudiante` debe recibir un `403 Forbidden` en `/administracion`. No publiques
cookies, tokens ni datos personales en capturas adicionales.

## Pruebas

Las pruebas unitarias revisan el acceso anónimo, el acceso autenticado y la
restricción por rol:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Rutas principales

| Ruta | Acceso |
|---|---|
| `/` | Público |
| `/auth/login` | Inicia el flujo de Keycloak |
| `/auth/logout` | Cierre de sesión por formulario POST |
| `/area-privada` | Requiere usuario autenticado |
| `/administracion` | Requiere el rol `admin` |

## Publicación en GitHub

Después de revisar el proyecto, crea un repositorio público llamado
`keycloak-role-demo` y publica el contenido de esta carpeta. No incluyas `.env`,
tokens, contraseñas personales ni archivos de configuración de producción.

## Referencias

- [Keycloak: ejecutar en contenedores](https://www.keycloak.org/server/containers)
- [Keycloak: guía de administración](https://www.keycloak.org/docs/latest/server_admin/)
- [Authlib: integración Flask y cliente OIDC](https://docs.authlib.org/en/latest/oauth2/client/web/flask.html)
- [Authlib: PKCE para clientes web](https://docs.authlib.org/en/latest/oauth2/client/web/index.html)
- [Flask-Session](https://flask-session.readthedocs.io/)
