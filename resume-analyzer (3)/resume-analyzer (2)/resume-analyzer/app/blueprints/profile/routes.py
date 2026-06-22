from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.models.user import User
from app.models.analysis import Analysis
from app.blueprints.profile.forms import ProfileForm, ChangePasswordForm

profile_bp = Blueprint("profile", __name__, template_folder="../../templates/profile")


@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def view():
    profile_form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    if not profile_form.is_submitted():
        profile_form.full_name.data = current_user.full_name
        profile_form.email.data = current_user.email
        profile_form.job_title.data = current_user.job_title
        profile_form.bio.data = current_user.bio

    analysis_count = Analysis.query.filter_by(user_id=current_user.id).count()

    return render_template(
        "profile/profile.html",
        profile_form=profile_form,
        password_form=password_form,
        analysis_count=analysis_count,
    )


@profile_bp.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    profile_form = ProfileForm()
    password_form = ChangePasswordForm()

    if profile_form.validate_on_submit():
        new_email = profile_form.email.data.lower().strip()
        if new_email != current_user.email:
            existing = User.query.filter_by(email=new_email).first()
            if existing:
                flash("That email is already in use by another account.", "error")
                return redirect(url_for("profile.view"))
            current_user.email = new_email

        current_user.full_name = profile_form.full_name.data.strip()
        current_user.job_title = profile_form.job_title.data.strip() if profile_form.job_title.data else None
        current_user.bio = profile_form.bio.data.strip() if profile_form.bio.data else None
        db.session.commit()
        flash("Profile updated successfully.", "success")
    else:
        for field, errors in profile_form.errors.items():
            for err in errors:
                flash(f"{field}: {err}", "error")

    return redirect(url_for("profile.view"))


@profile_bp.route("/profile/change-password", methods=["POST"])
@login_required
def change_password():
    password_form = ChangePasswordForm()

    if password_form.validate_on_submit():
        if not current_user.check_password(password_form.current_password.data):
            flash("Current password is incorrect.", "error")
            return redirect(url_for("profile.view"))

        current_user.set_password(password_form.new_password.data)
        db.session.commit()
        flash("Password changed successfully.", "success")
    else:
        for field, errors in password_form.errors.items():
            for err in errors:
                flash(f"{field}: {err}", "error")

    return redirect(url_for("profile.view"))
