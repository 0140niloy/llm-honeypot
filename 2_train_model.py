import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
)
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig

# 1. Configuration
MODEL_NAME = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
NEW_MODEL_NAME = "honeypot-llm"
DATASET_FILE = "terminal_large_dataset.jsonl"

# 2. Load Dataset
print("Loading dataset...")
dataset = load_dataset("json", data_files=DATASET_FILE, split="train")

# 3. Load Tokenizer
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

# 4. Load Base Model (Optimized for 4GB VRAM)
print("Loading model onto GTX 1050...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16,  # Essential for saving memory
    device_map="auto"
)

# 5. LoRA Configuration
peft_config = LoraConfig(
    r=16,
    lora_alpha=16,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
)

# 6. Training Arguments (Optimized for 4GB VRAM)
training_args = SFTConfig(
    output_dir="./results",
    per_device_train_batch_size=1,   # MUST be 1 for 4GB VRAM
    gradient_accumulation_steps=8,   # Simulates batch size of 8
    learning_rate=2e-4,
    logging_steps=5,
    num_train_epochs=3,
    fp16=True,                       # Essential for GPU speed
    optim="adamw_torch",
    max_length=256,                  # Reduced to 256 to fit in VRAM
    packing=False,
)

# Formatting Function
def formatting_prompts_func(examples):
    return examples["text"]

# 7. The Trainer
trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    formatting_func=formatting_prompts_func,
    peft_config=peft_config,
    args=training_args,
)

# 8. Train!
print("Starting training...")
trainer.train()

# 9. Save
trainer.model.save_pretrained(NEW_MODEL_NAME)
tokenizer.save_pretrained(NEW_MODEL_NAME)
print(f"Model saved to {NEW_MODEL_NAME}")