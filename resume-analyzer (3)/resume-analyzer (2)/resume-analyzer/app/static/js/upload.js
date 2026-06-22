(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("resumeFileInput");
    const fileChip = document.getElementById("fileChip");
    const fileNameEl = document.getElementById("fileNameDisplay");
    const submitBtn = document.getElementById("uploadSubmitBtn");
    const form = document.getElementById("uploadForm");
    const overlay = document.getElementById("loadingOverlay");

    if (!dropzone || !fileInput) return;

    const ALLOWED_EXT = ["pdf", "docx"];
    const MAX_SIZE_MB = 8;

    function getExt(name) {
      return name.split(".").pop().toLowerCase();
    }

    function validateAndShow(file) {
      if (!file) return;
      const ext = getExt(file.name);
      if (!ALLOWED_EXT.includes(ext)) {
        showError("Only PDF and DOCX files are supported.");
        resetFile();
        return;
      }
      if (file.size > MAX_SIZE_MB * 1024 * 1024) {
        showError(`File is too large. Max size is ${MAX_SIZE_MB}MB.`);
        resetFile();
        return;
      }
      fileNameEl.textContent = `${file.name} (${(file.size / 1024).toFixed(0)} KB)`;
      fileChip.style.display = "inline-flex";
      submitBtn.disabled = false;
    }

    function resetFile() {
      fileInput.value = "";
      fileChip.style.display = "none";
      submitBtn.disabled = true;
    }

    function showError(msg) {
      const stack = document.getElementById("flashStack") || createFlashStack();
      const div = document.createElement("div");
      div.className = "flash flash-error";
      div.innerHTML = `<span>${msg}</span><button class="flash-close" type="button" onclick="this.parentElement.remove()">&times;</button>`;
      stack.appendChild(div);
    }

    function createFlashStack() {
      const stack = document.createElement("div");
      stack.className = "flash-stack";
      stack.id = "flashStack";
      const main = document.querySelector(".main-content");
      main.insertBefore(stack, main.firstChild);
      return stack;
    }

    dropzone.addEventListener("click", () => fileInput.click());

    dropzone.addEventListener("dragover", function (e) {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", function () {
      dropzone.classList.remove("dragover");
    });
    dropzone.addEventListener("drop", function (e) {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files.length) {
        fileInput.files = e.dataTransfer.files;
        validateAndShow(e.dataTransfer.files[0]);
      }
    });

    fileInput.addEventListener("change", function () {
      if (fileInput.files.length) validateAndShow(fileInput.files[0]);
    });

    if (form) {
      form.addEventListener("submit", function () {
        if (!fileInput.files.length) return;
        submitBtn.disabled = true;
        if (overlay) overlay.classList.add("active");
      });
    }
  });
})();
