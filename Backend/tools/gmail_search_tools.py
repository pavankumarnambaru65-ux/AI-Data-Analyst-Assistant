
from tools.gmail_auth import get_gmail_service


def search_emails(query="", max_results=10):
    """
    Search Gmail messages using Gmail search syntax.
    """

    if not isinstance(query, str):
        raise ValueError("Query must be a string.")

    if type(max_results) is not int:
        raise ValueError("max_results must be an integer.")

    if not 1 <= max_results <= 50:
        raise ValueError(
            "max_results must be between 1 and 50."
        )

    service = get_gmail_service()

    response = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=max_results
    ).execute()

    messages = response.get("messages", [])

    return {
        "status": "success",
        "tool": "gmail_search",
        "query": query,
        "total_results": len(messages),
        "messages": messages,
        "has_more_results": bool(
            response.get("nextPageToken")
        )
    }


def get_email_details(message_id):
    """
    Retrieve email metadata using message ID.
    """

    if not isinstance(message_id, str):
        raise ValueError("Invalid message ID.")

    if not message_id.strip():
        raise ValueError("Message ID is required.")

    service = get_gmail_service()

    message = service.users().messages().get(
        userId="me",
        id=message_id,
        format="metadata",
        metadataHeaders=[
            "From",
            "To",
            "Subject",
            "Date"
        ]
    ).execute()

    headers = message.get(
        "payload", {}
    ).get("headers", [])

    header_map = {
        header["name"].lower(): header["value"]
        for header in headers
    }

    return {
        "status": "success",
        "message_id": message.get("id"),
        "thread_id": message.get("threadId"),
        "sender": header_map.get("from", ""),
        "recipient": header_map.get("to", ""),
        "subject": header_map.get(
            "subject", "No Subject"
        ),
        "date": header_map.get("date", ""),
        "snippet": message.get("snippet", ""),
        "labels": message.get("labelIds", []),
        "is_unread": "UNREAD" in message.get(
            "labelIds", []
        )
    }


def search_and_retrieve_emails(
    query="",
    max_results=10
):
    """
    Search emails and retrieve their metadata.
    """

    search_result = search_emails(
        query=query,
        max_results=max_results
    )

    emails = []

    for message in search_result["messages"]:

        email = get_email_details(
            message["id"]
        )

        emails.append(email)

    return {
        "status": "success",
        "tool": "gmail_search_and_retrieve",
        "query": query,
        "total_emails": len(emails),
        "emails": emails,
        "has_more_results": search_result[
            "has_more_results"
        ]
    }
