from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.waitlist_service import WaitlistService

waitlist_views = Blueprint("waitlist_views", __name__, url_prefix="/waitlist")


@waitlist_views.route("/")
@login_required
def list_waitlist():
    """List waitlist entries with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    priority = request.args.get('priority')
    instrument = request.args.get('instrument')
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')

    service = WaitlistService(db.session)
    offset = (page - 1) * per_page
    entries, total = service.list_waitlist_entries(
        limit=per_page,
        offset=offset,
        order_by_priority=True,
    )

    # Create a simple pagination-like object
    class SimplePagination:
        def __init__(self, items, total, page, per_page):
            self.items = items
            self.total = total
            self.page = page
            self.per_page = per_page
            self.pages = (total + per_page - 1) // per_page

        @property
        def has_prev(self):
            return self.page > 1

        @property
        def has_next(self):
            return self.page < self.pages

        @property
        def prev_num(self):
            return self.page - 1 if self.has_prev else None

        @property
        def next_num(self):
            return self.page + 1 if self.has_next else None

        def iter_pages(self, left_edge=2, left_current=2, right_current=5, right_edge=2):
            """Simple page iterator similar to Flask-SQLAlchemy pagination."""
            last = 0
            for num in range(1, self.pages + 1):
                if num <= left_edge or \
                   (num > self.page - left_current - 1 and num < self.page + right_current) or \
                   num > self.pages - right_edge:
                    if last + 1 != num:
                        yield None  # Ellipsis
                    yield num
                    last = num

    result = SimplePagination(entries, total, page, per_page)

    return render_template(
        "waitlist/list.html",
        waitlist=result.items,
        pagination=result,
        filters={
            'priority': priority,
            'instrument': instrument,
            'date_from': date_from,
            'date_to': date_to,
        }
    )


@waitlist_views.route("/<waitlist_id>/convert", methods=["POST"])
@login_required
def convert_to_enrollment(waitlist_id):
    """Convert waitlist entry to enrollment."""
    service = WaitlistService(db.session)
    try:
        service.convert_to_enrollment(waitlist_id, current_user.id)
        flash("Aluno convertido para matrícula com sucesso.", "success")
    except Exception as e:
        flash(f"Erro ao converter aluno para matrícula: {str(e)}", "error")

    return redirect(url_for("waitlist_views.list_waitlist"))


@waitlist_views.route("/<waitlist_id>/remove", methods=["POST"])
@login_required
def remove_from_waitlist(waitlist_id):
    """Remove entry from waitlist."""
    reason = request.form.get('reason', 'Removido pelo usuário')
    service = WaitlistService(db.session)
    try:
        service.cancel_waitlist_entry(waitlist_id, reason)
        flash("Aluno removido da lista de espera.", "success")
    except Exception as e:
        flash(f"Erro ao remover aluno da lista de espera: {str(e)}", "error")

    return redirect(url_for("waitlist_views.list_waitlist"))