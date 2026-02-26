import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# 1. Configuration
BASE_MODEL = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
NEW_MODEL = "honeypot-llm"

print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

base_model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL,
    torch_dtype=torch.float16,
    device_map="auto"
)

model = PeftModel.from_pretrained(base_model, NEW_MODEL)
model.eval()

print("Model loaded! Type 'exit' to quit.")

while True:
    command = input("root@server:~$ ")
    if command.lower() == "exit":
        break

    # FORMAT: Match training data
    prompt = f"### Instruction:\nSimulate the output of a Linux terminal for the following command. Do not explain.\n\n### Input:\n{command}\n\n### Response:\n"

    inputs = tokenizer(prompt, return_tensors="pt").to("cuda")

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=100,
            temperature=0.1,
            pad_token_id=tokenizer.eos_token_id,
            do_sample=True  # Required for temperature
        )

    full_text = tokenizer.decode(outputs[0], skip_special_tokens=True)

    # --- CLEANUP LOGIC ---
    try:
        # 1. Get only the response part
        response = full_text.split("### Response:\n")[-1]

        # 2. Remove any explanations (the model is hallucinating them)
        if "### Explanation:" in response:
            response = response.split("### Explanation:")[0]

        # 3. Remove the "Instruction" tag if it loops back
        if "### Instruction:" in response:
            response = response.split("### Instruction:")[0]

    except:
        response = full_text

    # Print cleanly
    print(response.strip())