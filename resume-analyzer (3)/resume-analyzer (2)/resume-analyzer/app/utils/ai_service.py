"""
Google Gemini AI integration for resume analysis.

The API key is read exclusively from the GEMINI_API_KEY environment
variable (populated via .env through config.py / load_dotenv). It is
never hardcoded, logged, or returned to the client.
"""
import json
import re
import logging
import google.generativeai as genai

logger = logging.getLogger(__name__)


class AIAnalysisError(Exception):
    pass


ANALYSIS_PROMPT_TEMPLATE = """You are an expert ATS (Applicant Tracking System) resume reviewer and professional career coach.
Analyze the following resume text and return your evaluation as STRICT JSON ONLY — no markdown, no commentary,
no code fences, just a single valid JSON object matching exactly this schema:

{{
  "ats_score": <integer 0-100, how well this resume would pass automated ATS screening>,
  "overall_score": <integer 0-100, overall resume quality>,
  "summary": "<2-3 sentence overall summary of the resume>",
  "skills": ["<list of skills detected in the resume, technical and soft skills>"],
  "missing_keywords": ["<important industry/role keywords that are missing or underrepresented>"],
  "strengths": ["<specific strengths of this resume, as short bullet phrases>"],
  "weaknesses": ["<specific weaknesses, as short bullet phrases>"],
  "grammar_issues": ["<specific grammar, spelling, tense-consistency, or phrasing issues found; empty list if none found>"],
  "job_recommendations": ["<3-6 specific job titles/roles this resume is well suited for>"],
  "improvement_suggestions": ["<specific, actionable suggestions to improve the resume>"]
}}

Rules:
- Respond with ONLY the JSON object. Do not wrap it in markdown code fences.
- All scores must be integers between 0 and 100.
- All list fields must be arrays of strings, even if empty.
- Be specific and reference actual content from the resume where possible.
- Keep each bullet phrase concise (under 25 words).

Resume text to analyze:
\"\"\"
{resume_text}
\"\"\"
"""

REQUIRED_KEYS = [
    "ats_score",
    "overall_score",
    "summary",
    "skills",
    "missing_keywords",
    "strengths",
    "weaknesses",
    "grammar_issues",
    "job_recommendations",
    "improvement_suggestions",
]

LIST_KEYS = [
    "skills",
    "missing_keywords",
    "strengths",
    "weaknesses",
    "grammar_issues",
    "job_recommendations",
    "improvement_suggestions",
]


def _strip_code_fences(raw_text):
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _extract_json_object(raw_text):
    """Best-effort extraction of a JSON object from the model's raw text response."""
    cleaned = _strip_code_fences(raw_text)

    for candidate_text in (cleaned, _strip_trailing_commas(cleaned)):
        try:
            return json.loads(candidate_text)
        except json.JSONDecodeError:
            continue

    # Fallback: find the first { ... last } span
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        for candidate_text in (candidate, _strip_trailing_commas(candidate)):
            try:
                return json.loads(candidate_text)
            except json.JSONDecodeError:
                continue
        raise AIAnalysisError("AI response was not valid JSON even after cleanup.")

    raise AIAnalysisError("AI response did not contain a parseable JSON object.")


def _strip_trailing_commas(text):
    return re.sub(r",\s*([\]}])", r"\1", text)


def _coerce_score(value):
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        return 0
    return max(0, min(100, score))


def _normalize_result(data):
    normalized = {}
    for key in REQUIRED_KEYS:
        if key not in data:
            if key in ("ats_score", "overall_score"):
                normalized[key] = 0
            elif key == "summary":
                normalized[key] = ""
            else:
                normalized[key] = []
            continue
        normalized[key] = data[key]

    normalized["ats_score"] = _coerce_score(normalized["ats_score"])
    normalized["overall_score"] = _coerce_score(normalized["overall_score"])
    normalized["summary"] = str(normalized.get("summary") or "").strip()

    for key in LIST_KEYS:
        val = normalized.get(key)
        if not isinstance(val, list):
            normalized[key] = [str(val)] if val else []
        else:
            normalized[key] = [str(item).strip() for item in val if str(item).strip()]

    return normalized


class GeminiResumeAnalyzer:
    def __init__(self, api_key, model_name="gemini-1.5-flash"):
        if not api_key:
            raise AIAnalysisError(
                "GEMINI_API_KEY is not configured. Add it to your .env file."
            )
        self.api_key = api_key
        self.model_name = model_name
        genai.configure(api_key=self.api_key)
        self._model = genai.GenerativeModel(self.model_name)

    def analyze(self, resume_text):
        if not resume_text or not resume_text.strip():
            raise AIAnalysisError("No resume text available to analyze.")

        # Cap input length to keep request reasonable / within token limits
        truncated_text = resume_text.strip()[:18000]
        prompt = ANALYSIS_PROMPT_TEMPLATE.format(resume_text=truncated_text)

        try:
            response = self._model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.4,
                    max_output_tokens=4096,
                    # Ask Gemini natively for JSON output. This avoids markdown
                    # fences / commentary entirely on models that support it.
                    response_mime_type="application/json",
                ),
            )
        except Exception as exc:
            logger.exception("Gemini API call failed")
            raise AIAnalysisError(f"AI service request failed: {exc}")

        self._check_response_health(response)

        raw_text = self._safe_extract_text(response)
        if not raw_text or not raw_text.strip():
            raise AIAnalysisError("AI service returned an empty response.")

        try:
            raw_data = _extract_json_object(raw_text)
        except AIAnalysisError:
            logger.error("Gemini returned unparseable content: %r", raw_text[:2000])
            raise

        return _normalize_result(raw_data), raw_text

    @staticmethod
    def _safe_extract_text(response):
        """response.text raises if there are zero candidates/parts (e.g. safety
        block) instead of returning None, so we extract defensively."""
        try:
            return response.text
        except Exception:
            try:
                candidates = getattr(response, "candidates", None) or []
                parts_text = []
                for cand in candidates:
                    content = getattr(cand, "content", None)
                    for part in getattr(content, "parts", []) or []:
                        if getattr(part, "text", None):
                            parts_text.append(part.text)
                return "".join(parts_text)
            except Exception:
                return ""

    @staticmethod
    def _check_response_health(response):
        """Surface the real reason generation failed (safety block, truncation,
        recitation, etc.) instead of a generic 'not parseable JSON' error."""
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            feedback = getattr(response, "prompt_feedback", None)
            block_reason = getattr(feedback, "block_reason", None) if feedback else None
            if block_reason:
                raise AIAnalysisError(
                    f"The AI declined to process this resume (reason: {block_reason}). "
                    "Try removing unusual formatting or personal identifiers and retry."
                )
            raise AIAnalysisError("AI service returned no candidates in its response.")

        finish_reason = getattr(candidates[0], "finish_reason", None)
        # finish_reason: 1=STOP (normal), 2=MAX_TOKENS, 3=SAFETY, 4=RECITATION, 5=OTHER
        finish_name = getattr(finish_reason, "name", str(finish_reason))
        if finish_name == "MAX_TOKENS":
            raise AIAnalysisError(
                "The AI response was cut off before finishing. Try again, or shorten the resume."
            )
        if finish_name == "SAFETY":
            raise AIAnalysisError(
                "The AI flagged this content and could not complete the analysis."
            )
        if finish_name == "RECITATION":
            raise AIAnalysisError(
                "The AI declined to respond due to content recitation concerns. Try again."
            )


def get_analyzer(api_key, model_name):
    return GeminiResumeAnalyzer(api_key=api_key, model_name=model_name)
