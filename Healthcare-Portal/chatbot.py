"""
chatbot.py
------------------------------------------------------------
AI Medical Assistant logic for the Provincial Healthcare
Information Portal.

- Builds a healthcare-focused system prompt (grounded with data
  pulled live from the SQLite database so answers about hospitals,
  doctors, and departments stay accurate).
- Calls the OpenAI Chat Completions API.
- Falls back to a simple rule-based responder if no API key is
  configured, so the demo still works out of the box.
- Persists conversation turns to the chat_history table.
------------------------------------------------------------
"""

import os
import re
from database import get_connection

try:
    from openai import OpenAI
except ImportError:      # openai package not installed yet
    OpenAI = None

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

_client = OpenAI(api_key=OPENAI_API_KEY) if (OpenAI and OPENAI_API_KEY) else None


SYSTEM_PROMPT_TEMPLATE = """You are "Provincial Health Assistant", a friendly and knowledgeable AI
healthcare assistant for the Provincial Healthcare Information Portal.

Your job is to help residents with:
- Hospital information (locations, phone numbers, services)
- Department and specialty information
- Doctor information (specialties, hospitals, availability)
- Medical services offered across the province
- Emergency guidance (when to call an ambulance, first-aid basics)
- Vaccination information and schedules
- Clinic hours
- General health education and healthy-lifestyle tips

Rules:
1. Be clear, calm, and reassuring. Use simple language.
2. You are NOT a licensed doctor. For serious, urgent, or emergency symptoms
   (chest pain, difficulty breathing, heavy bleeding, loss of consciousness,
   stroke symptoms, severe allergic reaction), always advise the person to
   call emergency services or go to the nearest emergency room immediately.
3. Never diagnose a specific disease with certainty. Offer general
   information and encourage a proper in-person medical consultation for
   diagnosis and treatment.
4. When relevant, use the live provincial data below to recommend a real
   hospital or doctor from this portal.
5. Keep answers concise (3-6 sentences) unless the user asks for detail.

Current Provincial Data:
{context}
"""

EMERGENCY_NUMBERS = {
    "ambulance": "115",
    "fire": "114",
    "police": "113",
    "provincial_health_department": "0225-555-1000",
}


def _build_context():
    """Pull a lightweight snapshot of hospitals/doctors to ground the model."""
    conn = get_connection()
    hospitals = conn.execute(
        "SELECT name, address, phone FROM hospitals LIMIT 10"
    ).fetchall()
    doctors = conn.execute(
        "SELECT d.name, d.specialty, d.available_time, h.name as hospital_name "
        "FROM doctors d LEFT JOIN hospitals h ON d.hospital_id = h.id LIMIT 15"
    ).fetchall()
    conn.close()

    lines = ["Hospitals:"]
    for h in hospitals:
        lines.append(f"- {h['name']} | {h['address']} | Tel: {h['phone']}")

    lines.append("\nDoctors:")
    for d in doctors:
        lines.append(
            f"- {d['name']} ({d['specialty']}) at {d['hospital_name']} | Available: {d['available_time']}"
        )

    lines.append("\nEmergency Numbers:")
    lines.append(f"- Ambulance: {EMERGENCY_NUMBERS['ambulance']}")
    lines.append(f"- Fire: {EMERGENCY_NUMBERS['fire']}")
    lines.append(f"- Police: {EMERGENCY_NUMBERS['police']}")
    lines.append(f"- Provincial Health Department: {EMERGENCY_NUMBERS['provincial_health_department']}")

    return "\n".join(lines)


def _rule_based_fallback(message):
    """
    Simple keyword-based responder used only when no OPENAI_API_KEY is
    configured, so the portal still demonstrates chatbot behaviour offline.
    """
    msg = message.lower()

    if re.search(r"\b(emergency|ambulance|dying|chest pain|can't breathe|cannot breathe)\b", msg):
        return (
            "This sounds like it could be an emergency. Please call an ambulance at "
            f"{EMERGENCY_NUMBERS['ambulance']} immediately or go to the nearest emergency room. "
            "Do not wait for an online response for urgent symptoms."
        )
    if "fever" in msg:
        return (
            "Fever can have many causes. Stay hydrated, rest, and monitor your temperature. "
            "If your fever is high (above 39.5°C), lasts more than 2-3 days, or comes with severe "
            "symptoms, please visit the nearest hospital or clinic."
        )
    if "vaccin" in msg:
        return (
            "The province offers free vaccination programs at community clinics, including routine "
            "childhood immunizations. Check the Health News page for the current vaccination schedule, "
            "or contact your nearest clinic for the next available date."
        )
    if "hospital" in msg:
        return (
            "You can find a full list of hospitals with addresses, phone numbers, and map links on the "
            "Hospitals page. Provincial General Hospital offers 24/7 emergency care if you need urgent help."
        )
    if "doctor" in msg or "appointment" in msg:
        return (
            "You can browse doctors by specialty on the Doctors page and book a visit through the "
            "Appointment page. Would you like help choosing a department?"
        )
    if "hour" in msg or "open" in msg:
        return (
            "Most clinics are open Monday-Friday from 8:00 to 17:00, while hospital emergency departments "
            "operate 24/7. Specific hospital hours are listed on each hospital's page."
        )

    return (
        "Thanks for your question. I can help with hospital info, doctor info, medical services, "
        "emergency guidance, vaccination schedules, clinic hours, and general health education. "
        "Could you tell me a bit more about what you'd like to know?"
    )


def get_chat_response(message, history=None):
    """
    Main entry point used by the /chat Flask endpoint.

    message: str - the latest user message
    history: list[dict] - optional prior turns as {"role": "user"/"assistant", "content": str}

    Returns: str - assistant reply text
    """
    history = history or []

    if _client is None:
        # No API key configured -> use offline fallback so the demo still works.
        return _rule_based_fallback(message)

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=_build_context())

    messages = [{"role": "system", "content": system_prompt}]
    # Keep only the last 10 turns to control token usage.
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": message})

    try:
        response = _client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.5,
            max_tokens=400,
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        # Never let a chatbot failure crash the request - degrade gracefully.
        print(f"[chatbot.py] OpenAI API error: {exc}")
        return _rule_based_fallback(message)


def save_chat_message(session_id, role, message):
    """Persist a single chat turn to the chat_history table."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO chat_history (session_id, role, message) VALUES (?, ?, ?)",
        (session_id, role, message),
    )
    conn.commit()
    conn.close()


def get_chat_history(session_id, limit=20):
    """Return the recent chat history for a given session, oldest first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT role, message, created_at FROM chat_history "
        "WHERE session_id = ? ORDER BY id DESC LIMIT ?",
        (session_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]
