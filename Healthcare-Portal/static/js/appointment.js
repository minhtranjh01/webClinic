/* ==========================================================
   appointment.js — Online appointment booking logic
   Handles: URL prefill (hospital_id/doctor_id), doctor filtering
   by hospital, date/time validation, form submission to
   POST /api/appointment
   ========================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("appointment-form");
  if (!form) return;

  const hospitalSelect = document.getElementById("hospital");
  const doctorSelect = document.getElementById("doctor");
  const dateInput = document.getElementById("appt_date");
  const alertBox = document.getElementById("form-alert");
  const submitBtn = form.querySelector("button[type='submit']");
  const btnText = submitBtn.querySelector(".btn-text");
  const btnSpinner = submitBtn.querySelector(".btn-spinner");

  // Prevent booking a date in the past
  const today = new Date().toISOString().split("T")[0];
  dateInput.setAttribute("min", today);

  // Prefill from query params (e.g. ?hospital_id=2 or ?doctor_id=5)
  prefillFromQueryParams(hospitalSelect, doctorSelect);

  // Filter doctors when a hospital is chosen
  hospitalSelect.addEventListener("change", () => filterDoctorsByHospital(hospitalSelect, doctorSelect));
  filterDoctorsByHospital(hospitalSelect, doctorSelect);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(alertBox);

    const payload = {
      patient_name: document.getElementById("patient_name").value.trim(),
      phone: document.getElementById("phone").value.trim(),
      email: document.getElementById("email").value.trim(),
      hospital: hospitalSelect.value,
      doctor: doctorSelect.value,
      department: document.getElementById("department").value,
      appt_date: dateInput.value,
      appt_time: document.getElementById("appt_time").value,
      symptoms: document.getElementById("symptoms").value.trim(),
    };

    if (!payload.patient_name || !payload.phone || !payload.hospital || !payload.department || !payload.appt_date || !payload.appt_time) {
      showAlert(alertBox, "error", "Please fill in all required fields marked with *.");
      return;
    }

    toggleLoading(true, submitBtn, btnText, btnSpinner);

    try {
      const res = await fetch("/api/appointment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (res.ok && data.success) {
        showAlert(alertBox, "success", "Your appointment has been booked! We'll contact you shortly to confirm.");
        form.reset();
        dateInput.setAttribute("min", today);
      } else {
        showAlert(alertBox, "error", data.error || "Something went wrong. Please try again.");
      }
    } catch (err) {
      showAlert(alertBox, "error", "Could not reach the server. Please check your connection and try again.");
      console.error("Appointment booking error:", err);
    } finally {
      toggleLoading(false, submitBtn, btnText, btnSpinner);
    }
  });
});

function prefillFromQueryParams(hospitalSelect, doctorSelect) {
  const params = new URLSearchParams(window.location.search);
  const hospitalId = params.get("hospital_id");
  const doctorId = params.get("doctor_id");

  if (hospitalId) {
    const opt = hospitalSelect.querySelector(`option[data-id="${hospitalId}"]`);
    if (opt) opt.selected = true;
  }
  if (doctorId) {
    const opt = doctorSelect.querySelector(`option[data-doctor-id="${doctorId}"]`);
    if (opt) {
      opt.selected = true;
      const hId = opt.dataset.hospitalId;
      const hOpt = hospitalSelect.querySelector(`option[data-id="${hId}"]`);
      if (hOpt) hOpt.selected = true;
    }
  }
}

function filterDoctorsByHospital(hospitalSelect, doctorSelect) {
  const selectedOpt = hospitalSelect.options[hospitalSelect.selectedIndex];
  const hospitalId = selectedOpt ? selectedOpt.dataset.id : null;

  Array.from(doctorSelect.options).forEach((opt) => {
    if (!opt.value) { opt.hidden = false; return; }
    opt.hidden = !!hospitalId && opt.dataset.hospitalId !== hospitalId;
  });
}

function showAlert(box, type, message) {
  box.style.display = "block";
  box.className = `form-alert ${type}`;
  box.textContent = message;
  box.scrollIntoView({ behavior: "smooth", block: "center" });
}

function hideAlert(box) {
  box.style.display = "none";
}

function toggleLoading(isLoading, btn, textEl, spinnerEl) {
  btn.disabled = isLoading;
  textEl.style.display = isLoading ? "none" : "inline-flex";
  spinnerEl.style.display = isLoading ? "inline-flex" : "none";
}
