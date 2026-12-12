import hmac
import os
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_session import Session
from redis import Redis
from authlib.integrations.flask_client import OAuth


BACKCHANNEL_ENDPOINTS = (
    "token_endpoint",
    "jwks_uri",
    "userinfo_endpoint",
    "introspection_endpoint",
    "revocation_endpoint",
)


def create_app(test_config=None):
    app = Flask(__name__)
    secret_key = os.environ.get("FLASK_SECRET_KEY")
    if test_config:
        secret_key = test_config.get("SECRET_KEY", secret_key)
    if not secret_key:
        raise RuntimeError("Define FLASK_SECRET_KEY antes de iniciar la aplicación.")
    if not (test_config and test_config.get("TESTING")) and (
        len(secret_key) < 64 or secret_key == "replace-this-with-a-random-secret"
    ):
        raise RuntimeError(
            "FLASK_SECRET_KEY debe contener al menos 64 caracteres aleatorios."
        )

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        SESSION_TYPE=os.environ.get("SESSION_TYPE", "redis"),
        SESSION_REDIS=Redis.from_url(
            os.environ.get("REDIS_URL", "redis://redis:6379/0")
        ),
        SESSION_PERMANENT=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower()
        == "true",
        KEYCLOAK_REALM=os.environ.get("KEYCLOAK_REALM", "curso"),
        KEYCLOAK_PUBLIC_URL=os.environ.get(
            "KEYCLOAK_PUBLIC_URL", "http://localhost:8080"
        ).rstrip("/"),
        KEYCLOAK_INTERNAL_URL=os.environ.get(
            "KEYCLOAK_INTERNAL_URL", "http://keycloak:8080"
        ).rstrip("/"),
        KEYCLOAK_CLIENT_ID=os.environ.get("KEYCLOAK_CLIENT_ID", "flask-demo"),
    )
    if test_config:
        app.config.update(test_config)

    Session(app)

    oauth = OAuth(app)
    issuer_path = f"/realms/{app.config['KEYCLOAK_REALM']}"
    oauth.register(
        name="keycloak",
        client_id=app.config["KEYCLOAK_CLIENT_ID"],
        server_metadata_url=(
            f"{app.config['KEYCLOAK_INTERNAL_URL']}{issuer_path}"
            "/.well-known/openid-configuration"
        ),
        client_kwargs={
            "scope": "openid profile email",
            "code_challenge_method": "S256",
            "token_endpoint_auth_method": "none",
        },
    )
    app.extensions["oauth"] = oauth

    def prepare_keycloak_metadata(client):
        metadata = client.load_server_metadata()
        public_url = current_app.config["KEYCLOAK_PUBLIC_URL"]
        internal_url = current_app.config["KEYCLOAK_INTERNAL_URL"]

        for endpoint in BACKCHANNEL_ENDPOINTS:
            endpoint_url = metadata.get(endpoint)
            if endpoint_url:
                parsed_endpoint = urlparse(endpoint_url)
                parsed_public = urlparse(public_url)
                if (
                    parsed_endpoint.scheme == parsed_public.scheme
                    and parsed_endpoint.netloc == parsed_public.netloc
                ):
                    metadata[endpoint] = internal_url + endpoint_url[len(public_url) :]
        return metadata

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user"):
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    def role_required(role):
        def decorator(view):
            @wraps(view)
            @login_required
            def wrapped(*args, **kwargs):
                if role not in session["user"].get("roles", []):
                    abort(403)
                return view(*args, **kwargs)

            return wrapped

        return decorator

    @app.before_request
    def ensure_csrf_token():
        session.setdefault("csrf_token", os.urandom(32).hex())

    @app.context_processor
    def template_context():
        return {
            "current_user": session.get("user"),
            "csrf_token": session.get("csrf_token", ""),
        }

    @app.get("/")
    def home():
        return render_template("home.html")

    @app.get("/auth/login")
    def login():
        client = oauth.create_client("keycloak")
        prepare_keycloak_metadata(client)
        return client.authorize_redirect(url_for("auth_callback", _external=True))

    @app.get("/auth/callback")
    def auth_callback():
        client = oauth.create_client("keycloak")
        prepare_keycloak_metadata(client)
        token = client.authorize_access_token()
        claims = token["userinfo"]
        realm_roles = claims.get("realm_access", {}).get("roles", [])

        user = {
            "subject": claims["sub"],
            "username": claims.get("preferred_username", claims.get("email", "")),
            "name": claims.get("name", claims.get("preferred_username", "Usuario")),
            "email": claims.get("email", ""),
            "roles": realm_roles,
        }
        id_token = token["id_token"]

        session.clear()
        current_app.session_interface.regenerate(session)
        session["user"] = user
        session["id_token"] = id_token
        session["csrf_token"] = os.urandom(32).hex()
        flash("Has iniciado sesión correctamente.", "success")
        return redirect(url_for("private_area"))

    @app.post("/auth/logout")
    @login_required
    def logout():
        submitted_token = request.form.get("csrf_token", "")
        expected_token = session.get("csrf_token", "")
        if not expected_token or not hmac.compare_digest(submitted_token, expected_token):
            abort(400)

        client = oauth.create_client("keycloak")
        prepare_keycloak_metadata(client)
        id_token = session.pop("id_token")
        session.pop("user", None)
        session.pop("csrf_token", None)
        return client.logout_redirect(
            post_logout_redirect_uri=url_for("logout_callback", _external=True),
            id_token_hint=id_token,
            client_id=current_app.config["KEYCLOAK_CLIENT_ID"],
        )

    @app.get("/auth/logout/callback")
    def logout_callback():
        client = oauth.create_client("keycloak")
        client.validate_logout_response()
        session.clear()
        current_app.session_interface.regenerate(session)
        flash("La sesión de Keycloak se cerró correctamente.", "success")
        return redirect(url_for("home"))

    @app.get("/area-privada")
    @login_required
    def private_area():
        return render_template("private.html")

    @app.get("/administracion")
    @role_required("admin")
    def administration():
        return render_template("admin.html")

    return app
