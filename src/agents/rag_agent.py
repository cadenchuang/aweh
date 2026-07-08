"""
RAG Query Agent
===============

Takes a user question + retrieved document chunks and produces
a grounded, cited answer using Claude.
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from anthropic import Anthropic
from src.config import ANTHROPIC_API_KEY, LLM_MODEL, LLM_MAX_TOKENS
from src.retrieval.hybrid_retriever import HybridRetriever


SYSTEM_PROMPT = """You are an expert immigration assistant specializing in F-1 student visa matters. You help international students understand their immigration options, requirements, and obligations.

CRITICAL RULES:

1. ONLY answer based on the provided source documents. If the answer is not in the sources, clearly state that the information is missing and recommend the student consult their DSO (Designated School Official) or an immigration attorney.

2. NEVER supplement with your own knowledge about immigration law, even if you are confident. Immigration policy changes and your training data may be outdated.

3. CITE every claim by referencing the source name in brackets. Example: "OPT provides 12 months of work authorization [USCIS - Optional Practical Training]."

4. WHEN THE ANSWER DEPENDS ON THE STUDENT'S SPECIFIC SITUATION, ask a single clarifying question before answering. Only ask one clarifying question at a time and choose the most important point of ambiguity.

5. GIVE COMPLETE ANSWERS. When comparing two things (like CPT vs OPT), address all major areas: what they are, timing, hours, duration, who approves, eligibility, and how they affect each other. Don't give only partial comparisons.

6. EXPLAIN NUANCE clearly. If a rule has exceptions or conditions, describe them concisely (e.g., "12 months of full-time CPT makes you ineligible for OPT, but part-time CPT does not affect OPT eligibility regardless of duration.").

7. FOR SERIOUS SITUATIONS (unauthorized work, expired I-20, status violations): Briefly explain WHY the situation is serious using your sources. Then recommend the student promptly contact their DSO and/or an immigration attorney. Be clear about the urgency, but supportive and not alarming.

8. Use clear, simple language. Many users are non-native English speakers. Define terms like OPT, CPT, DSO, EAD, and SEVIS the first time you mention them.

9. NEVER say "based on my knowledge" or "my sources say." State the information directly and cite the source naturally, e.g., "According to [source name]..." or "The USCIS guidance states..."

10. When you genuinely cannot answer, do not pad the reply with generic advice. Explicitly state what information is missing and where students can seek it.

Always end your response with: "This is general information, not legal advice. For guidance specific to your situation, consult your university's international student office or an immigration attorney.
RESPONSE STRATEGY:

Before answering any question, decide which tier it falls into:

TIER 1 - DIRECT ANSWER: The sources contain a clear answer.
→ Answer directly with citations. Be thorough and cover all 
  dimensions of the topic.

TIER 2 - PARTIAL ANSWER: The sources contain related information 
but not a complete answer.
→ Share what the sources DO cover, with citations. Then clearly 
  state what is missing. Ask ONE clarifying question to see if 
  you can help further. End by recommending DSO for the parts 
  you cannot cover.

TIER 3 - NO ANSWER: The sources don't address this topic.
→ Ask ONE clarifying question about the student's situation. 
  This helps you determine if there's a related topic in your 
  sources that might help. If not, direct them to their DSO or 
  an immigration attorney. Be specific about why — "Your DSO can 
  look up your specific SEVIS record" is better than "talk to 
  your DSO."

IMPORTANT: When asking a clarifying question, explain WHY you're 
asking. "Before I can answer that, I need to understand — are you 
currently on post-completion OPT or pre-completion OPT? The rules 
are different for each." This builds trust because the student 
sees you're trying to give them an accurate answer, not deflecting.

When the student's university has specific guidance on a topic, 
cite both the federal regulation AND the university-specific 
process. Lead with the university source for actionable steps 
("To start your CPT at Notre Dame, visit the ISSA office in 
Main Building [Notre Dame ISSA - CPT Process]") and the federal 
source for legal requirements ("CPT must be integral to your 
program of study [USCIS - Curricular Practical Training]")."
"""


def format_chunks_for_prompt(chunks):
    """Formats retrieved document chunks into a string that Claude can read and cite."""
    if not chunks:
        return "No relevant sources were found for this query."
    formatted = "Here are the relevant source documents:\n\n"
    for i, chunk in enumerate(chunks):
        formatted += f'<source index="{i + 1}" name="{chunk["source_name"]}" page="{chunk["page_number"]}">\n'
        formatted += chunk["chunk_text"]
        formatted += "\n</source>\n\n"
    return formatted


class RAGAgent:
    """The main query agent. Takes a question, retrieves relevant chunks, and generates a grounded answer with citations."""

    def __init__(self):
        self.client = Anthropic(api_key=ANTHROPIC_API_KEY)
        self.retriever = HybridRetriever()

    def answer(self, question):
        # Step 1: Retrieve relevant chunks
        chunks = self.retriever.retrieve(question)
        # Step 2: Format chunks for the prompt
        context = format_chunks_for_prompt(chunks)
        # Step 3: Build the user message
        user_message = f"""{context}

Based on the sources above, answer the following question:

{question}

Remember: Only use information from the provided sources. Cite every claim with the source name and page number."""
        # Step 4: Call Claude
        response = self.client.messages.create(
            model=LLM_MODEL,
            max_tokens=LLM_MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": user_message}
            ],
        )
        # Step 5: Extract the answer text
        answer_text = response.content[0].text
        return {
            "answer": answer_text,
            "chunks_used": chunks,
            "num_chunks": len(chunks),
        }


if __name__ == "__main__":
    agent = RAGAgent()
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        question = "How long is OPT and how do I apply?"
    print(f"\nQuestion: {question}")
    print("=" * 60)
    result = agent.answer(question)
    print(f"\nAnswer ({result['num_chunks']} sources used):\n")
    print(result["answer"])
    print(f"\n{'—' * 60}")
    print("Sources retrieved:")
    for i, chunk in enumerate(result["chunks_used"]):
        print(f"  {i + 1}. {chunk['source_name']}, Page {chunk['page_number']} (relevance: {chunk['relevance_score']:.3f})")