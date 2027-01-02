
import sys
import platform
import subprocess

from pathlib import Path
from importlib.metadata import (
    version,
    PackageNotFoundError
)


REQUIRED_PACKAGES = {

    "Backend": [
        "fastapi",
        "uvicorn",
        "python-multipart"
    ],

    "Validation": [
        "pydantic"
    ],

    "Generative AI": [
        "google-genai"
    ],

    "Data Analysis": [
        "pandas",
        "numpy"
    ],

    "Visualization": [
        "matplotlib"
    ],

    "Document Processing": [
        "pymupdf",
        "python-docx",
        "openpyxl"
    ],

    "Vector Database": [
        "chromadb"
    ],

    "File Generation": [
        "reportlab",
        "python-pptx"
    ],

    "External APIs": [
        "httpx"
    ],

    "Web Research": [
        "tavily-python"
    ],

    "Gmail Integration": [
        "google-api-python-client",
        "google-auth",
        "google-auth-oauthlib"
    ],

    "Configuration": [
        "python-dotenv"
    ]
}


FUTURE_PACKAGES = [
    "langchain",
    "langgraph",
    "langchain-google-genai"
]


def get_package_version(package_name):

    try:

        return version(package_name)

    except PackageNotFoundError:

        return None


def review_dependencies():

    installed_count = 0

    missing_packages = []

    print("=" * 65)
    print("OMNIAGENT AI - DEPENDENCY REVIEW")
    print("=" * 65)

    print("\nENVIRONMENT INFORMATION")

    print("Python:", platform.python_version())

    print("Operating System:", platform.system())

    print("Architecture:", platform.machine())

    print("Python Executable:", sys.executable)

    print(
        "Virtual Environment:",
        sys.prefix != sys.base_prefix
    )

    print(
        "Python 3.12:",
        sys.version_info[:2] == (3, 12)
    )

    print("\nREQUIRED PACKAGES")

    for category, packages in (
        REQUIRED_PACKAGES.items()
    ):

        print(f"\n{category}")

        for package in packages:

            installed_version = (
                get_package_version(package)
            )

            if installed_version is None:

                missing_packages.append(package)

                print(f"  [MISSING] {package}")

            else:

                installed_count += 1

                print(
                    f"  [OK] {package}"
                    f" == {installed_version}"
                )

    print("\nFUTURE INTEGRATION PACKAGES")

    for package in FUTURE_PACKAGES:

        installed_version = (
            get_package_version(package)
        )

        if installed_version is None:

            print(f"  [PLANNED] {package}")

        else:

            print(
                f"  [INSTALLED] {package}"
                f" == {installed_version}"
            )

    print("\nDEPENDENCY CONFLICT CHECK")

    try:

        result = subprocess.run(

            [
                sys.executable,
                "-m",
                "pip",
                "check"
            ],

            capture_output=True,

            text=True,

            timeout=60,

            check=False
        )

        dependency_check_passed = (
            result.returncode == 0
        )

        print(result.stdout.strip())

        if result.stderr.strip():

            print(result.stderr.strip())

    except (
        OSError,
        subprocess.TimeoutExpired
    ):

        dependency_check_passed = False

        print("Unable to complete pip check.")

    requirements_file = (
        Path(__file__).resolve().parent
        / "requirements.txt"
    )

    pydantic_version = get_package_version(
        "pydantic"
    )

    pydantic_v2 = (
        pydantic_version is not None
        and pydantic_version.split(".")[0] == "2"
    )

    print("\n" + "=" * 65)
    print("DEPENDENCY REVIEW SUMMARY")
    print("=" * 65)

    print(
        "Required packages:",
        installed_count + len(missing_packages)
    )

    print("Installed packages:", installed_count)

    print(
        "Missing packages:",
        len(missing_packages)
    )

    for package in missing_packages:

        print(f"  - {package}")

    print(
        "Dependency check passed:",
        dependency_check_passed
    )

    print(
        "Requirements file exists:",
        requirements_file.is_file()
    )

    print("Pydantic v2:", pydantic_v2)

    print("External API calls: 0")

    print("Packages modified: No")

    print("=" * 65)


if __name__ == "__main__":

    review_dependencies()
