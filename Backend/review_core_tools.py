
import ast

from pathlib import Path


TOOLS_DIRECTORY = (
    Path(__file__).resolve().parent / "tools"
)


def review_core_tools():

    if not TOOLS_DIRECTORY.is_dir():

        raise FileNotFoundError(
            "Tools directory not found."
        )

    python_files = sorted(
        TOOLS_DIRECTORY.rglob("*.py")
    )

    total_modules = 0
    total_functions = 0
    total_public_functions = 0
    total_classes = 0
    failed_modules = []

    print("=" * 65)
    print("OMNIAGENT AI - CORE TOOLS INVENTORY")
    print("=" * 65)

    for file_path in python_files:

        if file_path.name == "__init__.py":
            continue

        if "__pycache__" in file_path.parts:
            continue

        try:

            source_code = file_path.read_text(
                encoding="utf-8"
            )

            tree = ast.parse(source_code)

        except (SyntaxError, UnicodeError, OSError):

            failed_modules.append(
                str(file_path.relative_to(
                    TOOLS_DIRECTORY
                ))
            )

            continue

        functions = [

            node.name

            for node in tree.body

            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef
                )
            )
        ]

        public_functions = [

            name

            for name in functions

            if not name.startswith("_")
        ]

        classes = [

            node.name

            for node in tree.body

            if isinstance(node, ast.ClassDef)
        ]

        total_modules += 1

        total_functions += len(functions)

        total_public_functions += len(
            public_functions
        )

        total_classes += len(classes)

        relative_path = file_path.relative_to(
            TOOLS_DIRECTORY
        )

        print(f"\nModule: {relative_path}")

        print(f"Functions: {len(functions)}")

        print(
            f"Public functions: "
            f"{len(public_functions)}"
        )

        print(f"Classes: {len(classes)}")

        for function_name in public_functions:

            print(f"  - {function_name}")

    print("\n" + "=" * 65)
    print("INVENTORY SUMMARY")
    print("=" * 65)

    print("Total modules:", total_modules)

    print("Total functions:", total_functions)

    print(
        "Total public functions:",
        total_public_functions
    )

    print("Total classes:", total_classes)

    print(
        "Failed modules:",
        len(failed_modules)
    )

    for module in failed_modules:

        print(f"  - {module}")

    print("External API calls: 0")
    print("Scanned source code executed: No")

    print("=" * 65)


if __name__ == "__main__":

    review_core_tools()
