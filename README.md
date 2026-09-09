# AI Data Analyst Assistant

An AI-powered Data Analyst Assistant that allows users to upload a CSV file and ask questions about their data using natural language.

The application uses Gemini to understand the user's question, Pandas to perform the actual data analysis, Matplotlib to generate visualizations, and a simple HTML/CSS/JavaScript frontend to display the results.

## Features

- Upload CSV datasets
- Ask questions using natural language
- AI-powered analysis planning using Google Gemini
- Data analysis using Pandas
- Dynamic Top-N analysis
- Bar, Line, and Pie charts
- Automatic key insights
- Dataset schema and data type detection
- FastAPI backend
- Simple web-based frontend

## Architecture

CSV Upload
↓
FastAPI
↓
Pandas DataFrame
↓
Dataset Schema
↓
User Question
↓
Gemini AI
↓
Analysis Plan
↓
Pandas Analysis
↓
Chart Generation
↓
Key Insights
↓
Frontend

## Tech Stack

### Backend
- Python
- FastAPI
- Pandas
- Matplotlib
- Google Gemini API

### Frontend
- HTML
- CSS
- JavaScript

### AI
- Google Gemini 2.5 Flash

## Project Structure

```text
AI-Data-Analyst-Assistant/
│
├── Backend/
│   ├── main.py
│   ├── .env
│   └── services/
│       ├── __init__.py
│       ├── gemini_services.py
│       ├── data_analyzer.py
│       └── chart_generator.py
│
├── Frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── .gitignore
└── README.md

How It Works
The user uploads a CSV file.
FastAPI receives the file and loads it into a Pandas DataFrame.
The application extracts the dataset schema.
The user enters a natural-language question.
Gemini converts the question into a structured analysis plan.
Pandas performs the requested analysis.
Matplotlib generates a suitable visualization.
The application calculates key insights from the analyzed data.
The chart and insights are displayed in the frontend.

----Example Questions----

Show me the number of vehicles by state

Show me the number of vehicles by make

Show me the number of vehicles by electric vehicle type

Show me the top 10 vehicle models by count

Show me average electric range by make

Show me the number of vehicles by model year

Show me the top 10 vehicle makes by number of vehicles

Show me average base MSRP by make

----Example Analysis Plan----

For a question such as:

Show me the top 10 vehicle makes by number of vehicles

Gemini generates a structured plan similar to:

{
  "operation": "groupby",
  "dimension": "Make",
  "measure": "DOL Vehicle ID",
  "aggregation": "count",
  "limit": 10,
  "chart_type": "bar"
}

The LLM does not directly perform the numerical calculation.

Gemini determines the analysis intent, while Pandas performs the actual calculation on the dataset.

Setup
1. Clone the repository

git clone <your-github-repository-url>
cd AI-Data-Analyst-Assistant

2. Install dependencies

python3 -m pip install fastapi
python3 -m pip install uvicorn
python3 -m pip install python-multipart
python3 -m pip install pandas
python3 -m pip install matplotlib
python3 -m pip install -U google-genai python-dotenv

3. Configure Gemini API Key

GEMINI_API_KEY=YOUR_API_KEY
Never commit the .env file to GitHub.

---Run the Application---

Navigate to the Backend folder:

cd Backend

Start the FastAPI server:

python3 -m uvicorn main:app --reload

Open the application:

http://127.0.0.1:8000/app

FastAPI Swagger documentation:

http://127.0.0.1:8000/docs

Dataset

The project was tested using an Electric Vehicle Population dataset containing information such as:

State
City
Make
Model
Model Year
Electric Vehicle Type
Electric Range
Base MSRP
Electric Utility
Vehicle Location

The dataset itself is not included in the repository because of its size.

Security

The Gemini API key is stored in an environment variable and excluded from Git using .gitignore.

.env

API credentials should never be committed to the repository.

Future Improvements
Support more analytical operations
Support filtering and date-based analysis
Add correlation analysis
Add multiple charts for a single question
Add downloadable reports
Add conversational follow-up questions
Add dashboard-style visualizations
Improve natural-language query understanding
Deploy the application to the cloud

Author

Developed as an AI + Data Analytics portfolio project demonstrating:

Python
SQL/Data Analytics concepts
Pandas
Data Visualization
FastAPI
Generative AI
Natural Language Data Analysis