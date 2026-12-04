
const API_URL = "http://127.0.0.1:5000/api";

let selectedUploadFiles = [];
let selectedDeleteFileId = null;


// ===================================
// DASHBOARD INITIALIZATION
// ===================================

document.addEventListener("DOMContentLoaded", () => {
    loadDashboard();
    setupNavigation();
    setupUploadModal();
    setupDeleteModal();
});

async function loadDashboard() {
    await checkBackend();
    await loadFiles();
    await loadHistory();
    await loadStats();
}


// ===================================
// SIDEBAR NAVIGATION
// ===================================

function setupNavigation() {
    const navLinks = document.querySelectorAll(".nav-link");

    navLinks.forEach(link => {
        link.addEventListener("click", () => {
            navLinks.forEach(item => item.classList.remove("active"));
            link.classList.add("active");
        });
    });
}


// ===================================
// BACKEND CONNECTION
// ===================================

async function checkBackend() {
    const statusElement = document.getElementById("systemStatus");
    const sidebarStatus = document.getElementById("sidebarStatus");

    try {
        const response = await fetch(`${API_URL}/health`);

        if (!response.ok) {
            throw new Error("Backend unavailable");
        }

        statusElement.textContent = "Online";

        if (sidebarStatus) {
            sidebarStatus.textContent = "Backend connected successfully";
        }

    } catch (error) {
        statusElement.textContent = "Offline";

        if (sidebarStatus) {
            sidebarStatus.textContent = "Backend connection failed";
        }
    }
}


// ===================================
// CUSTOM UPLOAD POPUP
// ===================================

function setupUploadModal() {

    const uploadButton = document.getElementById("uploadBtn");
    const closeButton = document.getElementById("closeUploadModal");
    const cancelButton = document.getElementById("cancelUpload");
    const confirmButton = document.getElementById("confirmUpload");
    const uploadModal = document.getElementById("uploadModal");

    uploadButton.addEventListener("click", openUploadModal);

    closeButton.addEventListener("click", closeUploadModal);
    cancelButton.addEventListener("click", closeUploadModal);

    uploadModal.addEventListener("click", function(event) {
        if (event.target === uploadModal) {
            closeUploadModal();
        }
    });

    confirmButton.addEventListener("click", uploadFiles);
}


// Open upload popup
function openUploadModal() {

    const input = document.getElementById("audioFiles");

    selectedUploadFiles = Array.from(input.files);

    if (selectedUploadFiles.length === 0) {
        showWebsiteMessage(
            "Please select at least one audio file.",
            "error"
        );
        return;
    }

    // Validate file formats
    const invalidFiles = selectedUploadFiles.filter(file => {
        const extension = file.name.split(".").pop().toLowerCase();
        return !["wav", "mp3"].includes(extension);
    });

    if (invalidFiles.length > 0) {
        showWebsiteMessage(
            "Only WAV and MP3 files are supported.",
            "error"
        );
        return;
    }

    document.getElementById("uploadFileCount").textContent =
        `${selectedUploadFiles.length} file(s) selected`;

    const fileList = document.getElementById("uploadFileList");

    fileList.innerHTML = "";

    selectedUploadFiles.forEach(file => {

        const item = document.createElement("div");

        item.textContent = "• " + file.name;
        item.style.marginBottom = "6px";

        fileList.appendChild(item);

    });

    document.getElementById("uploadModal").classList.add("active");
}


// Close upload popup
function closeUploadModal() {

    document.getElementById("uploadModal").classList.remove("active");

    selectedUploadFiles = [];
}


// ===================================
// AUDIO FILE UPLOAD
// ===================================

async function uploadFiles() {

    if (selectedUploadFiles.length === 0) {
        return;
    }

    const button = document.getElementById("confirmUpload");
    const uploadButton = document.getElementById("uploadBtn");
    const input = document.getElementById("audioFiles");

    const formData = new FormData();

    selectedUploadFiles.forEach(file => {
        formData.append("audio", file);
    });

    button.disabled = true;
    uploadButton.disabled = true;

    button.innerHTML =
        '<i class="fa-solid fa-spinner fa-spin"></i> Uploading...';

    try {

        const response = await fetch(`${API_URL}/upload`, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Upload failed");
        }

        closeUploadModal();

        input.value = "";

        await loadDashboard();

        showWebsiteMessage(
            data.message || "Files uploaded successfully!",
            "success"
        );

    } catch (error) {

        showWebsiteMessage(
            "Upload error: " + error.message,
            "error"
        );

    } finally {

        button.disabled = false;
        uploadButton.disabled = false;

        button.innerHTML =
            '<i class="fa-solid fa-cloud-arrow-up"></i> Confirm Upload';
    }
}


// ===================================
// LOAD UPLOADED FILES
// ===================================

async function loadFiles() {

    const table = document.getElementById("uploadedFiles");
    const select = document.getElementById("fileSelect");

    try {

        const response = await fetch(`${API_URL}/files`);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Could not load files");
        }

        const files = data.files || [];

        table.innerHTML = "";

        select.innerHTML =
            '<option value="">Select an audio file</option>';

        if (files.length === 0) {

            table.innerHTML =
                '<tr><td colspan="4">No files uploaded yet.</td></tr>';

            return;
        }

        files.forEach(file => {

            const row = document.createElement("tr");

            // File name
            const nameCell = document.createElement("td");
            nameCell.textContent = file.filename;

            // File format
            const formatCell = document.createElement("td");
            formatCell.textContent = file.format.toUpperCase();

            // File status
            const statusCell = document.createElement("td");
            statusCell.textContent = file.status;

            // Action buttons
            const actionCell = document.createElement("td");

            const analyzeButton = document.createElement("button");

            analyzeButton.innerHTML =
                '<i class="fa-solid fa-brain"></i> Analyze';

            analyzeButton.addEventListener("click", () => {
                select.value = file.id;
                analyzeEmotion();
            });

            const deleteButton = document.createElement("button");

            deleteButton.innerHTML =
                '<i class="fa-solid fa-trash"></i> Delete';

            deleteButton.addEventListener("click", () => {
                openDeleteModal(file.id, file.filename);
            });

            actionCell.append(analyzeButton, deleteButton);

            row.append(
                nameCell,
                formatCell,
                statusCell,
                actionCell
            );

            table.appendChild(row);

            // Add file to analysis dropdown
            const option = document.createElement("option");

            option.value = file.id;
            option.textContent = file.filename;

            select.appendChild(option);

        });

    } catch (error) {

        table.innerHTML =
            '<tr><td colspan="4">Unable to load uploaded files.</td></tr>';

        console.error("File loading error:", error);
    }
}


// ===================================
// CUSTOM DELETE POPUP
// ===================================

function setupDeleteModal() {

    const closeButton = document.getElementById("closeDeleteModal");
    const cancelButton = document.getElementById("cancelDelete");
    const confirmButton = document.getElementById("confirmDelete");
    const deleteModal = document.getElementById("deleteModal");

    closeButton.addEventListener("click", closeDeleteModal);
    cancelButton.addEventListener("click", closeDeleteModal);

    deleteModal.addEventListener("click", function(event) {

        if (event.target === deleteModal) {
            closeDeleteModal();
        }

    });

    confirmButton.addEventListener("click", confirmDeleteFile);
}


// Open delete popup
function openDeleteModal(fileId, filename) {

    selectedDeleteFileId = fileId;

    document.getElementById("deleteFileName").textContent = filename;

    document.getElementById("deleteModal").classList.add("active");
}


// Close delete popup
function closeDeleteModal() {

    document.getElementById("deleteModal").classList.remove("active");

    selectedDeleteFileId = null;
}


// Confirm file deletion
async function confirmDeleteFile() {

    if (selectedDeleteFileId === null) {
        return;
    }

    const button = document.getElementById("confirmDelete");

    button.disabled = true;

    button.innerHTML =
        '<i class="fa-solid fa-spinner fa-spin"></i> Deleting...';

    try {

        const response = await fetch(
            `${API_URL}/files/${selectedDeleteFileId}`,
            {
                method: "DELETE"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Delete failed");
        }

        closeDeleteModal();

        await loadDashboard();

        showWebsiteMessage(
            "Audio file deleted successfully!",
            "success"
        );

    } catch (error) {

        showWebsiteMessage(
            "Delete failed: " + error.message,
            "error"
        );

    } finally {

        button.disabled = false;

        button.innerHTML =
            '<i class="fa-solid fa-trash"></i> Delete File';
    }
}


// ===================================
// EMOTION PREDICTION
// ===================================

async function analyzeEmotion() {

    const fileId = document.getElementById("fileSelect").value;

    const button = document.getElementById("analyzeBtn");

    const resultBox = document.getElementById("resultBox");

    if (!fileId) {

        showWebsiteMessage(
            "Please select an uploaded audio file.",
            "error"
        );

        return;
    }

    resultBox.style.display = "block";

    document.getElementById("status").textContent =
        "Status: Analyzing audio...";

    button.disabled = true;

    button.innerHTML =
        '<i class="fa-solid fa-spinner fa-spin"></i> Analyzing...';

    try {

        const response = await fetch(
            `${API_URL}/predict/${fileId}`,
            {
                method: "POST"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Prediction failed");
        }

        document.getElementById("resultFile").textContent =
            "File: " + data.filename;

        document.getElementById("emotion").textContent =
            "Emotion: " + data.emotion;

        document.getElementById("confidence").textContent =
            "Confidence: " + data.confidence + "%";

        document.getElementById("status").textContent =
            "Status: " + data.status;

        await loadDashboard();

    } catch (error) {

        document.getElementById("status").textContent =
            "Error: " + error.message;

    } finally {

        button.disabled = false;

        button.innerHTML =
            '<i class="fa-solid fa-wand-magic-sparkles"></i> Analyze Emotion';
    }
}


// ===================================
// LOAD ANALYSIS HISTORY
// ===================================

async function loadHistory() {

    const table = document.getElementById("historyTable");

    try {

        const response = await fetch(`${API_URL}/history`);

        const data = await response.json();

        if (!response.ok) {
            throw new Error("Could not load history");
        }

        const history = data.history || [];

        table.innerHTML = "";

        if (history.length === 0) {

            table.innerHTML =
                '<tr><td colspan="4">No analysis history available.</td></tr>';

        } else {

            history.forEach(item => {

                const row = document.createElement("tr");

                const values = [
                    item.filename,
                    item.emotion,
                    item.confidence + "%",
                    item.date
                ];

                values.forEach(value => {

                    const cell = document.createElement("td");

                    cell.textContent = value;

                    row.appendChild(cell);

                });

                table.appendChild(row);

            });
        }

        updateRecentActivity(history);
        updateExtraStatistics(history);

    } catch (error) {

        console.error("History loading error:", error);

        table.innerHTML =
            '<tr><td colspan="4">Unable to load history.</td></tr>';
    }
}


// ===================================
// RECENT ACTIVITY
// ===================================

function updateRecentActivity(history) {

    const activityContainer = document.getElementById("recentActivity");

    if (!activityContainer) return;

    activityContainer.innerHTML = "";

    if (!history.length) {

        activityContainer.innerHTML = `
            <div class="empty-activity">
                <i class="fa-solid fa-clock"></i>
                <p>No recent activity yet.</p>
            </div>
        `;

        return;
    }

    history.slice(0, 5).forEach(item => {

        const activity = document.createElement("div");

        activity.className = "activity-item";

        const icon = document.createElement("div");

        icon.className = "activity-icon";

        icon.innerHTML =
            '<i class="fa-solid fa-wave-square"></i>';

        const details = document.createElement("div");

        details.className = "activity-details";

        const filename = document.createElement("strong");

        filename.textContent = item.filename;

        const description = document.createElement("p");

        description.textContent =
            `Detected: ${item.emotion} | ${item.confidence}% confidence`;

        details.append(filename, description);

        activity.append(icon, details);

        activityContainer.appendChild(activity);

    });
}


// ===================================
// EXTRA DASHBOARD STATISTICS
// ===================================

function updateExtraStatistics(history) {

    const predictionCount =
        document.getElementById("predictionCount");

    const averageConfidence =
        document.getElementById("averageConfidence");

    if (!predictionCount || !averageConfidence) return;

    predictionCount.textContent = history.length;

    if (history.length === 0) {

        averageConfidence.textContent = "--";

        return;
    }

    const confidenceValues = history
        .map(item => Number.parseFloat(item.confidence))
        .filter(value => Number.isFinite(value));

    if (confidenceValues.length === 0) {

        averageConfidence.textContent = "--";

        return;
    }

    const total = confidenceValues.reduce(
        (sum, value) => sum + value,
        0
    );

    const average = total / confidenceValues.length;

    averageConfidence.textContent =
        average.toFixed(1) + "%";
}


// ===================================
// LOAD DASHBOARD STATISTICS
// ===================================

async function loadStats() {

    try {

        const response = await fetch(`${API_URL}/stats`);

        const data = await response.json();

        if (!response.ok) {
            throw new Error("Could not load statistics");
        }

        document.getElementById("totalUploads").textContent =
            data.total_uploads;

        document.getElementById("completedAnalyses").textContent =
            data.completed_analyses;

    } catch (error) {

        console.error("Statistics loading error:", error);
    }
}


// ===================================
// WEBSITE NOTIFICATIONS
// ===================================

function showWebsiteMessage(message, type) {

    const notification = document.createElement("div");

    notification.textContent = message;

    notification.style.cssText = `
        position: fixed;
        top: 25px;
        right: 25px;
        z-index: 10000;
        padding: 15px 22px;
        border-radius: 10px;
        color: white;
        background: ${type === "success" ? "#087F70" : "#B83250"};
        box-shadow: 0 5px 20px rgba(0,0,0,0.3);
        font-size: 14px;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.remove();
    }, 3000);
}
