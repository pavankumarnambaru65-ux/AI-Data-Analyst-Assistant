
import ast
import re
from time import perf_counter

from tools.code_file_tools import read_code_file

from tools.code_language_tools import (
    identify_programming_language
)


MAX_ANALYSIS_CHARACTERS = 100000


def create_issue(
    rule_id,
    severity,
    message,
    line_number,
    suggestion
):

    return {
        "rule_id": rule_id,
        "severity": severity,
        "message": message,
        "line_number": line_number,
        "suggestion": suggestion
    }


def analyze_python_code(code):

    issues = []

    try:

        tree = ast.parse(code)

        # Compile for additional syntax checks.
        # The compiled code is never executed.
        compile(tree, "<uploaded_source>", "exec")

    except SyntaxError as error:

        issues.append(
            create_issue(
                "PY001",
                "error",
                error.msg,
                error.lineno,
                "Correct the Python syntax."
            )
        )

        return {
            "language": "Python",
            "analysis_method": "AST",
            "syntax_valid": False,
            "issues": issues
        }

    for node in ast.walk(tree):

        # Bare except
        if isinstance(node, ast.ExceptHandler):

            if node.type is None:

                issues.append(
                    create_issue(
                        "PY002",
                        "warning",
                        "Bare except block detected.",
                        node.lineno,
                        "Catch specific exception types."
                    )
                )

        # Mutable default arguments
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            defaults = (
                node.args.defaults
                + node.args.kw_defaults
            )

            for default in defaults:

                if isinstance(
                    default,
                    (ast.List, ast.Dict, ast.Set)
                ):

                    issues.append(
                        create_issue(
                            "PY003",
                            "warning",
                            "Mutable default argument detected.",
                            default.lineno,
                            "Use None and initialize inside the function."
                        )
                    )

        # Potential division by zero
        if isinstance(node, ast.BinOp):

            if isinstance(
                node.op,
                (ast.Div, ast.FloorDiv, ast.Mod)
            ):

                if (
                    isinstance(node.right, ast.Constant)
                    and isinstance(
                        node.right.value,
                        (int, float, complex)
                    )
                    and node.right.value == 0
                ):

                    issues.append(
                        create_issue(
                            "PY004",
                            "warning",
                            "Potential division by zero.",
                            node.lineno,
                            "Ensure the denominator is non-zero."
                        )
                    )

        # eval and exec usage
        if isinstance(node, ast.Call):

            if isinstance(node.func, ast.Name):

                if node.func.id in ("eval", "exec"):

                    issues.append(
                        create_issue(
                            "PY005",
                            "warning",
                            f"{node.func.id}() usage detected.",
                            node.lineno,
                            "Avoid executing untrusted input."
                        )
                    )

        # Wildcard imports
        if isinstance(node, ast.ImportFrom):

            if any(
                alias.name == "*"
                for alias in node.names
            ):

                issues.append(
                    create_issue(
                        "PY006",
                        "info",
                        "Wildcard import detected.",
                        node.lineno,
                        "Import only the required names."
                    )
                )

    return {
        "language": "Python",
        "analysis_method": "AST",
        "syntax_valid": True,
        "issues": issues
    }


def mask_sql_comments_and_strings(code):

    return re.sub(
        r"'(?:''|[^'])*'|--[^\n]*|/\*[\s\S]*?\*/",
        lambda match: "".join(
            "\n" if char == "\n" else " "
            for char in match.group()
        ),
        code
    )


def analyze_sql_code(code, language="SQL"):

    issues = []

    masked_code = mask_sql_comments_and_strings(
        code
    )

    flags = re.IGNORECASE | re.MULTILINE

    rules = [

        (
            "SQL001",
            "warning",
            r"\bWHEN\s+OTHERS\s+THEN\s+NULL\s*;",
            "Exception may be silently suppressed.",
            "Handle, log or re-raise the exception appropriately."
        ),

        (
            "SQL002",
            "info",
            r"\bSELECT\s+\*\s+FROM\b",
            "SELECT * usage detected.",
            "Select only the required columns when practical."
        ),

        (
            "SQL003",
            "info",
            r"\bEXECUTE\s+IMMEDIATE\b",
            "Dynamic SQL usage detected.",
            "Use bind variables and validate dynamic identifiers."
        ),

        (
            "SQL004",
            "warning",
            r"\bLOOP\b(?:(?!\bEND\s+LOOP\b)[\s\S])*?\bCOMMIT\b",
            "Possible COMMIT inside a loop.",
            "Review transaction boundaries and consistency."
        )

    ]

    for rule in rules:

        (
            rule_id,
            severity,
            pattern,
            message,
            suggestion
        ) = rule

        for match in re.finditer(
            pattern,
            masked_code,
            flags
        ):

            line_number = (
                masked_code.count(
                    "\n", 0, match.start()
                ) + 1
            )

            issues.append(
                create_issue(
                    rule_id,
                    severity,
                    message,
                    line_number,
                    suggestion
                )
            )

    # Potential UPDATE or DELETE without WHERE

    dml_pattern = (
        r"\b(?:UPDATE\s+[\w.$#]+\s+SET\b"
        r"|DELETE\s+FROM\s+[\w.$#]+)"
        r"[^;]*;"
    )

    for match in re.finditer(
        dml_pattern,
        masked_code,
        flags
    ):

        statement = match.group()

        if not re.search(
            r"\bWHERE\b",
            statement,
            flags
        ):

            operation = (
                "UPDATE"
                if statement.upper().startswith("UPDATE")
                else "DELETE"
            )

            line_number = (
                masked_code.count(
                    "\n", 0, match.start()
                ) + 1
            )

            issues.append(
                create_issue(
                    "SQL005",
                    "warning",
                    f"{operation} without an apparent WHERE clause.",
                    line_number,
                    "Verify whether modifying all rows is intended."
                )
            )

    return {
        "language": language,
        "analysis_method": "regex_heuristic",
        "syntax_valid": None,
        "issues": issues
    }


def analyze_generic_code(code, language):

    return {
        "language": language,
        "analysis_method": "unsupported",
        "syntax_valid": None,
        "issues": [],
        "message": (
            "Detailed static analysis is not "
            "implemented for this language."
        )
    }


def summarize_issues(issues):

    return {
        "total_issues": len(issues),

        "errors": sum(
            issue["severity"] == "error"
            for issue in issues
        ),

        "warnings": sum(
            issue["severity"] == "warning"
            for issue in issues
        ),

        "info": sum(
            issue["severity"] == "info"
            for issue in issues
        )
    }


def analyze_code(filename, code):

    start_time = perf_counter()

    if not isinstance(code, str):

        raise ValueError(
            "Source code must be a string."
        )

    if not code.strip():

        raise ValueError(
            "Source code cannot be empty."
        )

    if len(code) > MAX_ANALYSIS_CHARACTERS:

        raise ValueError(
            "Source code exceeds the analysis limit."
        )

    language_result = (
        identify_programming_language(
            filename,
            code
        )
    )

    language = language_result[
        "detected_language"
    ]

    if language == "Python":

        analysis = analyze_python_code(code)

    elif language in ("SQL", "Oracle PL/SQL"):

        analysis = analyze_sql_code(
            code,
            language
        )

    else:

        analysis = analyze_generic_code(
            code,
            language
        )

    issues = analysis["issues"]

    issues.sort(
        key=lambda issue: (
            issue["line_number"] or 0
        )
    )

    summary = summarize_issues(issues)

    if analysis["analysis_method"] == "unsupported":

        analysis_status = "unsupported_language"

    elif summary["errors"] > 0:

        analysis_status = "errors_detected"

    elif summary["warnings"] > 0:

        analysis_status = "warnings_detected"

    elif summary["info"] > 0:

        analysis_status = "suggestions_available"

    else:

        analysis_status = "no_issues_detected"

    return {
        "status": "success",
        "tool": "code_analyzer",
        "filename": filename,
        "programming_language": language,
        "language_mismatch":
            language_result["language_mismatch"],
        "analysis_status": analysis_status,
        "analysis_method":
            analysis["analysis_method"],
        "syntax_valid":
            analysis["syntax_valid"],
        "summary": summary,
        "issues": issues,
        "code_executed": False,
        "external_llm_used": False,
        "content_is_untrusted": True,
        "execution_time_seconds": round(
            perf_counter() - start_time, 3
        )
    }


def analyze_code_file(filename, file_content):

    file_result = read_code_file(
        filename,
        file_content
    )

    return analyze_code(
        file_result["filename"],
        file_result["code"]
    )


def get_code_analysis_capabilities():

    return {
        "tool": "code_analyzer",
        "supported_analysis_languages": [
            "Python",
            "SQL",
            "Oracle PL/SQL"
        ],
        "python_syntax_validation": True,
        "python_ast_analysis": True,
        "sql_pattern_analysis": True,
        "plsql_pattern_analysis": True,
        "issue_classification": True,
        "line_number_detection": True,
        "improvement_suggestions": True,
        "maximum_source_characters":
            MAX_ANALYSIS_CHARACTERS,
        "code_execution": False,
        "external_llm_required": False
    }
