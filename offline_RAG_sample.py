import os

os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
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

# Define prompt template
template = """
You are an intelligent chatbot. Answer the following question based on provided context only.
If you don't know the answer, say "I don't know" and do not make up an answer.

{question}

Context:{context}

Answer:
"""

prompt = ChatPromptTemplate.from_template(template=template)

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

# Load pdf document
doc_loader = PyPDFLoader("doc.pdf")
doc = doc_loader.load()

# Split the doc into chunks
chunks = text_splitter.split_documents(doc)

# Create a vector store from the doc chunks
vector_store = Chroma.from_documents(documents=chunks, embedding=embedding_model)

# Create a retriever from the vector store
retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 3})

# Setup output parser(String)
output_parser = StrOutputParser()
# Use an output parser to convert raw, unstructured text from a Large Language Model (LLM) into structured, predictable data


# Join only the text of the retrieved chunks (drops Document metadata noise)
def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)


# Define the chain
chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | chat_model
    | output_parser
)

response = chain.invoke(input="explain what is the PID mean?")
print(response)
