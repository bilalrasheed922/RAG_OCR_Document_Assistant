import cohere
import fitz
from pinecone import Pinecone, ServerlessSpec
from ocr import OCRProcessor


class VectorStore:

    def __init__(self, file_path: str, cohere_api_key: str, pinecone_api_key: str):
        self.file_path = file_path
        self.co = cohere.Client(cohere_api_key)
        self.pinecone_api_key = pinecone_api_key

        self.chunks = []
        self.embeddings = []
        self.retrieve_top_k = 10
        self.rerank_top_k = 3
        self.ocr = OCRProcessor()

        # Load document
        self.load_document()

        self.split_text()
        self.embed_chunks()
        self.index_chunks()

    # -------------------------
    # LOAD DOCUMENT
    # -------------------------
    def load_document(self):

        if self.file_path.endswith(".pdf"):
            self.pdf_text = self.extract_text_from_pdf(self.file_path)

        elif self.file_path.endswith(".txt"):
            with open(self.file_path, "r", encoding="utf-8") as f:
                self.pdf_text = f.read()

        else:
            raise ValueError("Unsupported file format")

    # -------------------------
    # PDF TEXT EXTRACTION
    # -------------------------
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        text = ""
        with fitz.open(pdf_path) as pdf:
            for page_num in range(pdf.page_count):
                page = pdf.load_page(page_num)
                text += page.get_text("text")
        return text

    # -------------------------
    # SPLIT TEXT
    # -------------------------
    def split_text(self, chunk_size=1000):
        sentences = self.pdf_text.split(". ")
        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) < chunk_size:
                current_chunk += sentence + ". "
            else:
                self.chunks.append(current_chunk)
                current_chunk = sentence + ". "

        if current_chunk:
            self.chunks.append(current_chunk)

    # -------------------------
    # EMBEDDINGS
    # -------------------------
    def embed_chunks(self, batch_size=90):
        total_chunks = len(self.chunks)

        for i in range(0, total_chunks, batch_size):
            batch = self.chunks[i:min(i + batch_size, total_chunks)]

            batch_embeddings = self.co.embed(
                texts=batch,
                input_type="search_document",
                model="embed-english-v3.0"
            ).embeddings

            self.embeddings.extend(batch_embeddings)

    # -------------------------
    # PINECONE INDEXING
    # -------------------------
    def index_chunks(self):

        pc = Pinecone(api_key=self.pinecone_api_key)
        index_name = 'rag-qa-bot'

        # Delete existing index to start fresh
        if index_name in pc.list_indexes().names():
            pc.delete_index(index_name)

        # Create new index
        pc.create_index(
            name=index_name,
            dimension=len(self.embeddings[0]),
            metric='cosine',
            spec=ServerlessSpec(
                cloud='aws',
                region='us-east-1'
            )
        )

        self.index = pc.Index(index_name)

        chunks_metadata = [{'text': chunk} for chunk in self.chunks]
        ids = [str(i) for i in range(len(self.chunks))]

        vectors = list(zip(ids, self.embeddings, chunks_metadata))
        self.index.upsert(vectors=vectors)

    # -------------------------
    # RETRIEVE
    # -------------------------
    def retrieve(self, query: str) -> list:

        query_emb = self.co.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type="search_query"
        ).embeddings

        res = self.index.query(
            vector=query_emb,
            top_k=self.retrieve_top_k,
            include_metadata=True
        )

        return [match["metadata"] for match in res["matches"]]