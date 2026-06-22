import json
from datetime import datetime
from app.extensions import db


class Analysis(db.Model):
    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    original_filename = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)

    # Core scores
    ats_score = db.Column(db.Integer, default=0)
    overall_score = db.Column(db.Integer, default=0)

    # JSON-encoded text fields (lists / nested structures)
    skills_json = db.Column(db.Text, default="[]")
    missing_keywords_json = db.Column(db.Text, default="[]")
    strengths_json = db.Column(db.Text, default="[]")
    weaknesses_json = db.Column(db.Text, default="[]")
    grammar_issues_json = db.Column(db.Text, default="[]")
    job_recommendations_json = db.Column(db.Text, default="[]")
    improvement_suggestions_json = db.Column(db.Text, default="[]")

    summary = db.Column(db.Text, nullable=True)
    raw_ai_response = db.Column(db.Text, nullable=True)  # full JSON, for debugging/report regen

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    # ---- Helpers to (de)serialize JSON list fields ----
    def set_list(self, field_name, value_list):
        setattr(self, field_name, json.dumps(value_list or []))

    def get_list(self, field_name):
        raw = getattr(self, field_name) or "[]"
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return []

    @property
    def skills(self):
        return self.get_list("skills_json")

    @property
    def missing_keywords(self):
        return self.get_list("missing_keywords_json")

    @property
    def strengths(self):
        return self.get_list("strengths_json")

    @property
    def weaknesses(self):
        return self.get_list("weaknesses_json")

    @property
    def grammar_issues(self):
        return self.get_list("grammar_issues_json")

    @property
    def job_recommendations(self):
        return self.get_list("job_recommendations_json")

    @property
    def improvement_suggestions(self):
        return self.get_list("improvement_suggestions_json")

    def to_dict(self):
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "file_type": self.file_type,
            "ats_score": self.ats_score,
            "overall_score": self.overall_score,
            "skills": self.skills,
            "missing_keywords": self.missing_keywords,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "grammar_issues": self.grammar_issues,
            "job_recommendations": self.job_recommendations,
            "improvement_suggestions": self.improvement_suggestions,
            "summary": self.summary,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else None,
        }

    def __repr__(self):
        return f"<Analysis {self.id} user={self.user_id} score={self.overall_score}>"
