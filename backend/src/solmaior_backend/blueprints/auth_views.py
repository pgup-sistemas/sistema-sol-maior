from __future__ import annotations

from datetime import datetime
import uuid
from urllib.parse import urlparse, urljoin

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from solmaior_backend.extensions import db, login_manager
from solmaior_backend.forms.auth import ForgotPasswordForm, LoginForm, ResetPasswordForm
from solmaior_backend.services.auth import AuthService
from solmaior_backend.api.schemas.auth import LoginRequest
from solmaior_backend.db.models.core import PasswordHistory, RefreshToken, User
from solmaior_backend.utils.email import EmailMessage, send_email


auth_views = Blueprint("auth_views", __name__, url_prefix="/auth")

_TOKEN_MAX_AGE_SECONDS = 60 * 60  # 1 hour


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    try:
        return db.session.query(User).options(db.joinedload(User.school)).get(uuid.UUID(user_id))
    except (ValueError, TypeError):
        return None


def _get_serializer() -> URLSafeTimedSerializer:
    secret_key = current_app.config["SECRET_KEY"]
    salt = "solmaior-password-reset"
    return URLSafeTimedSerializer(secret_key, salt=salt)


def _is_safe_redirect(target: str) -> bool:
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in {"http", "https"} and ref_url.netloc == test_url.netloc


@auth_views.route("/login", methods=["GET", "POST"])
def login() -> str:
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_views.index"))

    # Get schools for dropdown
    from solmaior_backend.db.models.core import School
    schools = db.session.query(School).order_by(School.name).all()

    form = LoginForm()
    if form.validate_on_submit():
        auth_service = AuthService(db.session)
        login_request = LoginRequest(
            email=form.email.data,
            password=form.password.data,
            tenant_code=form.tenant_code.data or None,
            remember_me=form.remember.data,
        )
        try:
            response = auth_service.login(
                login_request,
                ip_address=request.remote_addr,
                user_agent=request.headers.get("User-Agent"),
            )
        except ValueError as exc:
            current_app.logger.warning("Login failed: %s", exc)
            flash("Credenciais inválidas ou conta bloqueada.", "error")
            return render_template("auth/login.html", form=form, schools=schools)
        except Exception:  # pragma: no cover - unexpected errors
            current_app.logger.exception("Unexpected login failure")
            flash("Erro ao autenticar. Tente novamente.", "error")
            return render_template("auth/login.html", form=form, schools=schools)

        user = db.session.get(User, response.user.id)
        if not user:
            flash("Usuário não encontrado.", "error")
            return render_template("auth/login.html", form=form, schools=schools)

        login_user(user, remember=form.remember.data)
        session["access_token"] = response.access_token
        session["refresh_token"] = response.refresh_token
        session["school_id"] = str(response.school.id)
        session["tenant_code"] = response.school.tenant_code

        flash("Login realizado com sucesso!", "success")
        next_url = request.args.get("next")
        if next_url and _is_safe_redirect(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard_views.index"))

    return render_template("auth/login.html", form=form, schools=schools)


@auth_views.route("/logout", methods=["POST"])
@login_required
def logout() -> str:
    session.pop("access_token", None)
    session.pop("refresh_token", None)
    session.pop("school_id", None)
    session.pop("tenant_code", None)
    logout_user()
    flash("Sessão encerrada com sucesso.", "success")
    return redirect(url_for("auth_views.login"))


@auth_views.route("/forgot-password", methods=["GET", "POST"])
def forgot_password() -> str:
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_views.index"))

    form = ForgotPasswordForm()
    if form.validate_on_submit():
        auth_service = AuthService(db.session)
        user = (
            db.session.query(User)
            .filter(User.email == form.email.data)
            .one_or_none()
        )
        if not user or (form.tenant_code.data and user.school.tenant_code != form.tenant_code.data):
            flash("Se o e-mail existir, enviaremos instruções em instantes.", "info")
            return redirect(url_for("auth_views.login"))

        serializer = _get_serializer()
        token = serializer.dumps({"user_id": str(user.id), "school_id": str(user.school_id)})
        reset_url = url_for("auth_views.reset_password", token=token, _external=True)

        sender = current_app.config.get("EMAIL_DEFAULT_SENDER", "no-reply@solmaior.com")
        email_message = EmailMessage(
            subject="Redefinição de senha - Sol Maior",
            sender=sender,
            recipients=[user.email],
            body=(
                "Olá,\n\n"
                "Recebemos um pedido para redefinir a senha da sua conta no Sol Maior.\n"
                "Para continuar, acesse o link abaixo (válido por 1 hora):\n\n"
                f"{reset_url}\n\n"
                "Se você não solicitou essa alteração, ignore esta mensagem."
            ),
        )
        send_email(email_message)
        current_app.logger.info("Password reset e-mail queued for %s", user.email)
        flash("Enviamos as instruções para redefinir a senha (verifique o e-mail).", "success")
        return redirect(url_for("auth_views.login"))

    return render_template("auth/forgot_password.html", form=form)


@auth_views.route("/reset-password", methods=["GET", "POST"])
def reset_password() -> str:
    if current_user.is_authenticated:
        return redirect(url_for("dashboard_views.index"))

    token = request.args.get("token") or request.form.get("token")
    if not token:
        flash("Token de redefinição ausente ou inválido.", "error")
        return redirect(url_for("auth_views.forgot_password"))

    serializer = _get_serializer()
    try:
        data = serializer.loads(token, max_age=_TOKEN_MAX_AGE_SECONDS)
    except SignatureExpired:
        flash("Token expirado. Solicite uma nova redefinição.", "error")
        return redirect(url_for("auth_views.forgot_password"))
    except BadSignature:
        flash("Token inválido.", "error")
        return redirect(url_for("auth_views.forgot_password"))

    user = db.session.get(User, data.get("user_id"))
    if not user or str(user.school_id) != data.get("school_id"):
        flash("Token inválido.", "error")
        return redirect(url_for("auth_views.forgot_password"))

    form = ResetPasswordForm()
    form.token.data = token

    if form.validate_on_submit():
        auth_service = AuthService(db.session)
        new_password_hash = auth_service._hash_password(form.password.data)  # noqa: SLF001

        user.password_hash = new_password_hash
        user.password_changed_at = datetime.utcnow()
        user.must_change_password = False
        user.failed_login_attempts = 0
        user.locked_until = None

        password_history = PasswordHistory(user_id=user.id, password_hash=new_password_hash)
        db.session.add(password_history)

        refresh_tokens = (
            db.session.query(RefreshToken)
            .filter(RefreshToken.user_id == user.id, RefreshToken.is_revoked == False)  # noqa: E712
            .all()
        )
        for refresh_token in refresh_tokens:
            refresh_token.is_revoked = True
            refresh_token.revoked_at = datetime.utcnow()

        db.session.commit()
        flash("Senha redefinida com sucesso. Faça login novamente.", "success")
        return redirect(url_for("auth_views.login"))

    return render_template("auth/reset_password.html", form=form, token=token)
