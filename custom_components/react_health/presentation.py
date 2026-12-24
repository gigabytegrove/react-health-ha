"""Permanent medical notices and report presentation."""

from datetime import date
import math

NOTICE_VERSION = 1
NOTICE_KEY = "medical_notice_version"

SHORT_NOTICE = (
    "This application does not and will never replace a doctor. "
    "Always consult your physician."
)

MEDICAL_DISCLAIMER = (
    "React Health for Home Assistant is intended solely for "
    "informational and personal monitoring purposes.\n\n"
    "This application does not and will never replace a licensed "
    "physician, sleep specialist, respiratory therapist or other "
    "qualified healthcare professional.\n\n"
    "The measurements, classifications, summaries and notifications "
    "provided by this application do not constitute medical advice, "
    "diagnosis or treatment recommendations.\n\n"
    "Always consult your physician regarding your readings, symptoms, "
    "equipment settings and prescribed treatment. Never change "
    "prescribed therapy settings, discontinue treatment or delay "
    "seeking medical attention based on information provided by "
    "this application.\n\n"
    "Data may be incomplete, delayed, inaccurate or unavailable. "
    "A low AHI reading does not guarantee effective treatment or "
    "establish that a medical condition is controlled.\n\n"
    "This application is not a medical device, emergency monitoring "
    "system or substitute for professional medical care. Do not rely "
    "on it for medical alarms or safety-critical decisions.\n\n"
    "If you are experiencing a medical emergency, seek immediate "
    "medical assistance."
)


def notice_accepted(entry):
    return (
        entry.data.get(NOTICE_KEY) == NOTICE_VERSION
        or entry.options.get(NOTICE_KEY) == NOTICE_VERSION
    )


def valid_number(value):
    return (
        type(value) in (int, float)
        and 0 <= value <= 1e12
        and math.isfinite(value)
    )


def ahi_level(value):
    """Informational bands, not a medical risk assessment.

    The names match the usual adult AHI severity ranges, so a reading is not
    described as worse than a clinician would describe it.
    """
    if not valid_number(value):
        return None

    if value < 5:
        return "Low"

    if value < 15:
        return "Mild"

    if value < 30:
        return "Moderate"

    return "Severe"


def therapy_summary(value):
    level = ahi_level(value)

    if level is None:
        return None

    return (
        f"Reported AHI: {value:g} ({level} reading band). "
        "This describes detected breathing interruptions, "
        "not medical risk or treatment effectiveness. "
        "Always consult your physician."
    )


def format_duration(minutes):
    if not valid_number(minutes):
        return None

    hours, remainder = divmod(
        math.floor(minutes + 0.5),
        60,
    )

    return f"{hours} hr {remainder:02d} min"


def format_report_date(value):
    if not isinstance(value, str):
        return None

    try:
        return date.fromisoformat(value).strftime("%m-%d-%Y")
    except ValueError:
        return None
