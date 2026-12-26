import re
from pathlib import Path
import io
import pymupdf
from docx import Document
from collections import Counter
from difflib import SequenceMatcher

STOP_WORDS = {
    "a", "an", "the", "is", "am", "are",
    "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of",
    "from", "by", "with", "as", "and",
    "or", "but", "if", "then", "than",
    "this", "that", "these", "those",
    "it", "its", "he", "she", "they",
    "we", "you", "i", "my", "your",
    "our", "their", "his", "her",
    "have", "has", "had", "do", "does",
    "did", "can", "could", "will",
    "would", "should", "may", "might",
    "must", "not", "no", "so", "very",
    "also", "such", "about", "into",
    "through", "during", "which",
    "who", "what", "when", "where",
    "how", "all", "any", "some"
}

EXTRACTION_PATTERNS = {

    "emails": (
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "phone_numbers": (
        r"(?<![\w\d])"
        r"(?:\+91[\s-]?)?"
        r"[6-9]\d{4}[\s-]?\d{5}"
        r"(?![\w\d])"
    ),

    "dates": (
        r"\b(?:"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{4}"
        r"|\d{4}-\d{2}-\d{2}"
        r")\b"
    ),

    "urls": (
        r"https?://[^\s<>\"']+"
    ),

    "currency_amounts": (
        r"(?:₹|\$|€|£|INR\b|USD\b|Rs\.?)"
        r"\s*\d[\d,]*(?:\.\d{1,2})?"
    ),

    "percentages": (
        r"\b\d+(?:\.\d+)?\s*%"
    ),

    "experience": (
        r"\b\d+(?:\.\d+)?\s*\+?\s*"
        r"(?:years?|yrs?|months?)\b"
    ),

    "invoice_numbers": (
        r"\b(?:invoice\s*(?:no\.?|number|#|:)"
        r"\s*|INV[-/])"
        r"[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*\b"
    )
}


def get_document_statistics(
    text: str,
    filename: str = None,
    file_size: int = None
):

    # Validate input

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Extract words

    words = re.findall(r"\b\w+\b", text)

    # Extract unique words

    unique_words = set(
        word.lower() for word in words
    )

    # Extract sentences

    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+", text)
        if sentence.strip()
    ]

    # Extract paragraphs

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]

    # Extract non-empty lines

    lines = [
        line for line in text.splitlines()
        if line.strip()
    ]

    # Calculate statistics

    total_words = len(words)

    total_characters = len(text)

    characters_without_spaces = len(
        re.sub(r"\s+", "", text)
    )

    average_word_length = (
        sum(len(word) for word in words)
        / total_words
        if total_words else 0
    )

    # Estimate reading time
    # Assumption: 200 words per minute

    reading_time = total_words / 200

    # Identify file extension

    file_type = (
        Path(filename).suffix.lower().lstrip(".")
        if filename else None
    )

    return {
        "filename": filename,
        "file_type": file_type,
        "file_size_bytes": file_size,
        "total_characters": total_characters,
        "characters_without_spaces": (
            characters_without_spaces
        ),
        "total_words": total_words,
        "unique_words": len(unique_words),
        "total_sentences": len(sentences),
        "total_paragraphs": len(paragraphs),
        "total_lines": len(lines),
        "average_word_length": round(
            average_word_length, 2
        ),
        "estimated_reading_time_minutes": round(
            reading_time, 2
        )
    }

def extract_pdf_content(contents: bytes):

    pages = []
    empty_pages = []

    with pymupdf.open(
        stream=contents,
        filetype="pdf"
    ) as document:

        if document.needs_pass:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        metadata = document.metadata or {}

        for page_number, page in enumerate(
            document, start=1
        ):

            page_text = page.get_text(
                sort=True
            ).strip()

            if not page_text:
                empty_pages.append(page_number)

            pages.append({
                "page_number": page_number,
                "text": page_text,
                "word_count": len(
                    re.findall(r"\b\w+\b", page_text)
                )
            })

        full_text = "\n\n".join(
            page["text"] for page in pages
        )

        return {
            "text": full_text,
            "page_count": len(pages),
            "pages": pages,
            "empty_pages": empty_pages,
            "metadata": {
                "title": metadata.get("title"),
                "author": metadata.get("author"),
                "subject": metadata.get("subject"),
                "creator": metadata.get("creator"),
                "producer": metadata.get("producer"),
                "creation_date": metadata.get(
                    "creationDate"
                ),
                "modified_date": metadata.get(
                    "modDate"
                )
            }
        }

def extract_word_content(contents: bytes):

    document = Document(
        io.BytesIO(contents)
    )

    paragraphs = []
    headings = []
    tables = []

    # Extract paragraphs and headings

    for paragraph in document.paragraphs:

        text = paragraph.text.strip()

        if not text:
            continue

        style = (
            paragraph.style.name
            if paragraph.style
            else "Normal"
        )

        paragraphs.append({
            "text": text,
            "style": style
        })

        if style.lower().startswith("heading"):

            headings.append({
                "heading": text,
                "style": style
            })

    # Extract tables

    for table_number, table in enumerate(
        document.tables, start=1
    ):

        rows = []

        for row in table.rows:

            rows.append([
                cell.text.strip()
                for cell in row.cells
            ])

        tables.append({
            "table_number": table_number,
            "row_count": len(rows),
            "column_count": len(table.columns),
            "data": rows
        })

    # Combine paragraph text

    text_parts = [
        paragraph["text"]
        for paragraph in paragraphs
    ]

    # Include table content

    for table in tables:

        for row in table["data"]:

            text_parts.append(
                " | ".join(row)
            )

    full_text = "\n\n".join(text_parts)

    properties = document.core_properties

    return {
        "text": full_text,
        "paragraph_count": len(paragraphs),
        "heading_count": len(headings),
        "table_count": len(tables),
        "paragraphs": paragraphs,
        "headings": headings,
        "tables": tables,
        "metadata": {
            "title": properties.title,
            "author": properties.author,
            "subject": properties.subject,
            "keywords": properties.keywords,
            "created": (
                properties.created.isoformat()
                if properties.created
                else None
            ),
            "modified": (
                properties.modified.isoformat()
                if properties.modified
                else None
            )
        }
    }

def extract_txt_content(contents: bytes):

    try:

        text = contents.decode("utf-8-sig")

    except UnicodeDecodeError as error:

        raise ValueError(
            "Unable to decode text file."
        ) from error

    lines = text.splitlines()

    return {
        "text": text,
        "encoding": "UTF-8",
        "line_count": len(lines),
        "non_empty_lines": sum(
            1 for line in lines
            if line.strip()
        ),
        "metadata": {}
    }   

def extract_document_content(
    filename: str,
    contents: bytes
):

    if not isinstance(filename, str):
        raise ValueError("Invalid filename.")

    if not filename.strip():
        raise ValueError("Filename is required.")

    if not isinstance(contents, bytes):
        raise ValueError("Invalid file content.")

    if not contents:
        raise ValueError("File is empty.")

    max_file_size = 10 * 1024 * 1024

    if len(contents) > max_file_size:
        raise ValueError(
            "File size exceeds 10 MB limit."
        )

    extension = Path(filename).suffix.lower()

    # Select extraction function

    if extension == ".pdf":

        result = extract_pdf_content(contents)

    elif extension == ".docx":

        result = extract_word_content(contents)

    elif extension == ".txt":

        result = extract_txt_content(contents)

    else:

        raise ValueError(
            f"Unsupported document type: {extension}"
        )

    # Validate extracted text

    if not result["text"].strip():

        raise ValueError(
            "No readable text found. OCR may be required."
        )

    # Calculate document statistics

    statistics = get_document_statistics(
        text=result["text"],
        filename=filename,
        file_size=len(contents)
    )

    result.update({
        "filename": filename,
        "file_type": extension.lstrip("."),
        "file_size_bytes": len(contents),
        "statistics": statistics
    })

    return result

def extract_keywords(
    text: str,
    top_n: int = 10,
    min_word_length: int = 2,
    custom_stop_words: list = None
):

    # Validate input

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    if type(top_n) is not int or not 1 <= top_n <= 100:
        raise ValueError(
            "Top N must be between 1 and 100."
        )

    if (
        type(min_word_length) is not int
        or not 1 <= min_word_length <= 50
    ):
        raise ValueError(
            "Invalid minimum word length."
        )

    # Prepare stop words

    stop_words = STOP_WORDS.copy()

    if custom_stop_words is not None:

        if not isinstance(custom_stop_words, list):
            raise ValueError(
                "Custom stop words must be a list."
            )

        if not all(
            isinstance(word, str)
            for word in custom_stop_words
        ):
            raise ValueError(
                "Stop words must be strings."
            )

        stop_words.update(
            word.lower().strip()
            for word in custom_stop_words
        )

    # Convert text to lowercase

    normalized_text = text.lower()

    # Tokenize words

    words = re.findall(
        r"[a-z][a-z0-9]*(?:[/.-][a-z0-9]+)*",
        normalized_text
    )

    # Remove stop words

    filtered_words = [
        word for word in words
        if word not in stop_words
        and len(word) >= min_word_length
    ]

    # Calculate keyword frequency

    word_frequency = Counter(filtered_words)

    # Select top keywords

    top_keywords = word_frequency.most_common(top_n)

    total_filtered_words = len(filtered_words)

    keywords = []

    for word, frequency in top_keywords:

        percentage = (
            frequency / total_filtered_words
        ) * 100

        keywords.append({
            "keyword": word,
            "frequency": frequency,
            "percentage": round(percentage, 2)
        })

    return {
        "method": "frequency_based",
        "total_words": len(words),
        "filtered_words": total_filtered_words,
        "removed_words": (
            len(words) - total_filtered_words
        ),
        "unique_keywords": len(word_frequency),
        "returned_keywords": len(keywords),
        "keywords": keywords
    }

def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50
):

    # Validate input

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    if (
        type(chunk_size) is not int
        or not 1 <= chunk_size <= 5000
    ):
        raise ValueError(
            "Chunk size must be between 1 and 5000."
        )

    if (
        type(overlap) is not int
        or overlap < 0
        or overlap >= chunk_size
    ):
        raise ValueError(
            "Overlap must be smaller than chunk size."
        )

    # Split text into words

    words = text.split()

    total_words = len(words)

    chunks = []

    start = 0

    chunk_id = 1

    # Generate chunks

    while start < total_words:

        end = min(
            start + chunk_size,
            total_words
        )

        chunk_words = words[start:end]

        chunk_content = " ".join(chunk_words)

        chunks.append({
            "chunk_id": chunk_id,
            "text": chunk_content,
            "word_count": len(chunk_words),
            "character_count": len(chunk_content),
            "start_word": start + 1,
            "end_word": end
        })

        # Stop after reaching the end

        if end == total_words:
            break

        # Apply chunk overlap

        start = end - overlap

        chunk_id += 1

    return {
        "method": "word_based",
        "total_words": total_words,
        "chunk_size": chunk_size,
        "overlap": overlap,
        "total_chunks": len(chunks),
        "chunks": chunks
    }

def extract_structured_information(
    text: str,
    information_types: list = None,
    remove_duplicates: bool = True
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate duplicate removal option

    if not isinstance(remove_duplicates, bool):
        raise ValueError(
            "Remove duplicates must be a boolean."
        )

    # Select information types

    if information_types is None:

        information_types = list(
            EXTRACTION_PATTERNS.keys()
        )

    if (
        not isinstance(information_types, list)
        or not information_types
    ):
        raise ValueError(
            "Information types must be a non-empty list."
        )

    # Validate requested information types

    for information_type in information_types:

        if (
            not isinstance(information_type, str)
            or information_type not in EXTRACTION_PATTERNS
        ):
            raise ValueError(
                f"Unsupported information type: "
                f"{information_type}"
            )

    information_types = list(
        dict.fromkeys(information_types)
    )

    extracted_information = {}

    information_counts = {}

    # Extract information

    for information_type in information_types:

        pattern = EXTRACTION_PATTERNS[
            information_type
        ]

        matches = re.findall(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        # Clean extracted values

        matches = [
            match.strip()
            for match in matches
        ]

        # Remove trailing punctuation from URLs

        if information_type == "urls":

            matches = [
                match.rstrip(".,;:!?)]}")
                for match in matches
            ]

        # Remove duplicate values

        if remove_duplicates:

            matches = list(
                dict.fromkeys(matches)
            )

        extracted_information[
            information_type
        ] = matches

        information_counts[
            information_type
        ] = len(matches)

    # Calculate total extracted items

    total_items = sum(
        information_counts.values()
    )

    return {
        "method": "regex_based",
        "requested_information_types": (
            information_types
        ),
        "total_items_extracted": total_items,
        "information_counts": information_counts,
        "extracted_information": (
            extracted_information
        )
    }

def search_document(
    text: str,
    query: str,
    case_sensitive: bool = False,
    whole_word: bool = False,
    context_size: int = 100,
    max_results: int = 50
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate search query

    if not isinstance(query, str):
        raise ValueError("Invalid search query.")

    query = query.strip()

    if not query:
        raise ValueError("Search query cannot be empty.")

    if not isinstance(case_sensitive, bool):
        raise ValueError("Invalid case sensitivity option.")

    if not isinstance(whole_word, bool):
        raise ValueError("Invalid whole word option.")

    # Validate context size

    if (
        type(context_size) is not int
        or not 0 <= context_size <= 1000
    ):
        raise ValueError(
            "Context size must be between 0 and 1000."
        )

    # Validate maximum results

    if (
        type(max_results) is not int
        or not 1 <= max_results <= 1000
    ):
        raise ValueError(
            "Maximum results must be between 1 and 1000."
        )

    # Prepare search pattern

    pattern = re.escape(query)

    if whole_word:

        pattern = (
            r"(?<!\w)" + pattern + r"(?!\w)"
        )

    # Configure case sensitivity

    flags = 0 if case_sensitive else re.IGNORECASE

    # Search document

    results = []

    total_matches = 0

    for match in re.finditer(
        pattern, text, flags=flags
    ):

        total_matches += 1

        if len(results) >= max_results:
            continue

        start = match.start()

        end = match.end()

        # Extract surrounding context

        context_start = max(
            0, start - context_size
        )

        context_end = min(
            len(text), end + context_size
        )

        context = text[
            context_start:context_end
        ]

        # Identify line number

        line_number = (
            text.count("\n", 0, start) + 1
        )

        # Store matching information

        results.append({
            "match_id": total_matches,
            "matched_text": match.group(),
            "start_position": start,
            "end_position": end,
            "line_number": line_number,
            "context": context
        })

    return {
        "query": query,
        "case_sensitive": case_sensitive,
        "whole_word": whole_word,
        "total_matches": total_matches,
        "returned_matches": len(results),
        "results_truncated": (
            total_matches > len(results)
        ),
        "match_found": total_matches > 0,
        "matches": results
    }

def search_pdf_pages(
    document: dict,
    query: str,
    case_sensitive: bool = False,
    whole_word: bool = False
):

    if not isinstance(document, dict):
        raise ValueError("Invalid document.")

    if document.get("file_type") != "pdf":
        raise ValueError("Only PDF documents are supported.")

    pages = document.get("pages", [])

    matching_pages = []

    total_matches = 0

    for page in pages:

        page_text = page["text"]

        if not page_text.strip():
            continue

        result = search_document(
            text=page_text,
            query=query,
            case_sensitive=case_sensitive,
            whole_word=whole_word
        )

        if result["match_found"]:

            total_matches += result["total_matches"]

            matching_pages.append({
                "page_number": page["page_number"],
                "total_matches": result["total_matches"],
                "returned_matches": result["returned_matches"],
                "results_truncated": result["results_truncated"],
                "matches": result["matches"]
            })

    return {
        "filename": document.get("filename"),
        "query": query,
        "total_pages": len(pages),
        "total_matching_pages": len(matching_pages),
        "total_matches": total_matches,
        "matching_pages": matching_pages
    }

def compare_documents(
    text1: str,
    text2: str,
    filename1: str = "Document 1",
    filename2: str = "Document 2",
    ignore_case: bool = True,
    remove_stop_words: bool = False,
    max_results: int = 100
):

    # Validate inputs

    if not isinstance(text1, str):
        raise ValueError("Invalid first document.")

    if not isinstance(text2, str):
        raise ValueError("Invalid second document.")

    if not text1.strip() or not text2.strip():
        raise ValueError("Documents cannot be empty.")

    if not isinstance(ignore_case, bool):
        raise ValueError("Invalid ignore case option.")

    if not isinstance(remove_stop_words, bool):
        raise ValueError("Invalid stop words option.")

    if (
        type(max_results) is not int
        or not 1 <= max_results <= 1000
    ):
        raise ValueError(
            "Maximum results must be between 1 and 1000."
        )

    # Limit comparison size

    if len(text1) > 100000 or len(text2) > 100000:
        raise ValueError(
            "Each document must be within 100000 characters."
        )

    # Normalize text

    normalized_text1 = (
        text1.lower() if ignore_case else text1
    )

    normalized_text2 = (
        text2.lower() if ignore_case else text2
    )

    # Extract words

    words1 = re.findall(
        r"\b\w+(?:[/.-]\w+)*\b",
        normalized_text1
    )

    words2 = re.findall(
        r"\b\w+(?:[/.-]\w+)*\b",
        normalized_text2
    )

    total_words1 = len(words1)
    total_words2 = len(words2)

    # Remove stop words if requested

    if remove_stop_words:

        words1 = [
            word for word in words1
            if word.lower() not in STOP_WORDS
        ]

        words2 = [
            word for word in words2
            if word.lower() not in STOP_WORDS
        ]

    # Convert words into sets

    set1 = set(words1)
    set2 = set(words2)

    # Identify common and unique words

    common_words = set1.intersection(set2)

    removed_words = set1.difference(set2)

    added_words = set2.difference(set1)

    all_words = set1.union(set2)

    # Calculate Jaccard Similarity

    jaccard_similarity = (
        len(common_words) / len(all_words) * 100
        if all_words else None
    )

    # Calculate sequence similarity

    sequence_similarity = (
        SequenceMatcher(
            None,
            normalized_text1,
            normalized_text2
        ).ratio() * 100
    )

    return {
        "document1": {
            "filename": filename1,
            "total_words": total_words1,
            "unique_words": len(set1)
        },
        "document2": {
            "filename": filename2,
            "total_words": total_words2,
            "unique_words": len(set2)
        },
        "jaccard_similarity": (
            round(jaccard_similarity, 2)
            if jaccard_similarity is not None
            else None
        ),
        "sequence_similarity": round(
            sequence_similarity, 2
        ),
        "common_word_count": len(common_words),
        "added_word_count": len(added_words),
        "removed_word_count": len(removed_words),
        "common_words": sorted(
            common_words
        )[:max_results],
        "added_words": sorted(
            added_words
        )[:max_results],
        "removed_words": sorted(
            removed_words
        )[:max_results],
        "ignore_case": ignore_case,
        "stop_words_removed": remove_stop_words
    }

def compare_document_lines(
    text1: str,
    text2: str,
    max_changes: int = 100
):

    # Validate inputs

    if not isinstance(text1, str):
        raise ValueError("Invalid first document.")

    if not isinstance(text2, str):
        raise ValueError("Invalid second document.")

    if not text1.strip() or not text2.strip():
        raise ValueError("Documents cannot be empty.")

    if (
        type(max_changes) is not int
        or not 1 <= max_changes <= 1000
    ):
        raise ValueError("Invalid maximum changes.")

    if len(text1) > 100000 or len(text2) > 100000:
        raise ValueError("Document is too large.")

    # Split documents into lines

    lines1 = text1.splitlines()
    lines2 = text2.splitlines()

    # Initialize sequence matcher

    matcher = SequenceMatcher(
        None,
        lines1,
        lines2
    )

    changes = []

    added_lines = 0
    removed_lines = 0
    modified_blocks = 0
    unchanged_lines = 0
    total_change_blocks = 0

    # Identify differences

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        if tag == "equal":

            unchanged_lines += i2 - i1
            continue

        total_change_blocks += 1

        if tag == "insert":

            added_lines += j2 - j1

        elif tag == "delete":

            removed_lines += i2 - i1

        elif tag == "replace":

            modified_blocks += 1

        if len(changes) < max_changes:

            changes.append({
                "change_type": tag,
                "old_start_line": i1 + 1,
                "new_start_line": j1 + 1,
                "old_content": lines1[i1:i2],
                "new_content": lines2[j1:j2]
            })

    return {
        "document1_total_lines": len(lines1),
        "document2_total_lines": len(lines2),
        "unchanged_lines": unchanged_lines,
        "added_lines": added_lines,
        "removed_lines": removed_lines,
        "modified_blocks": modified_blocks,
        "total_change_blocks": total_change_blocks,
        "returned_changes": len(changes),
        "results_truncated": (
            total_change_blocks > len(changes)
        ),
        "changes": changes
    }    

