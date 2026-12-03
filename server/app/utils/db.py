import httpx

from app.config import DB_URL


# Raise an error when the database request fails
def check_response(response: httpx.Response) -> None:
    # Missing records are checked where they are used
    if response.status_code == 404 and response.request.method != "POST":
        return
    response.raise_for_status()


# Database client
database = httpx.Client(base_url=DB_URL, event_hooks={"response": [check_response]})
