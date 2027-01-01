
import re
from pathlib import Path

from tools.code_file_tools import read_code_file


LANGUAGE_EXTENSIONS = {
    ".py": "Python",
    ".sql": "SQL",
    ".pls": "Oracle PL/SQL",
    ".pks": "Oracle PL/SQL",
    ".pkb": "Oracle PL/SQL",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".java": "Java",
    ".html": "HTML",
    ".css": "CSS",
    ".c": "C",
    ".cpp": "C++",
    ".h": "C/C++ Header",
    ".hpp": "C++",
    ".sh": "Shell Script"
}


LANGUAGE_PATTERNS = {

    "Oracle PL/SQL": [
        r"\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:PROCEDURE|FUNCTION|PACKAGE|TRIGGER)\b",
        r"\bDBMS_OUTPUT\b",
        r"\bBULK\s+COLLECT\b",
        r"\bFORALL\b",
        r"%TYPE\b",
        r"%ROWTYPE\b",
        r"\bEXCEPTION\s+WHEN\b",
        r"\bDECLARE\b[\s\S]*?\bBEGIN\b"
    ],

    "Python": [
        r"^\s*def\s+\w+\s*\(",
        r"^\s*from\s+\w+\s+import\b",
        r"^\s*import\s+\w+",
        r"^\s*class\s+\w+.*:",
        r"\bprint\s*\("
    ],

    "SQL": [
        r"\bSELECT\b[\s\S]*?\bFROM\b",
        r"\bINSERT\s+INTO\b",
        r"\bUPDATE\b[\s\S]*?\bSET\b",
        r"\bDELETE\s+FROM\b",
        r"\bCREATE\s+TABLE\b"
    ],

    "JavaScript": [
        r"\bconsole\.log\s*\(",
        r"\b(?:const|let|var)\s+\w+\s*=",
        r"\bfunction\s+\w+\s*\(",
        r"=>"
    ],

    "TypeScript": [
        r"\binterface\s+\w+\s*\{",
        r"\btype\s+\w+\s*=",
        r"\b(?:let|const)\s+\w+\s*:\s*\w+"
    ],

    "Java": [
        r"\bpublic\s+class\s+\w+",
        r"\bpublic\s+static\s+void\s+main\b",
        r"\bSystem\.out\.println\b",
        r"\bimport\s+java\."
    ],

    "HTML": [
        r"<!DOCTYPE\s+html",
        r"<html\b",
        r"<body\b",
        r"<head\b"
    ],

    "CSS": [
        r"\bbackground-color\s*:",
        r"\bfont-size\s*:",
        r"\bmargin\s*:",
        r"\bpadding\s*:"
    ],

    "C": [
        r"#include\s*<stdio\.h>",
        r"\bprintf\s*\(",
        r"\bscanf\s*\("
    ],

    "C++": [
        r"#include\s*<iostream>",
        r"\bstd::",
        r"\busing\s+namespace\s+std\b"
    ],

    "Shell Script": [
        r"^#![^\n]*(?:bash|zsh|/sh)\b",
        r"^\s*echo\s+",
        r"^\s*export\s+\w+="
    ]
}


def detect_language_from_extension(filename):

    if not isinstance(filename, str):
        raise ValueError("Filename must be a string.")

    extension = Path(filename).suffix.lower()

    return LANGUAGE_EXTENSIONS.get(
        extension,
        "Unknown"
    )


def detect_language_from_content(code):

    if not isinstance(code, str):
        raise ValueError("Source code must be a string.")

    if not code.strip():
        raise ValueError("Source code cannot be empty.")

    scores = {}

    for language, patterns in LANGUAGE_PATTERNS.items():

        score = sum(
            1 for pattern in patterns
            if re.search(
                pattern,
                code,
                re.IGNORECASE | re.MULTILINE
            )
        )

        if score > 0:
            scores[language] = score

    ranked_languages = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    if not ranked_languages:

        return {
            "detected_language": "Unknown",
            "matched_patterns": 0,
            "ambiguous": False,
            "language_scores": {}
        }

    language, score = ranked_languages[0]

    ambiguous = (
        len(ranked_languages) > 1
        and ranked_languages[1][1] == score
    )

    return {
        "detected_language":
            "Unknown" if ambiguous else language,
        "matched_patterns": score,
        "ambiguous": ambiguous,
        "language_scores": dict(ranked_languages)
    }


def identify_programming_language(filename, code):

    extension_language = detect_language_from_extension(
        filename
    )

    content_result = detect_language_from_content(
        code
    )

    content_language = content_result[
        "detected_language"
    ]

    scores = content_result["language_scores"]

    if (
        extension_language == "SQL"
        and scores.get("Oracle PL/SQL", 0) > 0
    ):

        detected_language = "Oracle PL/SQL"
        detection_method = "extension_and_plsql_patterns"

    elif extension_language == "Unknown":

        detected_language = content_language
        detection_method = "content_patterns"

    elif extension_language == content_language:

        detected_language = extension_language
        detection_method = "extension_and_content"

    else:

        detected_language = extension_language
        detection_method = "file_extension"

    language_mismatch = (
        extension_language != "Unknown"
        and content_language != "Unknown"
        and extension_language != content_language
        and not (
            extension_language == "SQL"
            and detected_language == "Oracle PL/SQL"
        )
    )

    return {
        "status": "success",
        "tool": "code_language_detector",
        "filename": filename,
        "detected_language": detected_language,
        "extension_language": extension_language,
        "content_language": content_language,
        "detection_method": detection_method,
        "matched_patterns":
            scores.get(detected_language, 0),
        "language_scores": scores,
        "ambiguous_content":
            content_result["ambiguous"],
        "language_mismatch": language_mismatch,
        "code_executed": False,
        "external_llm_used": False
    }


def identify_code_file(filename, file_content):

    file_result = read_code_file(
        filename,
        file_content
    )

    language_result = identify_programming_language(
        file_result["filename"],
        file_result["code"]
    )

    return {
        **language_result,
        "file_size_bytes":
            file_result["file_size_bytes"],
        "total_lines":
            file_result["total_lines"]
    }


def get_language_detection_capabilities():

    return {
        "tool": "code_language_detector",
        "supported_languages": sorted(
            set(LANGUAGE_EXTENSIONS.values())
        ),
        "supported_extensions": sorted(
            LANGUAGE_EXTENSIONS
        ),
        "extension_based_detection": True,
        "pattern_based_detection": True,
        "oracle_plsql_detection": True,
        "mismatch_detection": True,
        "code_execution": False,
        "external_llm_required": False
    }
