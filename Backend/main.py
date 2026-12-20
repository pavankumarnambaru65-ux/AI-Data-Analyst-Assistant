from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from tools.file_tools import process_file, MAX_FILE_SIZE
from services.question_router import route_question
from fastapi.responses import JSONResponse

from services.response_formatter import format_response

from services.error_handler import (
    OmniAgentError,
    InvalidInputError,
    AIServiceError,
    format_error_response
)

from services.capability_manager import (
    get_supported_capabilities,
    get_unsupported_capabilities
)

import pandas as pd
import io
import json
import re

from pydantic import BaseModel

from services.gemini_services import ask_gemini
from services.data_analyzer import analyze_data
from services.chart_generator import generate_chart


app = FastAPI()
@app.exception_handler(OmniAgentError)
async def omniagent_exception_handler(request, exc):

    error_response = format_error_response(exc)

    return JSONResponse(
        status_code=exc.status_code,
        content=error_response
    )


# Store uploaded CSV in application state
# Store uploaded file content
app.state.uploaded_file = None

# Retain existing DataFrame functionality
app.state.df = None


# -----------------------------
# CORS
# -----------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------
# Frontend
# -----------------------------

app.mount(
    "/static",
    StaticFiles(directory="../Frontend"),
    name="static"
)


@app.get("/app")
def frontend():
    return FileResponse("../Frontend/index.html")


# -----------------------------
# Home
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "AI Data Analyst Assistant Backend is running!"
    }


# -----------------------------
# Universal File Upload
# -----------------------------

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):

    try:

        contents = await file.read(MAX_FILE_SIZE + 1)

        # Process uploaded file
        processed_file = process_file(
            file.filename,
            contents
        )

        # Prepare response metadata
        response = {
            "message": "File uploaded successfully.",
            "filename": processed_file["filename"],
            "file_type": processed_file["file_type"],
            "content_type": processed_file["content_type"],
            "file_size": processed_file["file_size"]
        }

        # Structured data
        if processed_file["content_type"] == "structured":

            df = processed_file["data"]

            response.update({
                "rows": len(df),
                "columns": list(df.columns),
                "data_types": df.dtypes.astype(str).to_dict(),
                "missing_values": df.isnull().sum().to_dict()
            })

        # Text documents
        elif processed_file["content_type"] == "text":

            text = processed_file["data"]

            response.update({
                "characters": len(text),
                "words": len(text.split()),
                "preview": text[:500]
            })

        # General JSON content
        elif processed_file["content_type"] == "json":

            response.update({
                "preview": json.dumps(
                    processed_file["data"],
                    ensure_ascii=False
                )[:500]
            })

        # Store successfully processed content
        app.state.uploaded_file = processed_file

        # Maintain compatibility with existing data analysis
        app.state.df = (
            processed_file["data"]
            if processed_file["content_type"] == "structured"
            else None
        )

        return response

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail="An unexpected file processing error occurred."
        ) from e

    finally:

        await file.close()

# -----------------------------
# Question Model
# -----------------------------

class QuestionRequest(BaseModel):
    question: str
    use_file: bool = True


# -----------------------------
# Ask Question
# -----------------------------


@app.post("/ask")
async def ask_question(request: QuestionRequest):

    try:

        if not request.question.strip():
            raise InvalidInputError(
                "Question cannot be empty."
            )

        uploaded_file = (
            app.state.uploaded_file
            if request.use_file
            else None
        )

        if request.use_file and uploaded_file is None:
            raise InvalidInputError(
                "Please upload a file first."
            )

        routed_response = route_question(
            request.question,
            uploaded_file
        )

    except OmniAgentError:
        raise

    except ValueError:
        raise InvalidInputError(
            "Unable to process the supplied input."
        )

    except Exception as e:
        raise AIServiceError(
            "Unable to process your request. "
            "Please try again."
        ) from e

    if routed_response["response_type"] == "text":

        return format_response(
            routed_response,
            question=request.question
        )

    # Keep the existing structured data analysis
    # pipeline below this line.

    # Existing Structured Data Analysis

    df = uploaded_file["data"]


    # Dataset information for Gemini
    schema = {
        "columns": list(df.columns),
        "data_types": df.dtypes.astype(str).to_dict(),
        "rows": len(df)
    }

    prompt = f"""
You are an AI Data Analyst.

You are given this dataset:

{schema}

User question:
{request.question}

Your job is ONLY to create an analysis plan.

IMPORTANT RULES:

1. Return ONLY valid JSON.
2. Do not use markdown.
3. Do not use code fences.
4. operation MUST be "groupby".
5. dimension MUST be an existing column from the dataset.
6. measure MUST be an existing column from the dataset.
7. aggregation MUST be one of:
   - "sum"
   - "mean"
   - "count"
8. chart_type MUST be one of:
   - "bar"
   - "line"
   - "pie"

IMPORTANT RULES FOR limit:

- If the user explicitly asks for "top 10", set limit to 10.
- If the user explicitly asks for "top 5", set limit to 5.
- If the user explicitly asks for "top N", set limit to that number.
- If the user does NOT ask for top N, set limit to null.
- NEVER set limit to 10 by default.
- A normal "show me" question MUST use limit null.

Return JSON with these fields:

operation
dimension
measure
aggregation
limit
chart_type
"""

    try:

        # Gemini understands the question
        ai_response = ask_gemini(prompt)

        if not ai_response:
            raise ValueError("Gemini returned an empty response.")

        ai_response = ai_response.strip()

        # Remove markdown code fences if Gemini adds them
        ai_response = re.sub(
            r"^```(?:json)?\s*",
            "",
            ai_response,
            flags=re.IGNORECASE
        )

        ai_response = re.sub(
            r"\s*```$",
            "",
            ai_response
        )

        ai_response = ai_response.strip()

        # If Gemini adds extra text, extract JSON object
        if not ai_response.startswith("{"):
            start = ai_response.find("{")
            end = ai_response.rfind("}")

            if start == -1 or end == -1:
                raise ValueError(
                    f"Gemini did not return valid JSON: {ai_response}"
                )

            ai_response = ai_response[start:end + 1]

        # Convert Gemini response to Python dictionary
        analysis_plan = json.loads(ai_response)

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Gemini returned an invalid analysis plan."
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Gemini analysis failed: {str(e)}"
        )


    # -----------------------------
    # Validate analysis plan
    # -----------------------------

    operation = analysis_plan.get("operation")
    dimension = analysis_plan.get("dimension")
    measure = analysis_plan.get("measure")
    aggregation = analysis_plan.get("aggregation")
    chart_type = analysis_plan.get("chart_type")


    if operation != "groupby":
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported operation: {operation}"
        )


    if dimension not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Column '{dimension}' not found in dataset."
        )


    if measure not in df.columns:
        raise HTTPException(
            status_code=400,
            detail=f"Column '{measure}' not found in dataset."
        )


    if aggregation not in ["sum", "mean", "count"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported aggregation: {aggregation}"
        )


    if chart_type not in ["bar", "line", "pie"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported chart type: {chart_type}"
        )


    # -----------------------------
    # Pandas performs analysis
    # -----------------------------

    try:

        result = analyze_data(
            df,
            analysis_plan
        )

    except Exception as e:

        raise HTTPException(
            status_code=400,
            detail=f"Data analysis failed: {str(e)}"
        )


    # -----------------------------
    # Generate chart
    # -----------------------------

    try:

        chart = generate_chart(
            result,
            chart_type,
            dimension,
            measure,
            aggregation
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Chart generation failed: {str(e)}"
        )


    # -----------------------------
    # Generate dynamic insights
    # -----------------------------

    sorted_result = result.sort_values(
        by=measure,
        ascending=False
    ).reset_index(drop=True)

    top_row = sorted_result.iloc[0]

    top_category = str(top_row[dimension])
    top_value = top_row[measure]

    bottom_row = sorted_result.iloc[-1]

    bottom_category = str(bottom_row[dimension])
    bottom_value = bottom_row[measure]

    insights = []

    if aggregation == "count":

        total_count = result[measure].sum()
        category_count = len(result)

        top_percentage = (
            (top_value / total_count) * 100
            if total_count > 0
            else 0
        )

        insights.append(
            f"{top_category} has the highest number of vehicles "
            f"with {int(top_value):,} vehicles."
        )

        insights.append(
            f"{bottom_category} has the lowest number of vehicles "
            f"with {int(bottom_value):,} vehicles."
        )

        insights.append(
            f"The dataset contains {int(total_count):,} vehicles "
            f"across {category_count} categories."
        )

        insights.append(
            f"{top_category} represents approximately "
            f"{top_percentage:.1f}% of the vehicles in the dataset."
        )

    elif aggregation == "mean":

        overall_average = result[measure].mean()

        difference = top_value - bottom_value

        insights.append(
            f"{top_category} has the highest average {measure.lower()} "
            f"at {top_value:,.1f}."
        )

        insights.append(
            f"{bottom_category} has the lowest average {measure.lower()} "
            f"at {bottom_value:,.1f}."
        )

        insights.append(
            f"The average {measure.lower()} across all "
            f"{len(result)} categories is {overall_average:,.1f}."
        )

        insights.append(
            f"The difference between the highest and lowest "
            f"average is {difference:,.1f}."
        )

    elif aggregation == "sum":

        total_value = result[measure].sum()

        insights.append(
            f"{top_category} has the highest total {measure.lower()} "
            f"at {top_value:,.1f}."
        )

        insights.append(
            f"{bottom_category} has the lowest total {measure.lower()} "
            f"at {bottom_value:,.1f}."
        )

        insights.append(
            f"The total {measure.lower()} across all categories "
            f"is {total_value:,.1f}."
        )

        insights.append(
            f"The analysis compares {len(result)} "
            f"{dimension.lower()} categories."
        )

    else:

        insights.append(
            f"The analysis compares {len(result)} "
            f"{dimension.lower()} categories."
        )


    # -----------------------------
    # Final response
    # -----------------------------

    
        return format_response({
        "question": request.question,
        "intent": routed_response.get("intent"),
        "response_type": "structured",
        "source": "data_analysis",
        "filename": uploaded_file.get("filename"),
        "chart": chart,
        "insights": insights,
        "data": result.to_dict(orient="records")
    })


    # Final Response

    return format_response({
        "question": request.question,
        "intent": routed_response.get("intent"),
        "response_type": "structured",
        "source": "data_analysis",
        "filename": uploaded_file.get("filename"),
        "chart": chart,
        "insights": insights,
        "data": result.to_dict(orient="records")
    })


# ----------------------------------
# Capabilities API
# ----------------------------------

@app.get("/capabilities")
def get_capabilities():

    supported = get_supported_capabilities()

    unsupported = get_unsupported_capabilities()

    return {
        "application": "OmniAgent AI",
        "supported_count": len(supported),
        "unsupported_count": len(unsupported),
        "supported_capabilities": supported,
        "unsupported_capabilities": unsupported
    }

