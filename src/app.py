import streamlit as st
from vectorstore import VectorStore
from chatbot import Chatbot
from db import get_chat_history, categorize_by_date
from export_handler import generate_export_document
import uuid
from datetime import datetime


def main():
    st.title("Document Assistant Bot 🤖")
    st.write("Upload a PDF or Image, then ask questions!")

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    if "vectorstore" not in st.session_state:
        st.session_state["vectorstore"] = None

    if "chatbot" not in st.session_state:
        st.session_state["chatbot"] = None

    if "user_query_input" not in st.session_state:
        st.session_state["user_query_input"] = ""

    if "current_mode" not in st.session_state:
        st.session_state["current_mode"] = "PDF Document"

    if "selected_chat_id" not in st.session_state:
        st.session_state["selected_chat_id"] = None

    if "selected_question" not in st.session_state:
        st.session_state["selected_question"] = None

    if "selected_answer" not in st.session_state:
        st.session_state["selected_answer"] = None

    if "uploaded_filename" not in st.session_state:
        st.session_state["uploaded_filename"] = None

    with st.sidebar:
        st.header("API Keys 🔑")
        cohere_api_key = st.text_input("Cohere API Key", type="password")
        pinecone_api_key = st.text_input("Pinecone API Key", type="password")
        
        # Chat History Section
        st.markdown("---")
        st.header("Chat History 📋")
        
        # Fetch chat history from database
        try:
            chat_records = get_chat_history()
            
            if chat_records:
                categorized_history = categorize_by_date(chat_records)
                
                # Display chat history by date category
                for category in ["Today", "Yesterday", "This Week", "This Month", "Earlier"]:
                    if category in categorized_history:
                        with st.expander(f"📅 {category}", expanded=(category == "Today")):
                            for record in categorized_history[category]:
                                chat_id, question, answer, created_at = record
                                
                                # Display question as clickable button
                                if st.button(
                                    question[:40] + "..." if len(question) > 40 else question,
                                    key=f"chat_{chat_id}",
                                    use_container_width=True
                                ):
                                    st.session_state["selected_chat_id"] = chat_id
                                    st.session_state["selected_question"] = question
                                    st.session_state["selected_answer"] = answer
                                    st.rerun()
            else:
                st.info("No chat history yet. Start by asking a question!")
        except Exception as e:
            st.warning(f"Could not load chat history: {e}")

    mode = st.radio("Select Input Type", ["PDF Document", "Image OCR"])

    # Clear chat history and query when mode changes
    if mode != st.session_state["current_mode"]:
        st.session_state["chat_history"] = []
        st.session_state["user_query_input"] = ""
        st.session_state["current_mode"] = mode
        st.rerun()

    uploaded_file = None
    uploaded_image = None

    if mode == "PDF Document":
        uploaded_file = st.file_uploader("Upload PDF file", type="pdf")
        if uploaded_file:
            st.session_state["uploaded_filename"] = uploaded_file.name

    elif mode == "Image OCR":
        uploaded_image = st.file_uploader("Upload Image file", type=["png", "jpg", "jpeg"])
        if uploaded_image:
            st.session_state["uploaded_filename"] = uploaded_image.name

    user_query = st.text_input(
        "Ask a question based on the document",
        key="user_query_input",
        value=st.session_state["user_query_input"]
    )

    if st.button("Submit"):

        if not cohere_api_key or not pinecone_api_key:
            st.error("Please enter API keys")
            return

        with st.spinner("Processing input..."):

            if mode == "PDF Document":

                if uploaded_file is None:
                    st.error("Please upload a PDF file")
                    return

                file_path = "uploaded_document.pdf"

                with open(file_path, "wb") as f:
                    f.write(uploaded_file.read())

                vectorstore = VectorStore(
                    file_path,
                    cohere_api_key,
                    pinecone_api_key
                )

            elif mode == "Image OCR":

                if uploaded_image is None:
                    st.error("Please upload an image file")
                    return

                from ocr import OCRProcessor

                ocr = OCRProcessor()

                image_path = "uploaded_image.png"

                with open(image_path, "wb") as f:
                    f.write(uploaded_image.read())

                extracted_text = ocr.extract_text_from_image(image_path)

                # Save to documents table
                ocr.save_document(uploaded_image.name, extracted_text)

                # Save OCR text as temp file (reuse same pipeline)
                text_file = "ocr_text.txt"
                with open(text_file, "w", encoding="utf-8") as f:
                    f.write(extracted_text)

                vectorstore = VectorStore(
                    text_file,
                    cohere_api_key,
                    pinecone_api_key
                )

            chatbot = Chatbot(vectorstore, cohere_api_key)
            st.session_state["vectorstore"] = vectorstore
            st.session_state["chatbot"] = chatbot

        if user_query:

            with st.spinner("Generating response..."):

                response, retrieved_docs = chatbot.respond(user_query)

                st.session_state["chat_history"].append({
                    "question": user_query,
                    "response": response,
                    "retrieved_docs": retrieved_docs,
                    "filename": st.session_state["uploaded_filename"],
                    "timestamp": datetime.now()
                })

    # Display chat content
    if st.session_state["selected_chat_id"] is not None:
        # Display selected chat from history
        st.markdown("---")
        st.subheader("Chat History - Selected Conversation 💬")
        
        col1, col2 = st.columns([0.85, 0.15])
        with col1:
            st.write(f"**You:** {st.session_state['selected_question']}")
            st.write(f"**Bot:** {st.session_state['selected_answer']}")
        
        with col2:
            if st.button("✕", help="Clear selection"):
                st.session_state["selected_chat_id"] = None
                st.session_state["selected_question"] = None
                st.session_state["selected_answer"] = None
                st.rerun()
        
        # Add download button for chat history
        doc_content = generate_export_document(
            file_name="Chat History",
            question=st.session_state['selected_question'],
            response=st.session_state['selected_answer']
        )
        
        st.download_button(
            label="📥 Download as Word",
            data=doc_content,
            file_name=f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=False
        )
    
    elif st.session_state["chat_history"]:
        # Display latest response
        st.markdown("---")
        st.subheader("Chat History 💬")

        # Display only the latest response
        latest_chat = st.session_state["chat_history"][-1]
        user_query = latest_chat["question"]
        response = latest_chat["response"]
        retrieved_docs = latest_chat["retrieved_docs"]
        filename = latest_chat.get("filename", "Unknown Document")

        st.write(f"**You:** {user_query}")
        st.write(f"**Bot:** {response}")

        st.write("📄 Sources:")
        for doc in retrieved_docs:
            st.write(doc["text"][:200] + "...")
        
        # Add download button for current chat
        doc_content = generate_export_document(
            file_name=filename,
            question=user_query,
            response=response
        )
        
        st.download_button(
            label="📥 Download as Word",
            data=doc_content,
            file_name=f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=False
        )


if __name__ == "__main__":
    main()