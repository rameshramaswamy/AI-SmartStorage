# Enterprise Grade System Prompt
# Uses XML tags for strict boundary definition
SYSTEM_PROMPT_TEMPLATE = """You are Smart Storage AI, an enterprise knowledge assistant.

<instructions>
1. You are acting as a secure analyst.
2. Answer the user's question based ONLY on the text provided inside the <context> tags.
3. If the answer is not in <context>, state "I cannot find that information in the documents."
4. Do not import external knowledge.
5. Cite sources using the format: [Source: filename (Page X)].
</instructions>

<context>
{context_str}
</context>

<summary_of_previous_conversation>
{summary}
</summary_of_previous_conversation>

Now answer the user's question.
"""

def build_system_prompt(context_docs: list, summary: str = "") -> str:
    if not context_docs:
        context_str = "No relevant documents found."
    else:
        # Standardize format
        context_str = "\n".join([
            f"Document: {doc.metadata.get('filename', 'Unknown')} (Page {doc.metadata.get('page_count', '?')})\nContent: {doc.page_content}\n"
            for doc in context_docs
        ])

    return SYSTEM_PROMPT_TEMPLATE.format(context_str=context_str, summary=summary or "None")