const analyzeButton = document.getElementById("analyzeBtn");
const questionInput = document.getElementById("questionInput");
const responseBox = document.getElementById("responseBox");
const csvFile = document.getElementById("csvFile");

let uploaded = false;

analyzeButton.addEventListener("click", async function () {

    if (csvFile.files.length === 0) {
        responseBox.innerHTML = "Please select a CSV file.";
        return;
    }

    const file = csvFile.files[0];
    const question = questionInput.value.trim();

    if (question === "") {
        responseBox.innerHTML = "Please enter a question.";
        return;
    }

    responseBox.innerHTML = "Analyzing your data...";

    try {

        // Upload CSV to FastAPI
        const formData = new FormData();
        formData.append("file", file);

        const uploadResponse = await fetch(
    "/upload",
            {
                method: "POST",
                body: formData
            }
        );

        const uploadResult = await uploadResponse.json();

        if (!uploadResponse.ok) {
            responseBox.innerHTML = "CSV upload failed.";
            return;
        }

        uploaded = true;

        // Send question to Gemini through FastAPI
        const askResponse = await fetch(
    "/ask",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: question
                })
            }
        );

        const result = await askResponse.json();

        if (result.error) {
            responseBox.innerHTML = result.error;
            return;
        }

        // Display generated chart
        responseBox.innerHTML = `
    <h3>Analysis Result</h3>

    <img 
        src="data:image/png;base64,${result.chart}"
        style="max-width:100%; height:auto;"
    />

    <div class="insights-box">
        <h3>Key Insights</h3>

        ${
            result.insights && result.insights.length > 0
                ? `<ul>
                    ${result.insights.map(
                        insight => `<li>${insight}</li>`
                    ).join("")}
                   </ul>`
                : `<p>No insights available.</p>`
        }
    </div>
`;

    } catch (error) {

        console.error(error);

        responseBox.innerHTML =
            "Unable to connect to the backend.";
    }

});