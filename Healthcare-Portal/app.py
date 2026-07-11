"""
app.py
------------------------------------------------------------
Main Flask application for the Provincial Healthcare
Information Portal.

Routes:
  Pages:      /, /hospitals, /doctors, /services, /appointment,
              /chatbot, /contact, /news, /admin
  Public API: GET  /api/hospitals
              GET  /api/hospitals/<id>
              GET  /api/doctors
              GET  /api/news
              GET  /api/news/<id>
              GET  /api/search?q=
              POST /api/appointment
              POST /chat
  Admin API:  GET/POST/DELETE endpoints for managing
              hospitals, doctors, appointments, news
------------------------------------------------------------
"""

import os
import uuid
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS

from database import init_db, get_connection, rows_to_list, dict_from_row
from chatbot import get_chat_response, save_chat_message, get_chat_history

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
CORS(app)

# Initialize the database (creates tables + seed data on first run)
init_db()


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def get_session_id():
    """Ensure every visitor has a stable chatbot session id."""
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


# ------------------------------------------------------------------
# Page Routes
# ------------------------------------------------------------------
@app.route("/")
def index():
    conn = get_connection()
    hospitals = rows_to_list(conn.execute(
        "SELECT * FROM hospitals ORDER BY rating DESC LIMIT 4"
    ).fetchall())
    news = rows_to_list(conn.execute(
        "SELECT * FROM news ORDER BY published_date DESC LIMIT 3"
    ).fetchall())
    stats = {
        "hospitals": conn.execute("SELECT COUNT(*) c FROM hospitals").fetchone()["c"],
        "doctors": conn.execute("SELECT COUNT(*) c FROM doctors").fetchone()["c"],
        "patients_served": 128450,
        "emergency_centers": 6,
    }
    conn.close()
    return render_template("index.html", hospitals=hospitals, news=news, stats=stats)


@app.route("/hospitals")
def hospitals_page():
    conn = get_connection()
    hospitals = rows_to_list(conn.execute("SELECT * FROM hospitals").fetchall())
    conn.close()
    return render_template("hospitals.html", hospitals=hospitals)


@app.route("/doctors")
def doctors_page():
    conn = get_connection()
    doctors = rows_to_list(conn.execute(
        "SELECT d.*, h.name as hospital_name FROM doctors d "
        "LEFT JOIN hospitals h ON d.hospital_id = h.id"
    ).fetchall())
    conn.close()
    return render_template("doctors.html", doctors=doctors)


@app.route("/services")
def services_page():
    return render_template("services.html")


@app.route("/appointment")
def appointment_page():
    conn = get_connection()
    hospitals = rows_to_list(conn.execute("SELECT id, name FROM hospitals").fetchall())
    doctors = rows_to_list(conn.execute(
        "SELECT d.id, d.name, d.specialty, d.hospital_id FROM doctors d"
    ).fetchall())
    conn.close()
    return render_template("appointment.html", hospitals=hospitals, doctors=doctors)


@app.route("/chatbot")
def chatbot_page():
    get_session_id()
    return render_template("chatbot.html")


@app.route("/contact")
def contact_page():
    return render_template("contact.html")


@app.route("/news")
def news_page():
    conn = get_connection()
    news = rows_to_list(conn.execute(
        "SELECT * FROM news ORDER BY published_date DESC"
    ).fetchall())
    conn.close()
    return render_template("news.html", news=news)


@app.route("/admin")
def admin_page():
    conn = get_connection()
    hospitals = rows_to_list(conn.execute("SELECT * FROM hospitals").fetchall())
    doctors = rows_to_list(conn.execute("SELECT * FROM doctors").fetchall())
    appointments = rows_to_list(conn.execute(
        "SELECT * FROM appointments ORDER BY created_at DESC"
    ).fetchall())
    news = rows_to_list(conn.execute("SELECT * FROM news ORDER BY published_date DESC").fetchall())
    conn.close()
    return render_template(
        "admin.html", hospitals=hospitals, doctors=doctors,
        appointments=appointments, news=news
    )


# ------------------------------------------------------------------
# Public JSON API
# ------------------------------------------------------------------
@app.route("/api/hospitals", methods=["GET"])
def api_hospitals():
    conn = get_connection()
    hospitals = rows_to_list(conn.execute("SELECT * FROM hospitals").fetchall())
    conn.close()
    return jsonify(hospitals)


@app.route("/api/hospitals/<int:hospital_id>", methods=["GET"])
def api_hospital_detail(hospital_id):
    conn = get_connection()
    hospital = dict_from_row(conn.execute(
        "SELECT * FROM hospitals WHERE id = ?", (hospital_id,)
    ).fetchone())
    conn.close()
    if not hospital:
        return jsonify({"error": "Hospital not found"}), 404
    return jsonify(hospital)


@app.route("/api/doctors", methods=["GET"])
def api_doctors():
    conn = get_connection()
    doctors = rows_to_list(conn.execute(
        "SELECT d.*, h.name as hospital_name FROM doctors d "
        "LEFT JOIN hospitals h ON d.hospital_id = h.id"
    ).fetchall())
    conn.close()
    return jsonify(doctors)


@app.route("/api/news", methods=["GET"])
def api_news():
    conn = get_connection()
    news = rows_to_list(conn.execute(
        "SELECT * FROM news ORDER BY published_date DESC"
    ).fetchall())
    conn.close()
    return jsonify(news)


@app.route("/api/news/<int:news_id>", methods=["GET"])
def api_news_detail(news_id):
    conn = get_connection()
    item = dict_from_row(conn.execute(
        "SELECT * FROM news WHERE id = ?", (news_id,)
    ).fetchone())
    conn.close()
    if not item:
        return jsonify({"error": "News item not found"}), 404
    return jsonify(item)


@app.route("/api/search", methods=["GET"])
def api_search():
    """Live search across hospitals, doctors, departments, and news."""
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"hospitals": [], "doctors": [], "news": []})

    like = f"%{q}%"
    conn = get_connection()
    hospitals = rows_to_list(conn.execute(
        "SELECT id, name, address FROM hospitals WHERE name LIKE ? OR address LIKE ?",
        (like, like)
    ).fetchall())
    doctors = rows_to_list(conn.execute(
        "SELECT id, name, specialty FROM doctors WHERE name LIKE ? OR specialty LIKE ?",
        (like, like)
    ).fetchall())
    news = rows_to_list(conn.execute(
        "SELECT id, title FROM news WHERE title LIKE ? OR summary LIKE ?",
        (like, like)
    ).fetchall())
    conn.close()

    return jsonify({"hospitals": hospitals, "doctors": doctors, "news": news})


@app.route("/api/appointment", methods=["POST"])
def api_appointment():
    data = request.get_json(silent=True) or request.form

    required = ["patient_name", "phone", "hospital", "department", "appt_date", "appt_time"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    conn = get_connection()
    conn.execute(
        """INSERT INTO appointments
           (patient_name, phone, email, hospital, doctor, department, appt_date, appt_time, symptoms)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data.get("patient_name"), data.get("phone"), data.get("email", ""),
            data.get("hospital"), data.get("doctor", ""), data.get("department"),
            data.get("appt_date"), data.get("appt_time"), data.get("symptoms", ""),
        ),
    )
    conn.commit()
    new_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    conn.close()

    return jsonify({"success": True, "message": "Appointment booked successfully!", "appointment_id": new_id}), 201


# ------------------------------------------------------------------
# Chatbot API
# ------------------------------------------------------------------
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Message is required"}), 400

    session_id = get_session_id()

    # Build short rolling history for context
    history_rows = get_chat_history(session_id, limit=10)
    history = [{"role": r["role"], "content": r["message"]} for r in history_rows]

    reply = get_chat_response(message, history=history)

    save_chat_message(session_id, "user", message)
    save_chat_message(session_id, "assistant", reply)

    return jsonify({"reply": reply, "session_id": session_id})


@app.route("/api/chat/history", methods=["GET"])
def chat_history_api():
    session_id = get_session_id()
    return jsonify(get_chat_history(session_id, limit=50))


# ------------------------------------------------------------------
# Admin API (basic CRUD used by the admin dashboard)
# ------------------------------------------------------------------
@app.route("/api/admin/hospitals", methods=["POST"])
def admin_add_hospital():
    data = request.get_json(silent=True) or request.form
    conn = get_connection()
    conn.execute(
        "INSERT INTO hospitals (name, image, rating, description, address, phone, map_url) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (data.get("name"), data.get("image", "default-hospital.jpg"), data.get("rating", 4.5),
         data.get("description", ""), data.get("address", ""), data.get("phone", ""),
         data.get("map_url", "")),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 201


@app.route("/api/admin/hospitals/<int:hospital_id>", methods=["DELETE"])
def admin_delete_hospital(hospital_id):
    conn = get_connection()
    conn.execute("DELETE FROM hospitals WHERE id = ?", (hospital_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/doctors", methods=["POST"])
def admin_add_doctor():
    data = request.get_json(silent=True) or request.form
    conn = get_connection()
    conn.execute(
        "INSERT INTO doctors (name, photo, specialty, experience, hospital_id, available_time) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (data.get("name"), data.get("photo", "default-doctor.jpg"), data.get("specialty"),
         data.get("experience", ""), data.get("hospital_id"), data.get("available_time", "")),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 201


@app.route("/api/admin/doctors/<int:doctor_id>", methods=["DELETE"])
def admin_delete_doctor(doctor_id):
    conn = get_connection()
    conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/appointments/<int:appt_id>", methods=["DELETE"])
def admin_delete_appointment(appt_id):
    conn = get_connection()
    conn.execute("DELETE FROM appointments WHERE id = ?", (appt_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/appointments/<int:appt_id>/status", methods=["POST"])
def admin_update_appointment_status(appt_id):
    data = request.get_json(silent=True) or request.form
    status = data.get("status", "Pending")
    conn = get_connection()
    conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appt_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


@app.route("/api/admin/news", methods=["POST"])
def admin_add_news():
    data = request.get_json(silent=True) or request.form
    conn = get_connection()
    conn.execute(
        "INSERT INTO news (title, image, summary, content) VALUES (?, ?, ?, ?)",
        (data.get("title"), data.get("image", "default-news.jpg"),
         data.get("summary", ""), data.get("content", "")),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True}), 201


@app.route("/api/admin/news/<int:news_id>", methods=["DELETE"])
def admin_delete_news(news_id):
    conn = get_connection()
    conn.execute("DELETE FROM news WHERE id = ?", (news_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# ------------------------------------------------------------------
# Error Handlers
# ------------------------------------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
