function showAuthPage(pageId, clickedButton) {
    document.querySelectorAll(".auth-page").forEach(page => {
        page.classList.remove("active");
    });

    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.classList.remove("active");
    });

    const page = document.getElementById(pageId);
    if (page) page.classList.add("active");
    if (clickedButton) clickedButton.classList.add("active");
}

const opportunityForm = document.getElementById("opportunityForm");
const opportunitiesGrid = document.getElementById("opportunitiesGrid");

function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function createOpportunityCard(opp) {
    return `
        <div class="opportunity-card" id="opportunity-${opp.id}">
            <h3>${escapeHtml(opp.name)}</h3>
            <p><strong>Category:</strong> ${escapeHtml(opp.category)}</p>
            <p><strong>Duration:</strong> ${escapeHtml(opp.duration)}</p>
            <p><strong>Start Date:</strong> ${escapeHtml(opp.start_date)}</p>

            <details>
                <summary>View Details</summary>
                <p><strong>Description:</strong> ${escapeHtml(opp.description)}</p>
                <p><strong>Skills:</strong> ${escapeHtml(opp.skills)}</p>
                <p><strong>Future Opportunities:</strong> ${escapeHtml(opp.future_opportunities)}</p>
                <p><strong>Max Applicants:</strong> ${opp.maximum_applicants ?? "Not specified"}</p>
            </details>

            <details>
                <summary>Edit Opportunity</summary>
                <form class="edit-form" data-id="${opp.id}" method="POST" action="/opportunities/${opp.id}/edit">
                    <input type="text" name="name" value="${escapeHtml(opp.name)}" required>
                    <input type="text" name="duration" value="${escapeHtml(opp.duration)}" required>
                    <input type="date" name="start_date" value="${escapeHtml(opp.start_date)}" required>
                    <textarea name="description" required>${escapeHtml(opp.description)}</textarea>
                    <input type="text" name="skills" value="${escapeHtml(opp.skills)}" required>
                    <input type="text" name="category" value="${escapeHtml(opp.category)}" required>
                    <textarea name="future_opportunities" required>${escapeHtml(opp.future_opportunities)}</textarea>
                    <input type="number" name="maximum_applicants" value="${opp.maximum_applicants ?? ""}">
                    <button type="submit" class="secondary-btn">Save Changes</button>
                </form>
            </details>

            <form class="delete-form" data-id="${opp.id}" method="POST" action="/opportunities/${opp.id}/delete">
                <button type="submit" class="danger-btn">Delete</button>
            </form>
        </div>
    `;
}

if (opportunityForm) {
    opportunityForm.addEventListener("submit", async function (e) {
        e.preventDefault();

        const formData = new FormData(opportunityForm);

        try {
            const response = await fetch(opportunityForm.action, {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                const emptyState = document.getElementById("emptyState");
                if (emptyState) emptyState.remove();

                opportunitiesGrid.insertAdjacentHTML("afterbegin", createOpportunityCard(data.opportunity));
                opportunityForm.reset();
                alert(data.message);
            } else {
                alert(data.message || "Something went wrong.");
            }
        } catch (error) {
            alert("Create request failed.");
        }
    });
}

document.addEventListener("submit", async function (e) {
    if (e.target.classList.contains("delete-form")) {
        e.preventDefault();

        const form = e.target;

        try {
            const response = await fetch(form.action, {
                method: "POST"
            });

            const data = await response.json();

            if (data.success) {
                const card = document.getElementById(`opportunity-${data.id}`);
                if (card) card.remove();

                if (opportunitiesGrid && opportunitiesGrid.children.length === 0) {
                    opportunitiesGrid.innerHTML = `<p id="emptyState">No opportunities created yet.</p>`;
                }

                alert(data.message);
            } else {
                alert("Delete failed.");
            }
        } catch (error) {
            alert("Delete request failed.");
        }
    }

    if (e.target.classList.contains("edit-form")) {
        e.preventDefault();

        const form = e.target;
        const formData = new FormData(form);

        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                const oldCard = document.getElementById(`opportunity-${data.opportunity.id}`);
                if (oldCard) {
                    oldCard.outerHTML = createOpportunityCard(data.opportunity);
                }
                alert(data.message);
            } else {
                alert(data.message || "Update failed.");
            }
        } catch (error) {
            alert("Update request failed.");
        }
    }
});