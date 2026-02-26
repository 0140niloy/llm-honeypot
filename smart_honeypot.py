import paramiko
import socket
import threading
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# --- 1. Load Your Local Model ---
print("Loading Honeypot Model...")
BASE_MODEL = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
MODEL_PATH = "honeypot-llm"  # Your trained model folder

tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
base_model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL, torch_dtype=torch.float16, device_map="auto"
)
model = PeftModel.from_pretrained(base_model, MODEL_PATH)
model.eval()
print("Model Loaded!")


def get_llm_response(command):
    # 1. Handle simple state commands
    if command.strip() in ["exit", "quit"]:
        return "logout"

    # 2. Construct Prompt
    prompt = f"### Instruction:\nSimulate the output of a Linux terminal. Do not explain.\n\n### Input:\n{command}\n\n### Response:\n"

    inputs = tokenizer(prompt, return_tensors="pt").to("cuda")

    # 3. Generate
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=100,
            temperature=0.1,
            pad_token_id=tokenizer.eos_token_id
        )

    full_text = tokenizer.decode(outputs[0], skip_special_tokens=True)

    # Clean up the output
    try:
        response = full_text.split("### Response:\n")[-1]
        if "### Explanation:" in response:
            response = response.split("### Explanation:")[0]
        return response.strip()
    except:
        return "command not found"


# --- 2. SSH Server Class ---
class FakeSSHServer(paramiko.ServerInterface):
    def __init__(self):
        self.event = threading.Event()

    def check_auth_password(self, username, password):
        return paramiko.AUTH_SUCCESSFUL  # Accept all passwords

    def get_allowed_auths(self, username):
        return 'password'

    def check_channel_request(self, kind, chanid):
        if kind == 'session':
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_pty_request(self, chanid, term, width, height, pixelwidth, pixelheight, modes):
        return True

    def check_channel_shell_request(self, chanid):
        return True


# --- 3. Server Loop ---
def start_server(port=2222):
    # Load Host Key
    try:
        host_key = paramiko.RSAKey(filename='host_key')
    except FileNotFoundError:
        print("Error: 'host_key' not found. Run: ssh-keygen -f host_key")
        return

    # Setup Socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('0.0.0.0', port))
    sock.listen(100)
    print(f"[*] Honeypot listening on port {port}...")

    while True:
        client_sock, addr = sock.accept()
        print(f"[+] Connection from: {addr[0]}")

        transport = paramiko.Transport(client_sock)
        transport.add_server_key(host_key)
        server = FakeSSHServer()

        try:
            transport.start_server(server=server)
        except:
            continue

        chan = transport.accept(20)
        if chan is None:
            continue

        chan.send(b"Welcome to Ubuntu 20.04 LTS\n")
        chan.send(b"root@server:~$ ")

        # Inner Loop: Handle one connection
        while True:
            try:
                command = b""
                while True:
                    # Read 1 byte at a time
                    char = chan.recv(1)
                    if not char:
                        break

                    # Handle Enter key
                    if char in [b'\r', b'\n']:
                        chan.send(b"\n")
                        break
                    # Handle Backspace
                    elif char == b'\x7f':
                        if len(command) > 0:
                            command = command[:-1]
                            chan.send(b"\b \b")
                    # Handle regular typing
                    else:
                        command += char
                        chan.send(char)  # Echo back

                cmd_str = command.decode("utf-8", errors='ignore').strip()

                if not cmd_str:
                    chan.send(b"root@server:~$ ")
                    continue

                print(f"\t[CMD] {addr[0]}: {cmd_str}")

                # Get AI Response
                ai_output = get_llm_response(cmd_str)

                if cmd_str.lower() in ['exit', 'logout']:
                    chan.send(b"Connection closed.\n")
                    chan.close()
                    break

                chan.send(ai_output.encode() + b"\n")
                chan.send(b"root@server:~$ ")

            except Exception as e:
                print(f"Error: {e}")
                chan.close()
                break


if __name__ == "__main__":
    start_server(port=2222)