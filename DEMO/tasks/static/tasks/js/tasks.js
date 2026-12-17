(() => {
    const createForm = document.querySelector("#create-task-form");
    const taskList = document.querySelector("#task-list");
    const dialog = document.querySelector("#edit-dialog");
    const editForm = document.querySelector("#edit-task-form");
    const toast = document.querySelector("#toast");
    const csrfToken = createForm.querySelector("[name=csrfmiddlewaretoken]").value;
    const tasksById = new Map(
        JSON.parse(document.querySelector("#task-data").textContent).map((task) => [
            String(task.id),
            task,
        ]),
    );
    let activeTaskCard = null;
    let toastTimer;

    function showToast(message, isError = false) {
        window.clearTimeout(toastTimer);
        toast.textContent = message;
        toast.classList.toggle("is-error", isError);
        toast.classList.add("is-visible");
        toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 2600);
    }

    async function sendRequest(url, method, payload) {
        const options = {
            method,
            headers: {
                "X-CSRFToken": csrfToken,
            },
        };
        if (payload !== undefined) {
            options.headers["Content-Type"] = "application/json";
            options.body = JSON.stringify(payload);
        }

        const response = await fetch(url, options);
        if (!response.ok) {
            let message = "Something went wrong. Please try again.";
            try {
                const result = await response.json();
                if (result.error) message = result.error;
            } catch (error) {
                if (!(error instanceof SyntaxError)) throw error;
            }
            throw new Error(message);
        }
        return response.status === 204 ? null : response.json();
    }

    function setButtonBusy(button, busy, label) {
        if (!button.dataset.originalLabel) {
            button.dataset.originalLabel = button.textContent.trim();
        }
        button.disabled = busy;
        button.textContent = busy ? label : button.dataset.originalLabel;
    }

    function addFieldAnimations(form) {
        form.querySelectorAll("input, textarea, select").forEach((field) => {
            let resetTimer;
            const animateTyping = () => {
                field.classList.remove("is-typing");
                window.requestAnimationFrame(() => {
                    field.classList.add("is-typing");
                    window.clearTimeout(resetTimer);
                    resetTimer = window.setTimeout(
                        () => field.classList.remove("is-typing"),
                        400,
                    );
                });
            };

            field.addEventListener("input", animateTyping);
            field.addEventListener("change", animateTyping);
        });
    }

    function addPointerGlow() {
        document.querySelectorAll(".panel").forEach((panel) => {
            let frame;

            panel.addEventListener("pointermove", (event) => {
                if (event.pointerType !== "mouse") return;
                const bounds = panel.getBoundingClientRect();
                const pointerX = event.clientX - bounds.left;
                const pointerY = event.clientY - bounds.top;
                window.cancelAnimationFrame(frame);
                frame = window.requestAnimationFrame(() => {
                    panel.style.setProperty("--pointer-x", `${pointerX}px`);
                    panel.style.setProperty("--pointer-y", `${pointerY}px`);
                });
            });

            panel.addEventListener("pointerleave", () => {
                panel.style.removeProperty("--pointer-x");
                panel.style.removeProperty("--pointer-y");
            });
        });
    }

    addFieldAnimations(createForm);
    addFieldAnimations(editForm);
    addPointerGlow();

    function refreshAfterAnimation(message) {
        showToast(message);
        window.setTimeout(() => window.location.reload(), 450);
    }

    function payloadFromForm(form) {
        const values = Object.fromEntries(
            [...new FormData(form).entries()].filter(
                ([name]) => name !== "csrfmiddlewaretoken",
            ),
        );
        values.due_date = values.due_date || null;
        return values;
    }

    createForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!createForm.reportValidity()) return;

        const button = createForm.querySelector('button[type="submit"]');
        setButtonBusy(button, true, "Creating...");
        try {
            await sendRequest(createForm.dataset.apiUrl, "POST", {
                ...payloadFromForm(createForm),
                completed: false,
            });
            button.classList.add("button-success");
            refreshAfterAnimation("Task created!");
        } catch (error) {
            setButtonBusy(button, false);
            showToast(error.message, true);
        }
    });

    taskList.addEventListener("click", async (event) => {
        const button = event.target.closest("[data-action]");
        if (!button) return;

        const card = button.closest(".task-card");
        if (button.dataset.action === "edit" && card) {
            activeTaskCard = card;
            const task = tasksById.get(card.dataset.taskId);
            for (const [name, value] of Object.entries(task)) {
                const field = editForm.elements.namedItem(name);
                if (field) field.value = value ?? "";
            }
            dialog.showModal();
            return;
        }

        if (button.dataset.action === "toggle-complete" && card) {
            const task = tasksById.get(card.dataset.taskId);
            button.disabled = true;
            try {
                await sendRequest(card.dataset.apiUrl, "PATCH", {
                    completed: !task.completed,
                });
                refreshAfterAnimation(task.completed ? "Task reopened." : "Task completed!");
            } catch (error) {
                button.disabled = false;
                showToast(error.message, true);
            }
            return;
        }

        if (button.dataset.action === "delete" && card) {
            if (!window.confirm("Delete this task? This cannot be undone.")) return;
            setButtonBusy(button, true, "Deleting...");
            try {
                await sendRequest(card.dataset.apiUrl, "DELETE");
                card.classList.add("is-removing");
                refreshAfterAnimation("Task deleted.");
            } catch (error) {
                setButtonBusy(button, false);
                showToast(error.message, true);
            }
            return;
        }

    });

    dialog.addEventListener("click", (event) => {
        if (event.target.closest('[data-action="close-dialog"]')) dialog.close();
    });

    editForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!editForm.reportValidity() || !activeTaskCard) return;

        const button = editForm.querySelector('button[type="submit"]');
        setButtonBusy(button, true, "Saving...");
        try {
            await sendRequest(
                activeTaskCard.dataset.apiUrl,
                "PUT",
                {
                    ...payloadFromForm(editForm),
                    completed: tasksById.get(activeTaskCard.dataset.taskId).completed,
                },
            );
            dialog.close();
            refreshAfterAnimation("Changes saved!");
        } catch (error) {
            setButtonBusy(button, false);
            showToast(error.message, true);
        }
    });
})();
