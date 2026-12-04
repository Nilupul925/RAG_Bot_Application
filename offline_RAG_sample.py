import torch
from langchain_huggingface import (
    HuggingFacePipeline,
)

# Our local LLM model
LOCAL_MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"

# Check local machine support either GPU or CPU
DEVICE = "GPU" if torch.cuda.is_available() else "CPU"
print(f"Running on: {DEVICE}")

# Setup llm model (runs locally on machine)
llm = HuggingFacePipeline.from_model_id(
    model_id=LOCAL_MODEL_ID,
    task="text-generation",
    device=0 if DEVICE == "GPU" else -1,  # 0 = first GPU, -1 = CPU
    model_kwargs={"dtype": torch.float16 if DEVICE == "GPU" else torch.float32},
    pipeline_kwargs={
        "max_new_tokens": 700,
        "do_sample": True,
        "temperature": 0.3,
        "return_full_text": False,  # return only the answer, not the prompt
    },
)
