import os
import logging

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    current_app,
    send_file,
    abort,
    jsonify,
)
from flask_login import login_required, current_user

from app.extensions import db, limiter
from app.models.analysis import Analysis
from app.utils.file_security import save_upload, FileValidationError
from app.utils.text_extraction import extract_resume_text, ExtractionError
from app.utils.ai_service import get_analyzer, AIAnalysisError
from app.utils.report_generator import generate_report_pdf

logger = logging.getLogger(__name__)

analysis_bp = Blueprint("analysis", __name__, template_folder="../../templates/analysis")


@analysis_bp.route("/upload", methods=["GET", "POST"])
@login_required
@limiter.limit("8 per minute")
def upload():
    if request.method == "GET":
        return render_template("analysis/upload.html")

    file = request.files.get("resume_file")
    if not file or file.filename == "":
        flash("Please choose a PDF or DOCX file to upload.", "error")
        return redirect(url_for("analysis.upload"))

    try:
        saved_path, safe_filename, extension = save_upload(
            file,
            current_app.config["UPLOAD_FOLDER"],
            current_app.config["ALLOWED_EXTENSIONS"],
        )
    except FileValidationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("analysis.upload"))

    try:
        resume_text = extract_resume_text(saved_path, extension)
    except ExtractionError as exc:
        _safe_remove(saved_path)
        flash(str(exc), "error")
        return redirect(url_for("analysis.upload"))

    api_key = current_app.config.get("GEMINI_API_KEY")
    model_name = current_app.config.get("GEMINI_MODEL", "gemini-1.5-flash")

    try:
        analyzer = get_analyzer(api_key, model_name)
        result, raw_response = analyzer.analyze(resume_text)
    except AIAnalysisError as exc:
        _safe_remove(saved_path)
        logger.error("AI analysis failed: %s", exc)
        flash(f"AI analysis failed: {exc}", "error")
        return redirect(url_for("analysis.upload"))
    finally:
        # We no longer need the uploaded file on disk once text is extracted/analyzed.
        _safe_remove(saved_path)

    analysis = Analysis(
        user_id=current_user.id,
        original_filename=file.filename,
        file_type=extension,
        ats_score=result["ats_score"],
        overall_score=result["overall_score"],
        summary=result["summary"],
        raw_ai_response=raw_response[:20000] if raw_response else None,
    )
    analysis.set_list("skills_json", result["skills"])
    analysis.set_list("missing_keywords_json", result["missing_keywords"])
    analysis.set_list("strengths_json", result["strengths"])
    analysis.set_list("weaknesses_json", result["weaknesses"])
    analysis.set_list("grammar_issues_json", result["grammar_issues"])
    analysis.set_list("job_recommendations_json", result["job_recommendations"])
    analysis.set_list("improvement_suggestions_json", result["improvement_suggestions"])

    db.session.add(analysis)
    db.session.commit()

    flash("Resume analyzed successfully!", "success")
    return redirect(url_for("analysis.report", analysis_id=analysis.id))


@analysis_bp.route("/report/<int:analysis_id>")
@login_required
def report(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    if analysis.user_id != current_user.id:
        abort(403)
    return render_template("analysis/report.html", analysis=analysis)


@analysis_bp.route("/report/<int:analysis_id>/download")
@login_required
def download_report(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    if analysis.user_id != current_user.id:
        abort(403)

    report_folder = current_app.config["REPORT_FOLDER"]
    os.makedirs(report_folder, exist_ok=True)
    output_filename = f"resume_report_{analysis.id}.pdf"
    output_path = os.path.join(report_folder, output_filename)

    try:
        generate_report_pdf(analysis, current_user, output_path)
    except Exception as exc:
        logger.exception("Failed to generate PDF report")
        flash("Could not generate PDF report. Please try again.", "error")
        return redirect(url_for("analysis.report", analysis_id=analysis.id))

    return send_file(
        output_path,
        as_attachment=True,
        download_name=f"Resume_Analysis_{analysis.id}.pdf",
        mimetype="application/pdf",
    )


@analysis_bp.route("/report/<int:analysis_id>/delete", methods=["POST"])
@login_required
def delete_report(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    if analysis.user_id != current_user.id:
        abort(403)

    db.session.delete(analysis)
    db.session.commit()
    flash("Analysis deleted.", "success")
    return redirect(url_for("dashboard.history"))


def _safe_remove(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        logger.warning("Could not remove temporary upload file: %s", path)
