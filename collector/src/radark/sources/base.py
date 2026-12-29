from typing import Protocol

import httpx

from radark.models import Opportunity


class Source(Protocol):
    name: str

    def fetch(self, client: httpx.Client) -> list[Opportunity]: ...
