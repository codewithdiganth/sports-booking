import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def ask_gemini(question, api_key):
    endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    request_url = f"{endpoint}?{urlencode({'key': api_key})}"
    prompt = (
        "You are a concise, friendly assistant for a local sports venue booking site. "
        "Answer general questions about choosing a sport, preparing for a booking, and using the site. "
        "Do not claim to make, change, or confirm bookings; direct the guest to the booking pages. "
        f"Guest question: {question}"
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4, "maxOutputTokens": 250}}).encode("utf-8")
    api_request = Request(request_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(api_request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
        answer = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        if not answer:
            return None, "The assistant returned an empty answer. Please try again."
        return answer, None
    except (HTTPError, URLError, TimeoutError, KeyError, IndexError, TypeError, ValueError):
        return None, "The assistant is temporarily unavailable. Please try again later."