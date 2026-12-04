import torch
from langchain_chroma import Chroma
from langchain_classic.chains import (
    create_history_aware_retriever,
)
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_huggingface import (
    ChatHuggingFace,
    HuggingFaceEmbeddings,
    HuggingFacePipeline,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Our local LLM model and EMBEDDING model
LOCAL_MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"
EMBEDDING_ID = "sentence-transformers/all-mpnet-base-v2"

# Check local machine support either cpu or cuda(GPU)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Running on: {DEVICE}")

# Setup llm model (runs locally on machine)
llm = HuggingFacePipeline.from_model_id(
    model_id=LOCAL_MODEL_ID,
    task="text-generation",
    device=0 if DEVICE == "cuda" else -1,  # 0 = first GPU, -1 = CPU
    model_kwargs={"dtype": torch.float16 if DEVICE == "cuda" else torch.float32},
    pipeline_kwargs={
        "max_new_tokens": 700,
        "do_sample": True,
        "temperature": 0.3,
        "return_full_text": False,  # return only the answer, not the prompt
    },
)
# Wrap the model pipeline as chat_model
chat_model = ChatHuggingFace(llm=llm)

# Setup embedding model (runs locally)
embedding_model = HuggingFaceEmbeddings(
    model_name=EMBEDDING_ID,
    model_kwargs={"device": DEVICE},
    encode_kwargs={"normalize_embeddings": True},
)

# Initialize the txt splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=700, chunk_overlap=100, separators=["\n\n", "\n", " ", ""]
)

# Load pdf document
doc_loader = PyPDFLoader("doc.pdf")
doc = doc_loader.load()

# Split the doc into chunks
chunks = text_splitter.split_documents(doc)

# Setup the vector store using the documents and embedding model
vector_store = Chroma.from_documents(
    documents=chunks,
    embedding=embedding_model,
)

# A retriever from the vector store
retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 3})

# History awareness: To maintain the context of the conversation, we can use a history-aware retriever.
# This allows the model to consider previous interactions when generating responses. We can implement this by using a memory mechanism that stores past queries and responses.
contextualize_system_prompt = (
    "Given a chat history and the latest user question which might reference context "
    "in the chat history, formulate a standalone question which can be understood "
    "without the chat history. Do NOT answer the question, just reformulate it if "
    "needed and otherwise return it as is."
)
contextualize_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", contextualize_system_prompt),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)
history_aware_retriever = create_history_aware_retriever(
    chat_model, retriever, contextualize_prompt
)

# System prompt for the LLM
system_prompt = """
You are an intelligent chatbot. Answer the following question based on provided context only.
If you don't know the answer, say "I don't know" and do not make up an answer.

{question}

Context:{context}

Answer:
"""
# Create a prompt template for the LLM
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", system_prompt),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)
