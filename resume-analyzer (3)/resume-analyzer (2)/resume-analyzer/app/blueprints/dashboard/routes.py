from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.models.analysis import Analysis

dashboard_bp = Blueprint("dashboard", __name__, template_folder="../../templates/dashboard")


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    recent_analyses = (
        Analysis.query.filter_by(user_id=current_user.id)
        .order_by(Analysis.created_at.desc())
        .limit(5)
        .all()
    )
    total_count = Analysis.query.filter_by(user_id=current_user.id).count()

    avg_overall = 0
    avg_ats = 0
    if total_count:
        all_analyses = Analysis.query.filter_by(user_id=current_user.id).all()
        avg_overall = round(sum(a.overall_score for a in all_analyses) / total_count)
        avg_ats = round(sum(a.ats_score for a in all_analyses) / total_count)

    return render_template(
        "dashboard/index.html",
        recent_analyses=recent_analyses,
        total_count=total_count,
        avg_overall=avg_overall,
        avg_ats=avg_ats,
    )


@dashboard_bp.route("/history")
@login_required
def history():
    page = 1
    from flask import request

    page = request.args.get("page", 1, type=int)
    pagination = (
        Analysis.query.filter_by(user_id=current_user.id)
        .order_by(Analysis.created_at.desc())
        .paginate(page=page, per_page=8, error_out=False)
    )
    return render_template("dashboard/history.html", pagination=pagination)
