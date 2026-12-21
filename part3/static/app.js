// Client-side validation, delete confirmation and dynamic defect rows.
document.addEventListener("DOMContentLoaded", () => {
  // 1) Bootstrap validation: block submit while fields are invalid
  document.querySelectorAll("form.needs-validation").forEach((form) => {
    form.addEventListener("submit", (e) => {
      const sample = form.querySelector("#sample_size");
      const passed = form.querySelector("#passed_units");
      if (sample && passed) {
        passed.setCustomValidity(
          Number(passed.value) > Number(sample.value) ? "Passed units cannot exceed sample size" : "");
      }
      if (!form.checkValidity()) {
        e.preventDefault();
        e.stopPropagation();
        showClientError("Please fix the highlighted fields before saving.");
      }
      form.classList.add("was-validated");
    });
  });

  // 2) Delete confirmation modal
  const modalEl = document.getElementById("confirmDelete");
  if (modalEl) {
    const modal = new bootstrap.Modal(modalEl);
    document.querySelectorAll("[data-delete-url]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("confirmDeleteForm").action = btn.dataset.deleteUrl;
        document.getElementById("confirmDeleteName").textContent = btn.dataset.deleteName;
        document.getElementById("confirmDeleteNote").textContent =
          btn.dataset.deleteNote || "This action cannot be undone.";
        modal.show();
      });
    });
  }

  // 3) Inspection form: add / remove defect rows
  const defects = document.getElementById("defects");
  const tpl = document.getElementById("defectTemplate");
  const empty = document.getElementById("noDefects");
  if (defects && tpl) {
    const refresh = () => { empty.style.display = defects.children.length ? "none" : ""; };
    document.getElementById("addDefect").addEventListener("click", () => {
      defects.appendChild(tpl.content.cloneNode(true));
      refresh();
    });
    defects.addEventListener("click", (e) => {
      const btn = e.target.closest(".remove-defect");
      if (btn) { btn.closest(".defect-row").remove(); refresh(); }
    });
    refresh();
  }
});

function showClientError(message) {
  const area = document.querySelector(".flash-area");
  if (!area) return;
  area.querySelectorAll(".client-error").forEach((el) => el.remove());
  const div = document.createElement("div");
  div.className = "alert alert-danger alert-dismissible fade show client-error d-flex gap-2";
  div.innerHTML = '<i class="bi bi-exclamation-octagon-fill"></i><div></div>' +
    '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';
  div.querySelector("div").textContent = message;
  area.prepend(div);
  window.scrollTo({ top: 0, behavior: "smooth" });
}
