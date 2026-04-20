import cohere
import uuid

from db import save_chat


class Chatbot:
    def __init__(self, vectorstore, cohere_api_key: str):
        self.vectorstore = vectorstore
        self.conversation_id = str(uuid.uuid4())
        self.co = cohere.Client(cohere_api_key)

    def respond(self, user_message: str):

        # 1. Retrieve docs
        retrieved_docs = self.vectorstore.retrieve(user_message)

        documents = [
            {"text": doc["text"]} if isinstance(doc, dict) else {"text": doc}
            for doc in retrieved_docs
        ]

        # 3. Generate response (NON-STREAMING)
        response = self.co.chat(
            model="command-a-03-2025",
            message=user_message,
            documents=documents,
            conversation_id=self.conversation_id,
            preamble="""
    You are a document-based AI assistant.

    STRICT RULES:
    - Only answer using the provided documents
    - If answer is not in documents, say: "Not found in document"
    - Be concise and accurate
    - If possible, include exact phrases from the document
    """
        )

        bot_answer = response.text

        # 4. Save to DB
        save_chat(user_message, bot_answer)

        return bot_answer, retrieved_docs