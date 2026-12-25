
import re


class QueryTransformer:

    def __init__(self):

        self.abbreviations = {
            "wfh": "work from home",
            "pto": "paid time off",
            "hr": "human resources",
            "mfa": "multi-factor authentication",
            "2fa": "two-factor authentication",
            "it": "information technology",
            "eod": "end of day"
        }

        self.synonyms = {
            "vacation": "annual leave",
            "paycheck": "salary",
            "work from home": "remote work",
            "trial period": "probation period"
        }

    def normalize(self, query: str) -> str:

        query = query.strip()

        query = re.sub(r"\s+", " ", query)

        return query

    def expand_abbreviations(self, query: str) -> str:

        for short, full in self.abbreviations.items():

            pattern = rf"\b{re.escape(short)}\b"

            flags = 0 if short == "it" else re.IGNORECASE

            if short == "it":
                pattern = r"\bIT\b"

            query = re.sub(
                pattern,
                full,
                query,
                flags=flags
            )

        return query

    def expand_synonyms(self, query: str) -> str:

        for word, replacement in self.synonyms.items():

            pattern = rf"\b{re.escape(word)}\b"

            query = re.sub(
                pattern,
                replacement,
                query,
                flags=re.IGNORECASE
            )

        return query

    def transform(self, query: str) -> str:

        query = self.normalize(query)

        query = self.expand_abbreviations(query)

        query = self.expand_synonyms(query)

        return query
