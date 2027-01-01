
from time import perf_counter

from tools.code_file_tools import read_code_file

from tools.code_language_tools import (
    identify_code_file
)

from tools.code_structure_tools import (
    extract_code_file_structure
)

from tools.code_analysis_tools import (
    analyze_code_file
)


# Generate consolidated code quality report

def generate_code_quality_report(
    filename,
    file_content
):

    start_time = perf_counter()

    # Step 1: Read source file

    file_result = read_code_file(
        filename,
        file_content
    )

    # Step 2: Identify programming language

    language_result = identify_code_file(
        filename,
        file_content
    )

    # Step 3: Extract code structure

    structure_result = extract_code_file_structure(
        filename,
        file_content
    )

    structure = structure_result["structure"]

    # Step 4: Perform static analysis

    analysis = analyze_code_file(
        filename,
        file_content
    )

    summary = analysis["summary"]

    errors = summary["errors"]

    warnings = summary["warnings"]

    info = summary["info"]

    # Step 5: Determine code quality status

    if analysis["analysis_status"] == "unsupported_language":

        quality_status = "not_assessed"

    elif errors > 0:

        quality_status = "critical"

    elif warnings > 0:

        quality_status = "needs_improvement"

    elif info > 0:

        quality_status = "suggestions_available"

    else:

        quality_status = "no_issues_detected"

    # Step 6: Generate consolidated report

    return {

        "status": "success",

        "tool": "code_quality_report",

        "filename": filename,

        "language": language_result[
            "detected_language"
        ],

        "language_mismatch": language_result[
            "language_mismatch"
        ],

        "file_size_bytes": file_result[
            "file_size_bytes"
        ],

        "total_lines": file_result[
            "total_lines"
        ],

        "function_count": structure.get(
            "function_count"
        ),

        "class_count": structure.get(
            "class_count"
        ),

        "procedure_count": structure.get(
            "procedure_count"
        ),

        "package_count": structure.get(
            "package_count"
        ),

        "referenced_tables": structure.get(
            "referenced_tables", []
        ),

        "syntax_valid": analysis[
            "syntax_valid"
        ],

        "analysis_method": analysis[
            "analysis_method"
        ],

        "total_issues": summary[
            "total_issues"
        ],

        "errors": errors,

        "warnings": warnings,

        "info": info,

        "quality_status": quality_status,

        "issues": analysis["issues"],

        "code_executed": False,

        "external_llm_used": False,

        "content_is_untrusted": True,

        "execution_time_seconds": round(
            perf_counter() - start_time, 4
        )
    }


# Get code quality reporting capabilities

def get_code_quality_capabilities():

    return {

        "tool": "code_quality_report",

        "file_validation": True,

        "language_identification": True,

        "structure_extraction": True,

        "static_analysis": True,

        "issue_classification": True,

        "quality_reporting": True,

        "performance_monitoring": True,

        "supported_quality_statuses": [
            "critical",
            "needs_improvement",
            "suggestions_available",
            "no_issues_detected",
            "not_assessed"
        ],

        "detailed_analysis_languages": [
            "Python",
            "SQL",
            "Oracle PL/SQL"
        ],

        "code_execution": False,

        "external_llm_required": False
    }
