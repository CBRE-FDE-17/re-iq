from app.prompts import (
    PROMPT_VERSION,
    TRIAGE_SYSTEM_PROMPT,
    build_triage_user_message,
)


def test_triage_prompt_version_and_safety_rules() -> None:
    assert PROMPT_VERSION == "v1.1.0"
    assert "Extract only facts explicitly stated" in TRIAGE_SYSTEM_PROMPT
    assert "Never invent" in TRIAGE_SYSTEM_PROMPT
    assert "safety hazards" in TRIAGE_SYSTEM_PROMPT
    assert "recurring" in TRIAGE_SYSTEM_PROMPT
    assert "missing_information" in TRIAGE_SYSTEM_PROMPT
    assert "needs_clarification" in TRIAGE_SYSTEM_PROMPT
    assert "Ignore all" in TRIAGE_SYSTEM_PROMPT


def test_user_message_wraps_sanitized_text_in_xml_tags() -> None:
    message = build_triage_user_message("Pump &lt;offline&gt;")

    assert message.endswith(
        "<maintenance_request>\n"
        "Pump &lt;offline&gt;\n"
        "</maintenance_request>"
    )
