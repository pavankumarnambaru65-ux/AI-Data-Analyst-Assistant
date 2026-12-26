import re
import math

from collections import Counter

from tools.document_tools import STOP_WORDS

SUMMARY_CONFIGURATIONS = {

    "short": {
        "ratio": 0.10,
        "max_sentences": 5
    },

    "medium": {
        "ratio": 0.25,
        "max_sentences": 15
    },

    "detailed": {
        "ratio": 0.50,
        "max_sentences": 50
    }
}

TOPIC_KEYWORDS = {

    "Database Development": [
        "oracle",
        "sql",
        "pl/sql",
        "database",
        "stored procedure",
        "trigger",
        "index",
        "query optimization",
        "postgresql",
        "mysql"
    ],

    "Data Analytics": [
        "data analysis",
        "data analytics",
        "pandas",
        "numpy",
        "tableau",
        "power bi",
        "excel",
        "dashboard",
        "visualization",
        "statistics"
    ],

    "Generative AI": [
        "generative ai",
        "genai",
        "llm",
        "gemini",
        "chatgpt",
        "langchain",
        "langgraph",
        "rag",
        "chromadb",
        "prompt engineering",
        "ai agent",
        "agentic ai"
    ],

    "Application Development": [
        "python",
        "java",
        "javascript",
        "fastapi",
        "flask",
        "django",
        "streamlit",
        "oracle apex",
        "rest api",
        "frontend",
        "backend"
    ],

    "Cloud and DevOps": [
        "aws",
        "azure",
        "google cloud",
        "docker",
        "kubernetes",
        "terraform",
        "jenkins",
        "ci/cd",
        "linux",
        "cloud computing"
    ],

    "Finance": [
        "finance",
        "financial",
        "revenue",
        "profit",
        "investment",
        "budget",
        "expense",
        "accounting",
        "invoice",
        "tax"
    ],

    "Human Resources": [
        "human resources",
        "recruitment",
        "employee",
        "salary",
        "hiring",
        "interview",
        "performance appraisal",
        "training",
        "payroll"
    ],

    "Supply Chain Management": [
        "supply chain",
        "procurement",
        "inventory",
        "supplier",
        "purchase order",
        "warehouse",
        "logistics",
        "oracle ebs",
        "order management"
    ],

    "Healthcare": [
        "healthcare",
        "patient",
        "hospital",
        "medical",
        "treatment",
        "diagnosis",
        "medicine",
        "clinical",
        "disease"
    ],

    "Education": [
        "education",
        "student",
        "university",
        "college",
        "examination",
        "course",
        "curriculum",
        "academic",
        "certification"
    ]

}

DOCUMENT_CLASSIFICATION_RULES = {

    "Resume": {
        "professional experience": 5,
        "work experience": 5,
        "technical skills": 5,
        "career objective": 4,
        "professional summary": 4,
        "education": 3,
        "certifications": 3,
        "projects": 2
    },

    "Job Description": {
        "job description": 5,
        "job responsibilities": 5,
        "required qualifications": 5,
        "required skills": 4,
        "preferred qualifications": 4,
        "job location": 3,
        "job title": 3,
        "years of experience": 2
    },

    "Invoice": {
        "invoice number": 5,
        "invoice no": 5,
        "invoice date": 4,
        "bill to": 4,
        "amount due": 4,
        "payment terms": 3,
        "subtotal": 3,
        "tax amount": 2
    },

    "Business Report": {
        "business report": 5,
        "executive summary": 4,
        "business performance": 4,
        "key findings": 3,
        "recommendations": 3,
        "business objectives": 3,
        "performance metrics": 2
    },

    "Research Paper": {
        "abstract": 5,
        "literature review": 5,
        "research methodology": 5,
        "research findings": 4,
        "hypothesis": 3,
        "references": 3,
        "conclusion": 2
    },

    "Technical Documentation": {
        "technical documentation": 5,
        "installation guide": 5,
        "api reference": 5,
        "system requirements": 4,
        "configuration": 3,
        "troubleshooting": 3,
        "architecture": 2,
        "code example": 2
    },

    "Legal Agreement": {
        "legal agreement": 5,
        "terms and conditions": 5,
        "governing law": 5,
        "confidentiality": 4,
        "liability": 3,
        "termination": 3,
        "parties agree": 4
    },

    "Email": {
        "subject:": 5,
        "from:": 4,
        "to:": 3,
        "dear": 2,
        "kind regards": 3,
        "best regards": 3,
        "sincerely": 2
    },

    "Meeting Minutes": {
        "meeting minutes": 5,
        "meeting agenda": 5,
        "action items": 4,
        "attendees": 4,
        "meeting date": 3,
        "discussion points": 3,
        "next meeting": 3
    },

    "Financial Statement": {
        "balance sheet": 5,
        "income statement": 5,
        "cash flow statement": 5,
        "total assets": 4,
        "total liabilities": 4,
        "net profit": 3,
        "shareholders equity": 3
    },

    "Educational Material": {
        "learning objectives": 5,
        "course syllabus": 5,
        "study material": 4,
        "chapter": 3,
        "exercise": 3,
        "assignment": 3,
        "learning outcomes": 4
    },

    "Purchase Order": {
        "purchase order": 5,
        "po number": 5,
        "supplier name": 4,
        "delivery date": 4,
        "unit price": 3,
        "order quantity": 3,
        "shipping address": 3
    }

}


def generate_extractive_summary(
    text: str,
    num_sentences: int = 3
):

    # Validate input

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    if (
        type(num_sentences) is not int
        or not 1 <= num_sentences <= 100
    ):
        raise ValueError(
            "Number of sentences must be between 1 and 100."
        )

    # Split document into sentences

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            text.strip()
        )
        if sentence.strip()
    ]

    # Tokenize sentences

    tokenized_sentences = []

    for sentence in sentences:

        words = re.findall(
            r"\b\w+(?:[/.-]\w+)*\b",
            sentence.lower()
        )

        filtered_words = [
            word for word in words
            if word not in STOP_WORDS
        ]

        tokenized_sentences.append(
            filtered_words
        )

    # Calculate word frequencies

    all_words = [
        word
        for words in tokenized_sentences
        for word in words
    ]

    word_frequency = Counter(all_words)

    # Calculate sentence importance

    scored_sentences = []

    for index, words in enumerate(
        tokenized_sentences
    ):

        score = (
            sum(
                word_frequency[word]
                for word in words
            ) / len(words)
            if words else 0
        )

        scored_sentences.append({
            "sentence_index": index,
            "sentence": sentences[index],
            "score": score
        })

    # Rank sentences by score

    ranked_sentences = sorted(
        scored_sentences,
        key=lambda item: (
            -item["score"],
            item["sentence_index"]
        )
    )

    # Select important sentences

    selected_sentences = ranked_sentences[
        :num_sentences
    ]

    # Restore original document order

    selected_sentences = sorted(
        selected_sentences,
        key=lambda item: item["sentence_index"]
    )

    # Generate final summary

    summary = " ".join(
        item["sentence"]
        for item in selected_sentences
    )

    original_word_count = len(text.split())

    summary_word_count = len(summary.split())

    reduction_percentage = (
        1 - summary_word_count / original_word_count
    ) * 100

    return {
        "method": "extractive",
        "original_sentences": len(sentences),
        "requested_sentences": num_sentences,
        "summary_sentences": len(selected_sentences),
        "original_word_count": original_word_count,
        "summary_word_count": summary_word_count,
        "reduction_percentage": round(
            reduction_percentage, 2
        ),
        "summary": summary,
        "selected_sentences": [
            {
                "sentence_number": (
                    item["sentence_index"] + 1
                ),
                "sentence": item["sentence"],
                "score": round(item["score"], 4)
            }
            for item in selected_sentences
        ]
    }

def generate_configurable_summary(
    text: str,
    summary_type: str = "medium",
    custom_sentences: int = None
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate summary type

    if not isinstance(summary_type, str):
        raise ValueError("Invalid summary type.")

    summary_type = summary_type.strip().lower()

    supported_types = [
        "short",
        "medium",
        "detailed",
        "custom"
    ]

    if summary_type not in supported_types:

        raise ValueError(
            f"Unsupported summary type: {summary_type}"
        )

    # Calculate total sentences

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            text.strip()
        )
        if sentence.strip()
    ]

    total_sentences = len(sentences)

    # Determine summary length

    if summary_type == "custom":

        if (
            type(custom_sentences) is not int
            or not 1 <= custom_sentences <= 100
        ):
            raise ValueError(
                "Custom sentences must be between 1 and 100."
            )

        target_sentences = custom_sentences

    else:

        configuration = SUMMARY_CONFIGURATIONS[
            summary_type
        ]

        ratio = configuration["ratio"]

        max_sentences = configuration[
            "max_sentences"
        ]

        target_sentences = math.ceil(
            total_sentences * ratio
        )

        target_sentences = max(
            1,
            target_sentences
        )

        target_sentences = min(
            target_sentences,
            max_sentences
        )

    # Prevent exceeding available sentences

    target_sentences = min(
        target_sentences,
        total_sentences
    )

    # Reuse existing summarization engine

    result = generate_extractive_summary(
        text=text,
        num_sentences=target_sentences
    )

    # Calculate sentence retention percentage

    retention_percentage = (
        result["summary_sentences"]
        / total_sentences
    ) * 100

    # Add configuration details

    result.update({

        "summary_type": summary_type,

        "target_sentences": target_sentences,

        "sentence_retention_percentage": round(
            retention_percentage, 2
        ),

        "sentence_reduction_percentage": round(
            100 - retention_percentage, 2
        )

    })

    return result

def extract_key_sentences(
    text: str,
    top_n: int = 5,
    min_relevance: float = 0.0,
    remove_duplicates: bool = True
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate parameters

    if type(top_n) is not int or not 1 <= top_n <= 100:
        raise ValueError(
            "Top N must be between 1 and 100."
        )

    if (
        type(min_relevance) not in (int, float)
        or not 0 <= min_relevance <= 100
    ):
        raise ValueError(
            "Minimum relevance must be between 0 and 100."
        )

    if not isinstance(remove_duplicates, bool):
        raise ValueError(
            "Remove duplicates must be a boolean."
        )

    # Split document into sentences

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            text.strip()
        )
        if sentence.strip()
    ]

    # Tokenize sentences

    tokenized_sentences = []

    for sentence in sentences:

        words = re.findall(
            r"\b\w+(?:[/.-]\w+)*\b",
            sentence.lower()
        )

        filtered_words = [
            word for word in words
            if word not in STOP_WORDS
        ]

        tokenized_sentences.append(
            filtered_words
        )

    # Calculate document word frequencies

    all_words = [
        word
        for words in tokenized_sentences
        for word in words
    ]

    word_frequency = Counter(all_words)

    # Calculate sentence scores

    scored_sentences = []

    for index, words in enumerate(
        tokenized_sentences
    ):

        score = (
            sum(
                word_frequency[word]
                for word in words
            ) / len(words)
            if words else 0
        )

        scored_sentences.append({

            "sentence_number": index + 1,

            "sentence": sentences[index],

            "raw_score": score,

            "word_count": len(
                sentences[index].split()
            )

        })

    # Identify maximum sentence score

    max_score = max(
        item["raw_score"]
        for item in scored_sentences
    )

    # Normalize relevance scores

    for item in scored_sentences:

        relevance = (
            item["raw_score"] / max_score * 100
            if max_score > 0 else 0
        )

        item["relevance_score"] = relevance

    # Rank sentences by relevance

    ranked_sentences = sorted(
        scored_sentences,
        key=lambda item: (
            -item["relevance_score"],
            item["sentence_number"]
        )
    )

    # Filter and remove duplicate sentences

    filtered_sentences = []

    seen_sentences = set()

    for item in ranked_sentences:

        if item["relevance_score"] < min_relevance:
            continue

        normalized_sentence = " ".join(
            item["sentence"].lower().split()
        )

        if remove_duplicates:

            if normalized_sentence in seen_sentences:
                continue

            seen_sentences.add(
                normalized_sentence
            )

        filtered_sentences.append(item)

    # Select top N sentences

    selected_sentences = filtered_sentences[:top_n]

    key_sentences = []

    for rank, item in enumerate(
        selected_sentences,
        start=1
    ):

        key_sentences.append({

            "rank": rank,

            "sentence_number": item[
                "sentence_number"
            ],

            "sentence": item["sentence"],

            "raw_score": round(
                item["raw_score"], 4
            ),

            "relevance_score": round(
                item["relevance_score"], 2
            ),

            "word_count": item["word_count"]

        })

    # Return final result

    return {

        "method": "frequency_based",

        "total_sentences": len(sentences),

        "requested_sentences": top_n,

        "minimum_relevance": min_relevance,

        "duplicates_removed": remove_duplicates,

        "eligible_sentences": len(
            filtered_sentences
        ),

        "returned_sentences": len(
            key_sentences
        ),

        "key_sentences": key_sentences

    }

def identify_document_topics(
    text: str,
    top_n: int = 5,
    min_matches: int = 1,
    custom_topics: dict = None
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate parameters

    if type(top_n) is not int or not 1 <= top_n <= 100:
        raise ValueError(
            "Top N must be between 1 and 100."
        )

    if (
        type(min_matches) is not int
        or min_matches < 1
    ):
        raise ValueError(
            "Minimum matches must be at least 1."
        )

    # Load predefined topics

    topics = TOPIC_KEYWORDS.copy()

    # Validate and add custom topics

    if custom_topics is not None:

        if not isinstance(custom_topics, dict):
            raise ValueError(
                "Custom topics must be a dictionary."
            )

        for topic, keywords in custom_topics.items():

            if (
                not isinstance(topic, str)
                or not topic.strip()
            ):
                raise ValueError(
                    "Invalid topic name."
                )

            if (
                not isinstance(keywords, list)
                or not keywords
            ):
                raise ValueError(
                    "Topic keywords must be a non-empty list."
                )

            if not all(
                isinstance(keyword, str)
                and keyword.strip()
                for keyword in keywords
            ):
                raise ValueError(
                    "Keywords must be non-empty strings."
                )

            topics[topic.strip()] = keywords

    # Normalize document text

    normalized_text = " ".join(
        text.lower().split()
    )

    identified_topics = []

    # Evaluate each topic

    for topic, keywords in topics.items():

        matched_keywords = []

        total_matches = 0

        normalized_keywords = list(
            dict.fromkeys(
                " ".join(keyword.lower().split())
                for keyword in keywords
            )
        )

        for keyword in normalized_keywords:

            # Match complete words or phrases

            pattern = (
                r"(?<!\w)"
                + re.escape(keyword)
                + r"(?!\w)"
            )

            matches = re.findall(
                pattern,
                normalized_text
            )

            frequency = len(matches)

            if frequency > 0:

                matched_keywords.append({

                    "keyword": keyword,

                    "frequency": frequency

                })

                total_matches += frequency

        # Apply minimum match threshold

        if total_matches < min_matches:
            continue

        # Rank matched keywords

        matched_keywords.sort(
            key=lambda item: (
                -item["frequency"],
                item["keyword"]
            )
        )

        identified_topics.append({

            "topic": topic,

            "total_matches": total_matches,

            "unique_keywords_matched": len(
                matched_keywords
            ),

            "matched_keywords": matched_keywords

        })

    # Rank topics

    identified_topics.sort(
        key=lambda item: (
            -item["total_matches"],
            -item["unique_keywords_matched"],
            item["topic"]
        )
    )

    # Calculate relative relevance

    max_score = (
        identified_topics[0]["total_matches"]
        if identified_topics else 0
    )

    selected_topics = identified_topics[:top_n]

    for rank, item in enumerate(
        selected_topics,
        start=1
    ):

        item["rank"] = rank

        item["relevance_score"] = round(

            item["total_matches"]
            / max_score * 100,

            2

        ) if max_score > 0 else 0

    # Identify primary topic

    primary_topic = (

        selected_topics[0]["topic"]

        if selected_topics else None

    )

    return {

        "method": "keyword_based",

        "total_available_topics": len(topics),

        "total_identified_topics": len(
            identified_topics
        ),

        "returned_topics": len(
            selected_topics
        ),

        "minimum_matches": min_matches,

        "primary_topic": primary_topic,

        "topics": selected_topics

    }

def classify_document(
    text: str,
    min_score: int = 5,
    top_n: int = 3
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate parameters

    if type(min_score) is not int or min_score < 1:
        raise ValueError(
            "Minimum score must be at least 1."
        )

    if type(top_n) is not int or not 1 <= top_n <= 100:
        raise ValueError(
            "Top N must be between 1 and 100."
        )

    # Normalize document text

    normalized_text = " ".join(
        text.lower().split()
    )

    classifications = []

    # Evaluate each document category

    for category, keywords in (
        DOCUMENT_CLASSIFICATION_RULES.items()
    ):

        total_score = 0

        matched_keywords = []

        # Evaluate weighted keywords

        for keyword, weight in keywords.items():

            pattern = (
                r"(?<!\w)"
                + re.escape(keyword)
                + r"(?!\w)"
            )

            if re.search(
                pattern,
                normalized_text
            ):

                total_score += weight

                matched_keywords.append({

                    "keyword": keyword,

                    "weight": weight

                })

        # Apply minimum score threshold

        if total_score < min_score:
            continue

        # Calculate maximum possible score

        max_possible_score = sum(
            keywords.values()
        )

        # Calculate rule coverage percentage

        coverage_percentage = (
            total_score
            / max_possible_score
        ) * 100

        # Sort matched keywords

        matched_keywords.sort(
            key=lambda item: (
                -item["weight"],
                item["keyword"]
            )
        )

        classifications.append({

            "category": category,

            "score": total_score,

            "max_possible_score": (
                max_possible_score
            ),

            "rule_coverage_percentage": round(
                coverage_percentage, 2
            ),

            "matched_keyword_count": len(
                matched_keywords
            ),

            "matched_keywords": matched_keywords

        })

    # Rank document categories

    classifications.sort(
        key=lambda item: (
            -item["score"],
            -item["rule_coverage_percentage"],
            -item["matched_keyword_count"],
            item["category"]
        )
    )

    # Handle unknown document categories

    if not classifications:

        return {

            "method": "weighted_keyword_based",

            "primary_category": "Unknown",

            "primary_score": 0,

            "total_matching_categories": 0,

            "returned_categories": 0,

            "minimum_score": min_score,

            "classifications": []

        }

    # Select top categories

    selected_categories = classifications[:top_n]

    # Assign ranks

    for rank, item in enumerate(
        selected_categories,
        start=1
    ):

        item["rank"] = rank

    # Return classification results

    return {

        "method": "weighted_keyword_based",

        "primary_category": (
            selected_categories[0]["category"]
        ),

        "primary_score": (
            selected_categories[0]["score"]
        ),

        "total_matching_categories": len(
            classifications
        ),

        "returned_categories": len(
            selected_categories
        ),

        "minimum_score": min_score,

        "classifications": selected_categories

    }

def summarize_long_document(
    text: str,
    chunk_size: int = 100,
    sentences_per_chunk: int = 5,
    final_sentences: int = 10,
    include_chunk_summaries: bool = True
):

    # Validate document text

    if not isinstance(text, str):
        raise ValueError("Invalid document text.")

    if not text.strip():
        raise ValueError("Document is empty.")

    # Validate parameters

    if (
        type(chunk_size) is not int
        or not 1 <= chunk_size <= 1000
    ):
        raise ValueError(
            "Chunk size must be between 1 and 1000."
        )

    if (
        type(sentences_per_chunk) is not int
        or not 1 <= sentences_per_chunk <= 100
    ):
        raise ValueError(
            "Sentences per chunk must be between 1 and 100."
        )

    if sentences_per_chunk > chunk_size:
        raise ValueError(
            "Sentences per chunk cannot exceed chunk size."
        )

    if (
        type(final_sentences) is not int
        or not 1 <= final_sentences <= 100
    ):
        raise ValueError(
            "Final sentences must be between 1 and 100."
        )

    if not isinstance(include_chunk_summaries, bool):
        raise ValueError(
            "Include chunk summaries must be a boolean."
        )

    # Split document into sentences

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+|\n+",
            text.strip()
        )
        if sentence.strip()
    ]

    total_sentences = len(sentences)

    # Divide document into chunks

    chunks = []

    for start in range(
        0,
        total_sentences,
        chunk_size
    ):

        end = min(
            start + chunk_size,
            total_sentences
        )

        chunk_sentences = sentences[start:end]

        chunks.append({

            "chunk_id": len(chunks) + 1,

            "start_sentence": start + 1,

            "end_sentence": end,

            "sentence_count": len(
                chunk_sentences
            ),

            "text": "\n".join(
                chunk_sentences
            )

        })

    # MAP PHASE

    chunk_summaries = []

    intermediate_sentences = []

    for chunk in chunks:

        result = generate_extractive_summary(

            text=chunk["text"],

            num_sentences=min(
                sentences_per_chunk,
                chunk["sentence_count"]
            )

        )

        chunk_summaries.append({

            "chunk_id": chunk["chunk_id"],

            "start_sentence": chunk[
                "start_sentence"
            ],

            "end_sentence": chunk[
                "end_sentence"
            ],

            "original_sentences": chunk[
                "sentence_count"
            ],

            "summary_sentences": result[
                "summary_sentences"
            ],

            "summary": result["summary"],

            "reduction_percentage": result[
                "reduction_percentage"
            ]

        })

        for item in result["selected_sentences"]:

            intermediate_sentences.append(
                item["sentence"]
            )

    # Combine intermediate summaries

    combined_summary = "\n".join(
        intermediate_sentences
    )

    # REDUCE PHASE

    final_result = generate_extractive_summary(

        text=combined_summary,

        num_sentences=min(
            final_sentences,
            len(intermediate_sentences)
        )

    )

    final_summary = final_result["summary"]

    # Calculate overall statistics

    original_word_count = len(text.split())

    final_word_count = len(
        final_summary.split()
    )

    word_reduction = (

        1 - final_word_count
        / original_word_count

    ) * 100

    sentence_reduction = (

        1 - final_result["summary_sentences"]
        / total_sentences

    ) * 100

    # Prepare final response

    response = {

        "method": "map_reduce_extractive",

        "original_sentences": total_sentences,

        "original_word_count": original_word_count,

        "chunk_size": chunk_size,

        "total_chunks": len(chunks),

        "sentences_per_chunk": sentences_per_chunk,

        "intermediate_sentences": len(
            intermediate_sentences
        ),

        "requested_final_sentences": final_sentences,

        "final_summary_sentences": final_result[
            "summary_sentences"
        ],

        "final_word_count": final_word_count,

        "word_reduction_percentage": round(
            word_reduction, 2
        ),

        "sentence_reduction_percentage": round(
            sentence_reduction, 2
        ),

        "final_summary": final_summary

    }

    if include_chunk_summaries:

        response["chunk_summaries"] = (
            chunk_summaries
        )

    return response
