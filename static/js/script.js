
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // 1. Automatically Close Flash Messages
    // =====================================

    document.querySelectorAll(".alert").forEach(function (alert) {

        setTimeout(function () {

            if (typeof bootstrap !== "undefined") {

                bootstrap.Alert.getOrCreateInstance(alert).close();

            } else {

                alert.remove();

            }

        }, 5000);

    });


    // =====================================
    // 2. Delete Confirmation
    // =====================================

    document.querySelectorAll(".delete-form").forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = confirm(
                "Are you sure you want to delete this record?"
            );

            if (!confirmed) {
                event.preventDefault();
            }

        });

    });


    // =====================================
    // 3. Resume PDF Validation
    // =====================================

    document.querySelectorAll(".resume-input").forEach(function (input) {

        input.addEventListener("change", function () {

            const file = this.files[0];

            if (!file) return;

            const isPDF =
                file.type === "application/pdf" ||
                file.name.toLowerCase().endsWith(".pdf");

            const maxSize = 5 * 1024 * 1024;

            // Validate PDF extension and MIME type
            if (!isPDF) {

                alert("Please select a PDF file only.");

                this.value = "";

                return;

            }

            // Validate file size
            if (file.size > maxSize) {

                alert("Please select a PDF file smaller than 5 MB.");

                this.value = "";

                return;

            }

            // Automatically submit resume replacement form
            if (
                this.form &&
                this.form.action.includes("upload_resume")
            ) {

                this.form.requestSubmit();

            }

        });

    });


    // =====================================
    // 4. Password Confirmation Validation
    // =====================================

    document.querySelectorAll("form").forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const password =
                form.querySelector('[name="password"]');

            const confirmPassword =
                form.querySelector('[name="confirm_password"]');

            if (
                password &&
                confirmPassword &&
                password.value !== confirmPassword.value
            ) {

                event.preventDefault();

                alert("Passwords do not match.");

                confirmPassword.focus();

            }

        });

    });


    // =====================================
    // 5. Prevent Multiple Form Submissions
    // =====================================

    document.querySelectorAll("form").forEach(function (form) {

        form.addEventListener("submit", function () {

            if (form.dataset.submitting === "true") {
                return;
            }

            // Skip this feature for resume uploads
            // because the form is submitted automatically.
            if (
                form.querySelector(".resume-input")
            ) {
                return;
            }

            form.dataset.submitting = "true";

            const submitButton = form.querySelector(
                'button[type="submit"], input[type="submit"]'
            );

            if (submitButton) {

                submitButton.disabled = true;

                if (submitButton.tagName === "BUTTON") {
                    submitButton.dataset.originalText =
                        submitButton.innerHTML;

                    submitButton.innerHTML = "Please wait...";
                }

            }

        });

    });


    // =====================================
    // 6. Show / Hide Password
    // =====================================

    document.querySelectorAll(".toggle-password").forEach(function (button) {

        button.addEventListener("click", function () {

            const targetId = this.dataset.target;

            const passwordInput =
                document.getElementById(targetId);

            if (!passwordInput) return;

            if (passwordInput.type === "password") {

                passwordInput.type = "text";

                this.textContent = "Hide";

            } else {

                passwordInput.type = "password";

                this.textContent = "Show";

            }

        });

    });

});
