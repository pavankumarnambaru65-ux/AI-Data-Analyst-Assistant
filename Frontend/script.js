
const analyzeButton = document.getElementById("analyzeBtn");
const questionInput = document.getElementById("questionInput");
const responseBox = document.getElementById("responseBox");
const fileInput = document.getElementById("fileInput");
const fileInfo = document.getElementById("fileInfo");

const generalMode = document.getElementById("generalMode");
const fileMode = document.getElementById("fileMode");

let uploaded = false;
let uploadedFileType = null;
let uploadedContentType = null;

const MAX_FILE_SIZE = 10 * 1024 * 1024;

const SUPPORTED_EXTENSIONS = [
    "csv", "xlsx", "pdf", "docx", "txt", "json"
];


// ----------------------------------
// Conversation Mode
// ----------------------------------

generalMode.addEventListener("change", function () {

    questionInput.placeholder = "Ask OmniAgent anything...";

});

fileMode.addEventListener("change", function () {

    questionInput.placeholder =
        "Ask a question about your uploaded file...";

});


// ----------------------------------
// Loading State
// ----------------------------------

function setLoading(isLoading) {

    analyzeButton.disabled = isLoading;
    fileInput.disabled = isLoading;
    generalMode.disabled = isLoading;
    fileMode.disabled = isLoading;

}


// ----------------------------------
// Display File Information
// ----------------------------------

function displayFileInfo(result) {

    const lines = [
        `File Name: ${result.filename}`,
        `File Type: ${result.file_type.toUpperCase()}`,
        `File Size: ${(result.file_size / 1024).toFixed(2)} KB`
    ];

    if (result.content_type === "structured") {

        lines.push(`Rows: ${result.rows}`);
        lines.push(`Columns: ${result.columns.length}`);
        lines.push(`Column Names: ${result.columns.join(", ")}`);

    } else if (result.content_type === "text") {

        lines.push(`Words: ${result.words}`);
        lines.push(`Characters: ${result.characters}`);

    }

    fileInfo.replaceChildren();

    const heading = document.createElement("h3");
    heading.textContent = "File Information";

    fileInfo.appendChild(heading);

    lines.forEach(line => {

        const paragraph = document.createElement("p");

        paragraph.textContent = line;

        fileInfo.appendChild(paragraph);

    });

    if (result.preview) {

        const preview = document.createElement("pre");

        preview.textContent = result.preview;

        preview.style.whiteSpace = "pre-wrap";
        preview.style.overflowWrap = "anywhere";

        fileInfo.appendChild(preview);

    }

}


// ----------------------------------
// File Upload
// ----------------------------------

fileInput.addEventListener("change", async function () {

    uploaded = false;
    uploadedFileType = null;
    uploadedContentType = null;

    fileInfo.textContent = "";

    generalMode.checked = true;

    questionInput.placeholder = "Ask OmniAgent anything...";

    if (fileInput.files.length === 0) {

        responseBox.textContent = "No file selected.";

        return;

    }

    const file = fileInput.files[0];

    const extension = file.name.split(".").pop().toLowerCase();

    if (!SUPPORTED_EXTENSIONS.includes(extension)) {

        responseBox.textContent = "Unsupported file format.";

        return;

    }

    if (file.size > MAX_FILE_SIZE) {

        responseBox.textContent = "File exceeds the 10 MB limit.";

        return;

    }

    if (file.size === 0) {

        responseBox.textContent = "The selected file is empty.";

        return;

    }

    responseBox.textContent = "Uploading your file...";

    setLoading(true);

    try {

        const formData = new FormData();

        formData.append("file", file);

        const uploadResponse = await fetch("/upload", {

            method: "POST",

            body: formData

        });

        const result = await uploadResponse.json();

        if (!uploadResponse.ok) {

            throw new Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "File upload failed."
            );

        }

        displayFileInfo(result);

        uploaded = true;

        uploadedFileType = result.file_type;

        uploadedContentType = result.content_type;

        // Automatically switch to File Mode

        fileMode.checked = true;

        questionInput.placeholder =
            "Ask a question about your uploaded file...";

        responseBox.textContent =
            "File uploaded successfully. You can now ask questions.";

    } catch (error) {

        console.error(error);

        responseBox.textContent =
            error.message || "Unable to upload the file.";

    } finally {

        setLoading(false);

    }

});


// ----------------------------------
// Ask OmniAgent
// ----------------------------------

analyzeButton.addEventListener("click", async function () {

    const question = questionInput.value.trim();

    const useFile = fileMode.checked;

    if (question === "") {

        responseBox.textContent = "Please enter a question.";

        return;

    }

    if (useFile && !uploaded) {

        responseBox.textContent =
            "Please upload a file or select General Conversation.";

        return;

    }

    responseBox.textContent = "OmniAgent is thinking...";

    setLoading(true);

    try {

        const askResponse = await fetch("/ask", {

            method: "POST",

            headers: {

                "Content-Type": "application/json"

            },

            body: JSON.stringify({

                question: question,

                use_file: useFile

            })

        });

        const result = await askResponse.json();

        if (!askResponse.ok || result.error) {

            throw new Error(

                result.error ||

                (
                    typeof result.detail === "string"
                        ? result.detail
                        : "Unable to process your question."
                )

            );

        }

        displayAIResponse(result);

    } catch (error) {

        console.error(error);

        responseBox.textContent =
            error.message || "Unable to process your question.";

    } finally {

        setLoading(false);

    }

});


// ----------------------------------
// Display AI Response
// ----------------------------------

function displayAIResponse(result) {

    responseBox.replaceChildren();

    if (result.response_type === "text") {

        displayTextResponse(result);

    } else if (result.response_type === "structured") {

        displayStructuredResponse(result);

    } else {

        responseBox.textContent = "Unknown response type.";

    }

}


// ----------------------------------
// Display Text Response
// ----------------------------------

function displayTextResponse(result) {

    const heading = document.createElement("h3");

    const responseTitles = {

        general: "General AI Response",

        document: "Document Analysis",

        json: "JSON Analysis",

        summarization: "Document Summary"

    };

    heading.textContent =
        responseTitles[result.source] || "AI Response";

    responseBox.appendChild(heading);

    if (result.filename) {

        const filename = document.createElement("p");

        filename.textContent = `Source File: ${result.filename}`;

        responseBox.appendChild(filename);

    }

    if (result.summary_type) {

        const summaryType = document.createElement("p");

        summaryType.textContent =
            `Summary Type: ${result.summary_type}`;

        responseBox.appendChild(summaryType);

    }

    if (result.context_truncated) {

        const warning = document.createElement("p");

        warning.textContent =
            "Note: Only part of the file was analyzed due to the context limit.";

        warning.style.color = "#b45309";

        responseBox.appendChild(warning);

    }

    const answer = document.createElement("div");

    answer.textContent = result.answer || "No answer received.";

    answer.style.whiteSpace = "pre-wrap";

    answer.style.overflowWrap = "anywhere";

    answer.style.lineHeight = "1.7";

    responseBox.appendChild(answer);

}


// ----------------------------------
// Display Structured Response
// ----------------------------------

function displayStructuredResponse(result) {

    const heading = document.createElement("h3");

    heading.textContent = "Data Analysis Result";

    responseBox.appendChild(heading);

    // Display Chart

    if (result.chart) {

        const chart = document.createElement("img");

        chart.src = `data:image/png;base64,${result.chart}`;

        chart.style.maxWidth = "100%";

        chart.style.height = "auto";

        chart.alt = "Generated analysis chart";

        responseBox.appendChild(chart);

    }

    // Display Insights

    const insightsBox = document.createElement("div");

    insightsBox.className = "insights-box";

    const insightsHeading = document.createElement("h3");

    insightsHeading.textContent = "Key Insights";

    insightsBox.appendChild(insightsHeading);

    if (
        Array.isArray(result.insights) &&
        result.insights.length > 0
    ) {

        const list = document.createElement("ul");

        result.insights.forEach(insight => {

            const item = document.createElement("li");

            item.textContent = insight;

            list.appendChild(item);

        });

        insightsBox.appendChild(list);

    } else {

        const paragraph = document.createElement("p");

        paragraph.textContent = "No insights available.";

        insightsBox.appendChild(paragraph);

    }

    responseBox.appendChild(insightsBox);

}
