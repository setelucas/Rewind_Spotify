/**
 * Edição de bio e título do Rewind.
 *
 * Cada form data-edit-form define o endpoint, o campo JSON e o elemento
 * que receberá a resposta. Não altera dados no Spotify: a view persiste
 * preferências no banco local e devolve o valor confirmado.
 */
(() => {
    "use strict";

    const STATUS_MESSAGE_TIMEOUT_MS = 3500;

    document.querySelectorAll("[data-edit-form]").forEach(form => {
        const dialog = form.closest("dialog");
        const editableField = form.elements.namedItem(form.dataset.field);
        const csrfToken = form.elements.namedItem("csrfmiddlewaretoken");
        const counter = form.querySelector("[data-count]");
        const errorMessage = form.querySelector("[data-error]");
        const saveButton = form.querySelector("button[type=submit]");
        let lastSavedValue = editableField.value;

        /** Atualize a contagem visual sem enviar um POST. */
        const updateCount = () => { counter.textContent = editableField.value.length + "/" + editableField.maxLength; };

        const opener = document.querySelector('[data-open-dialog="' + dialog.id + '"]');
        opener.addEventListener("click", () => {
            // Reabrir a edição deve mostrar o valor confirmado, não alterações
            // temporárias abandonadas quando o usuário cancelou.
            editableField.value = lastSavedValue;
            errorMessage.textContent = "";
            updateCount();
            dialog.showModal();
            editableField.focus();
        });
        editableField.addEventListener("input", updateCount);
        form.querySelector("[data-cancel]").addEventListener("click", () => dialog.close());

        form.addEventListener("submit", async event => {
            event.preventDefault();
            errorMessage.textContent = "";
            saveButton.disabled = true;
            try {
                const response = await fetch(form.dataset.endpoint, {
                    method: "POST", credentials: "same-origin",
                    headers: {"Content-Type": "application/json", "X-CSRFToken": csrfToken.value},
                    body: JSON.stringify({[form.dataset.field]: editableField.value}),
                });
                const data = await response.json();
                if (!response.ok || !data.success) {
                    errorMessage.textContent = data.error || "Não foi possível salvar. Tente novamente.";
                    return;
                }
                lastSavedValue = data[form.dataset.field];
                // O conteúdo foi escrito pelo usuário; textContent evita
                // interpretá-lo como HTML ao atualizar a página.
                document.getElementById(form.dataset.target).textContent = lastSavedValue ||
                    (form.dataset.field === "title" ? "Meu Rewind Musical" : "");
                dialog.close();
                const status = document.getElementById("profile-status");
                status.textContent = form.dataset.field === "bio" ? "Bio atualizada." : "Título atualizado.";
                setTimeout(() => { status.textContent = ""; }, STATUS_MESSAGE_TIMEOUT_MS);
            } catch (_) {
                errorMessage.textContent = "Não foi possível salvar. Confira a conexão e tente novamente.";
            } finally {
                // Mesmo quando a rede falha, o usuário precisa poder tentar novamente.
                saveButton.disabled = false;
            }
        });
    });
})();
