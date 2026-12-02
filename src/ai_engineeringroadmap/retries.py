from tenacity import retry, stop_after_attempt, wait_fixed
from typing import Never


@retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
def call_flaky_service() -> Never:
    print("Trying the request...")
    raise ConnectionError("temporary failure")


call_flaky_service()
