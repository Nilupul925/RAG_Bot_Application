import torch
from langchain_huggingface import (
    ChatHuggingFace,
    HuggingFaceEmbeddings,
    HuggingFacePipeline,
)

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
