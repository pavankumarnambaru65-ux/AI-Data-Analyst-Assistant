from tools.document_tools import (
    get_document_statistics,
    extract_document_content,
    extract_keywords,
    extract_structured_information
)

from tools.summarization_tools import (
    generate_configurable_summary,
    extract_key_sentences,
    identify_document_topics,
    classify_document,
    summarize_long_document
)


def generate_document_insights(
    text: str,
    filename: str = None,
    file_size: int = None,
    summary_type: str = "medium",
    top_keywords: int = 10,
    top_topics: int = 5,
    top_sentences: int = 5,
    include_structured_information: bool = True,
    custom_sentences: int = None
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    if not isinstance(summary_type, str):
        raise ValueError("Invalid summary type.")

    summary_type = summary_type.strip().lower()

    if summary_type not in (
        "short", "medium", "detailed", "custom"
    ):
        raise ValueError("Unsupported summary type.")

    if summary_type == "custom":
        if (
            type(custom_sentences) is not int
            or not 1 <= custom_sentences <= 100
        ):
            raise ValueError(
                "Custom sentences must be between 1 and 100."
            )

    # Validate optional parameters

    for name, value in {
        "top_keywords": top_keywords,
        "top_topics": top_topics,
        "top_sentences": top_sentences
    }.items():

        if type(value) is not int or not 1 <= value <= 100:
            raise ValueError(
                f"{name} must be between 1 and 100."
            )

    if not isinstance(
        include_structured_information, bool
    ):
        raise ValueError(
            "Include structured information must be a boolean."
        )

    # Step 1 - Document statistics

    statistics = get_document_statistics(
        text=text,
        filename=filename,
        file_size=file_size
    )

    # Step 2 - Document classification

    classification = classify_document(
        text=text
    )

    # Step 3 - Topic identification

    topics = identify_document_topics(
        text=text,
        top_n=top_topics
    )

    # Step 4 - Keyword extraction

    keywords = extract_keywords(
        text=text,
        top_n=top_keywords
    )

    # Step 5 - Key sentence extraction

    key_sentences = extract_key_sentences(
        text=text,
        top_n=top_sentences
    )

    # Step 6 - Select summarization strategy

    total_sentences = key_sentences[
        "total_sentences"
    ]

    if total_sentences > 200:

        if summary_type == "custom":

            target_sentences = custom_sentences

        else:

            target_sentences = {
                "short": 5,
                "medium": 15,
                "detailed": 50
            }[summary_type]

        sentences_per_chunk = min(
            100,
            max(5, target_sentences)
        )

        summary_result = summarize_long_document(
            text=text,
            chunk_size=100,
            sentences_per_chunk=sentences_per_chunk,
            final_sentences=target_sentences,
            include_chunk_summaries=False
        )

        summary = {
            "strategy": "map_reduce",
            "summary_type": summary_type,
            "text": summary_result["final_summary"],
            "summary_sentences": summary_result[
                "final_summary_sentences"
            ],
            "word_reduction_percentage": summary_result[
                "word_reduction_percentage"
            ],
            "total_chunks": summary_result[
                "total_chunks"
            ]
        }

    else:

        summary_result = generate_configurable_summary(
            text=text,
            summary_type=summary_type,
            custom_sentences=custom_sentences
        )

        summary = {
            "strategy": "direct",
            "summary_type": summary_type,
            "text": summary_result["summary"],
            "summary_sentences": summary_result[
                "summary_sentences"
            ],
            "word_reduction_percentage": summary_result[
                "reduction_percentage"
            ],
            "total_chunks": 1
        }

    # Step 7 - Structured information extraction

    structured_information = None

    if include_structured_information:

        structured_information = (
            extract_structured_information(text)
        )

    # Step 8 - Generate high-level insights

    insights = []

    insights.append(
        f"Document category: "
        f"{classification['primary_category']}."
    )

    if topics["primary_topic"]:

        insights.append(
            f"Primary topic: "
            f"{topics['primary_topic']}."
        )

    else:

        insights.append(
            "No predefined topic was identified."
        )

    insights.append(
        f"The document contains "
        f"{statistics['total_words']} words."
    )

    insights.append(
        f"Estimated reading time: "
        f"{statistics['estimated_reading_time_minutes']} "
        f"minutes."
    )

    insights.append(
        f"The summary reduces the original word count "
        f"by {summary['word_reduction_percentage']}%."
    )

    if keywords["keywords"]:

        important_keywords = [
            item["keyword"]
            for item in keywords["keywords"][:5]
        ]

        insights.append(
            "Frequently occurring keywords: "
            + ", ".join(important_keywords)
            + "."
        )

    if structured_information is not None:

        insights.append(
            f"Detected "
            f"{structured_information['total_items_extracted']} "
            f"structured information items."
        )

    # Step 9 - Consolidated report

    return {

        "status": "success",

        "report_type": "document_intelligence",

        "filename": filename,

        "overview": {
            "document_category": classification[
                "primary_category"
            ],
            "primary_topic": topics[
                "primary_topic"
            ],
            "total_words": statistics[
                "total_words"
            ],
            "total_sentences": total_sentences,
            "reading_time_minutes": statistics[
                "estimated_reading_time_minutes"
            ],
            "summarization_strategy": summary[
                "strategy"
            ]
        },

        "statistics": statistics,

        "classification": classification,

        "topics": topics,

        "keywords": keywords,

        "summary": summary,

        "key_sentences": key_sentences,

        "structured_information": (
            structured_information
        ),

        "insights": insights

    }

def analyze_document_file(
    filename: str,
    contents: bytes,
    summary_type: str = "medium",
    top_keywords: int = 10,
    top_topics: int = 5,
    top_sentences: int = 5,
    include_structured_information: bool = True,
    custom_sentences: int = None
):

    # Extract document content

    document = extract_document_content(
        filename=filename,
        contents=contents
    )

    # Generate comprehensive insights

    result = generate_document_insights(
        text=document["text"],
        filename=filename,
        file_size=len(contents),
        summary_type=summary_type,
        top_keywords=top_keywords,
        top_topics=top_topics,
        top_sentences=top_sentences,
        include_structured_information=(
            include_structured_information
        ),
        custom_sentences=custom_sentences
    )

    # Add file-specific information

    result["file_information"] = {

        "filename": filename,

        "file_type": document["file_type"],

        "file_size_bytes": len(contents),

        "page_count": document.get(
            "page_count"
        ),

        "paragraph_count": document.get(
            "paragraph_count"
        ),

        "table_count": document.get(
            "table_count"
        ),

        "line_count": document.get(
            "line_count"
        ),

        "metadata": document.get(
            "metadata", {}
        )

    }

    return result