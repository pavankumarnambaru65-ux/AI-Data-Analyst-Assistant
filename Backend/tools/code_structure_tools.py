
import ast
import re

from tools.code_file_tools import read_code_file
from tools.code_language_tools import (
    identify_programming_language
)


MAX_SOURCE_CHARACTERS = 100000


def extract_python_structure(code):

    try:
        tree = ast.parse(code)

    except SyntaxError as error:

        return {
            "status": "syntax_error",
            "language": "Python",
            "error_message": error.msg,
            "error_line": error.lineno,
            "error_column": error.offset
        }

    functions = []
    classes = []
    imports = []
    return_count = 0

    for node in ast.walk(tree):

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            parameters = [
                arg.arg
                for arg in node.args.posonlyargs
            ]

            parameters.extend(
                arg.arg
                for arg in node.args.args
            )

            if node.args.vararg:
                parameters.append(
                    "*" + node.args.vararg.arg
                )

            parameters.extend(
                arg.arg
                for arg in node.args.kwonlyargs
            )

            if node.args.kwarg:
                parameters.append(
                    "**" + node.args.kwarg.arg
                )

            functions.append({
                "name": node.name,
                "parameters": parameters,
                "line_number": node.lineno,
                "end_line": node.end_lineno,
                "is_async": isinstance(
                    node,
                    ast.AsyncFunctionDef
                ),
                "docstring": ast.get_docstring(node)
            })

        elif isinstance(node, ast.ClassDef):

            classes.append({
                "name": node.name,
                "line_number": node.lineno,
                "end_line": node.end_lineno,
                "methods": [
                    item.name
                    for item in node.body
                    if isinstance(
                        item,
                        (
                            ast.FunctionDef,
                            ast.AsyncFunctionDef
                        )
                    )
                ]
            })

        elif isinstance(node, ast.Import):

            imports.extend(
                alias.name
                for alias in node.names
            )

        elif isinstance(node, ast.ImportFrom):

            module = (
                "." * node.level
                + (node.module or "")
            )

            imports.append(module)

        elif isinstance(node, ast.Return):

            return_count += 1

    functions.sort(
        key=lambda item: item["line_number"]
    )

    classes.sort(
        key=lambda item: item["line_number"]
    )

    return {
        "status": "success",
        "language": "Python",
        "analysis_method": "AST",
        "functions": functions,
        "classes": classes,
        "imports": sorted(set(imports)),
        "function_count": len(functions),
        "class_count": len(classes),
        "import_count": len(set(imports)),
        "return_statement_count": return_count
    }


def extract_sql_structure(code, language="SQL"):

    # Mask common SQL comments and quoted strings.
    # This is a heuristic, not a complete SQL lexer.
    masked_code = re.sub(
        r"'(?:''|[^'])*'|--[^\n]*|/\*[\s\S]*?\*/",
        lambda match: "".join(
            "\n" if char == "\n" else " "
            for char in match.group()
        ),
        code
    )

    flags = re.IGNORECASE | re.MULTILINE

    object_patterns = {
        "procedures":
            r"\bPROCEDURE\s+([\w$#]+)",
        "functions":
            r"\bFUNCTION\s+([\w$#]+)",
        "packages":
            r"\bPACKAGE\s+(?:BODY\s+)?([\w$#]+)",
        "triggers":
            r"\bTRIGGER\s+([\w$#]+)",
        "cursors":
            r"\bCURSOR\s+([\w$#]+)"
    }

    objects = {}

    for name, pattern in object_patterns.items():

        matches = re.findall(
            pattern,
            masked_code,
            flags
        )

        objects[name] = sorted(
            set(item.upper() for item in matches)
        )

    operation_patterns = {
        "SELECT": r"\bSELECT\b",
        "INSERT": r"\bINSERT\s+INTO\b",
        "UPDATE": r"\bUPDATE\s+[\w.$#]+\s+SET\b",
        "DELETE": r"\bDELETE\s+FROM\b",
        "MERGE": r"\bMERGE\s+INTO\b",
        "COMMIT": r"\bCOMMIT\b",
        "ROLLBACK": r"\bROLLBACK\b",
        "CREATE": r"\bCREATE\b",
        "ALTER": r"\bALTER\b",
        "DROP": r"\bDROP\b"
    }

    operations = {}

    for operation, pattern in operation_patterns.items():

        count = len(
            re.findall(
                pattern,
                masked_code,
                flags
            )
        )

        if count:
            operations[operation] = count

    table_patterns = [
        r"\bFROM\s+([\w.$#]+)",
        r"\bJOIN\s+([\w.$#]+)",
        r"\bINSERT\s+INTO\s+([\w.$#]+)",
        r"\bUPDATE\s+([\w.$#]+)\s+SET\b",
        r"\bMERGE\s+INTO\s+([\w.$#]+)"
    ]

    tables = set()

    for pattern in table_patterns:

        matches = re.findall(
            pattern,
            masked_code,
            flags
        )

        tables.update(
            item.upper()
            for item in matches
        )

    return {
        "status": "success",
        "language": language,
        "analysis_method": "regex_heuristic",
        **objects,
        "procedure_count":
            len(objects["procedures"]),
        "function_count":
            len(objects["functions"]),
        "package_count":
            len(objects["packages"]),
        "trigger_count":
            len(objects["triggers"]),
        "cursor_count":
            len(objects["cursors"]),
        "database_operations": operations,
        "referenced_tables": sorted(tables),
        "has_exception_handling": bool(
            re.search(
                r"\bEXCEPTION\s+WHEN\b",
                masked_code,
                flags
            )
        ),
        "uses_bulk_collect": bool(
            re.search(
                r"\bBULK\s+COLLECT\b",
                masked_code,
                flags
            )
        ),
        "uses_forall": bool(
            re.search(
                r"\bFORALL\b",
                masked_code,
                flags
            )
        )
    }


def extract_generic_structure(code, language):

    function_patterns = [
        r"\bfunction\s+(\w+)\s*\(",
        r"\b(?:const|let|var)\s+(\w+)\s*="
        r"\s*(?:async\s+)?"
        r"(?:\([^)]*\)|\w+)\s*=>"
    ]

    functions = set()

    for pattern in function_patterns:

        functions.update(
            re.findall(pattern, code)
        )

    classes = sorted(
        set(
            re.findall(
                r"\bclass\s+(\w+)",
                code
            )
        )
    )

    return {
        "status": "success",
        "language": language,
        "analysis_method": "basic_regex_heuristic",
        "functions": sorted(functions),
        "classes": classes,
        "function_count": len(functions),
        "class_count": len(classes),
        "analysis_level": "limited"
    }


def extract_code_structure(filename, code):

    if not isinstance(code, str):

        raise ValueError(
            "Source code must be a string."
        )

    if not code.strip():

        raise ValueError(
            "Source code cannot be empty."
        )

    if len(code) > MAX_SOURCE_CHARACTERS:

        raise ValueError(
            "Source code exceeds the analysis limit."
        )

    language_result = identify_programming_language(
        filename,
        code
    )

    language = language_result[
        "detected_language"
    ]

    if language == "Python":

        structure = extract_python_structure(
            code
        )

    elif language in ("SQL", "Oracle PL/SQL"):

        structure = extract_sql_structure(
            code,
            language
        )

    else:

        structure = extract_generic_structure(
            code,
            language
        )

    return {
        "status": structure["status"],
        "tool": "code_structure_extractor",
        "filename": filename,
        "language": language,
        "total_lines": len(code.splitlines()),
        "character_count": len(code),
        "language_mismatch":
            language_result["language_mismatch"],
        "structure": structure,
        "code_executed": False,
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def extract_code_file_structure(
    filename,
    file_content
):

    file_result = read_code_file(
        filename,
        file_content
    )

    return extract_code_structure(
        file_result["filename"],
        file_result["code"]
    )


def get_code_structure_capabilities():

    return {
        "tool": "code_structure_extractor",
        "python_ast_analysis": True,
        "sql_structure_extraction": True,
        "plsql_structure_extraction": True,
        "generic_regex_extraction": True,
        "function_extraction": True,
        "class_extraction": True,
        "python_parameter_extraction": True,
        "python_import_extraction": True,
        "database_operation_extraction": True,
        "table_reference_extraction": True,
        "maximum_source_characters":
            MAX_SOURCE_CHARACTERS,
        "code_execution": False,
        "external_llm_required": False
    }
