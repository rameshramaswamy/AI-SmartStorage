import re
from typing import List, Dict

class CitationParser:
    # Pattern matches: [Source: filename.pdf (Page 5)]
    # Or simplified: [Source: filename.pdf]
    PATTERN = r"\[Source:\s*([^\]]+?)(?:\s*\(Page\s*(\d+)\))?\]"

    @staticmethod
    def extract_citations(text: str) -> List[Dict[str, str]]:
        matches = re.findall(CitationParser.PATTERN, text)
        citations = []
        for match in matches:
            filename = match[0].strip()
            page = match[1] if match[1] else "N/A"
            citations.append({"source": filename, "page": page})
        return citations

    @staticmethod
    def format_docs_for_prompt(docs) -> str:
        """
        Formats LangChain docs into strict structure for LLM to reference.
        """
        formatted = []
        for doc in docs:
            # Safe access to metadata
            name = doc.metadata.get("filename", "unknown_document")
            page = doc.metadata.get("page_count", "1") # Fallback
            # Clean content to remove newlines for compact prompt
            content = doc.page_content.replace("\n", " ").strip()
            formatted.append(f"[Source: {name} (Page {page})]: {content}")
        return "\n\n".join(formatted)

citation_parser = CitationParser()