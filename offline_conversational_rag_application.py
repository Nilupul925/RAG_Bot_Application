import os
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from langchain_chroma import Chroma
from langchain_classic.chains import (
    create_history_aware_retriever,
    create_retrieval_chain,
)
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.chat_history import (
    BaseChatMessageHistory,
    InMemoryChatMessageHistory,
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_huggingface import (
    ChatHuggingFace,
    HuggingFaceEmbeddings,
    HuggingFacePipeline,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Our local LLM model and EMBEDDING model
LOCAL_MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"
EMBEDDING_ID = "sentence-transformers/all-mpnet-base-v2"
NUM_OF_MSG_STORE = 10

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
        "do_sample": False,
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
text_splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)

# Persist ChromaDB to Disk (Avoid runs in-memory)
BASE_DIR = Path(__file__).resolve().parent
PDF_PATH = BASE_DIR / "doc.pdf"
CHROMA_DIR = BASE_DIR / "chroma_db"

if not PDF_PATH.exists():
    raise FileNotFoundError(f"PDF not found at: {PDF_PATH}")

doc = PyPDFLoader(str(PDF_PATH)).load()
chunks = text_splitter.split_documents(doc)

if CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()):
    vector_store = Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=embedding_model,
    )
else:
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embedding_model,
        persist_directory=str(CHROMA_DIR),
    )

# # Load pdf document
# doc_loader = PyPDFLoader("doc.pdf")
# doc = doc_loader.load()

# # Split the doc into chunks
# chunks = text_splitter.split_documents(doc)

# # Setup the vector store using the documents and embedding model
# vector_store = Chroma.from_documents(
#     documents=chunks,
#     embedding=embedding_model,
# )

# A retriever from the vector store
retriever = vector_store.as_retriever(search_kwargs={"k": 3})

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

Context: {context}
"""

# Create a prompt template for the LLM
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", system_prompt),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

# Setup output parser(String)
# output_parser = StrOutputParser()

# Create chains using the LLM, history_aware_retriever, prompt template and output parser
# 1. Create a RetrievalQA chain
qa_chain = create_stuff_documents_chain(chat_model, prompt)
# 2. Create a RAG chain
rag_chain = create_retrieval_chain(history_aware_retriever, qa_chain)

# Store the session histories
store = {}


# Get the session history for a specific session_id
def get_session_history(session_id: str) -> BaseChatMessageHistory:
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    # Keep only the most recent 'n' messages (n/2 Q&A turns)
    if len(store[session_id].messages) > NUM_OF_MSG_STORE:
        store[session_id].messages = store[session_id].messages[-NUM_OF_MSG_STORE:]
    return store[session_id]


# 3. Conversational RAG chain with session history
conversational_rag_chain = RunnableWithMessageHistory(
    rag_chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
    output_messages_key="answer",
)


def continue_conversation(session_id: str = "001") -> None:
    """Run an interactive chat loop with support for switching session IDs."""
    print(
        f"Active session: '{session_id}'. "
        "Type '/session <id>' to switch sessions, or 'exit'/'quit' to stop."
    )
    while True:

        try:
            user_input = input(f"[{session_id}] You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break
        if user_input.lower().startswith("/session"):
            new_id = user_input[len("/session") :].strip()
            if not new_id:
                new_id = input("Enter new session ID: ").strip()
            if new_id:
                session_id = new_id
                print(f"Switched to session: '{session_id}'\n")
            else:
                print("Session ID unchanged.\n")
            continue

        response = conversational_rag_chain.invoke(
            {"input": user_input},
            config={"configurable": {"session_id": session_id}},
        )
        print(f"Bot: {response['answer']}\n")


if __name__ == "__main__":
    continue_conversation()
