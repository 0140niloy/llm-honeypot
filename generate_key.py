import json
import random

files = ["passwd", "shadow", "id_rsa", "config.php", "database.yml", "backup.zip", "notes.txt"]
users = ["root", "admin", "www-data", "user1", "guest"]


def random_perms():
    p = random.choice(["-", "d"])
    p += random.choice(["r", "-"])
    p += random.choice(["w", "-"])
    p += random.choice(["x", "-"])
    p += random.choice(["r", "-"])
    p += random.choice(["-", "x"])
    p += random.choice(["r", "-"])
    p += random.choice(["-", "x"])
    return p


dataset = []

print("Generating 2000 training examples...")

for _ in range(2000):
    cmd_type = random.choice(["ls", "cat", "whoami", "id", "ps", "netstat", "pwd", "error"])
    cmd = ""
    output = ""

    if cmd_type == "ls":
        cmd = "ls -la"
        out_lines = ["total 32"]
        for _ in range(random.randint(2, 6)):
            perms = random_perms()
            size = random.randint(100, 5000)
            fname = random.choice(files)
            out_lines.append(f"{perms} 1 root root {size} Jan 1 12:00 {fname}")
        output = "\n".join(out_lines)

    elif cmd_type == "cat":
        fname = random.choice(files)
        cmd = f"cat {fname}"
        if "id_rsa" in fname:
            output = "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEA...\n-----END RSA PRIVATE KEY-----"
        elif "passwd" in fname:
            output = f"root:x:0:0:root:/root:/bin/bash\n{random.choice(users)}:x:1000:1000::/home/user:/bin/sh"
        else:
            output = f"Content of {fname}.\nData logs."

    elif cmd_type == "whoami":
        cmd = "whoami"
        output = random.choice(users)

    elif cmd_type == "id":
        cmd = "id"
        output = f"uid=0({random.choice(users)}) gid=0(root) groups=0(root)"

    elif cmd_type == "pwd":
        cmd = "pwd"
        output = random.choice(["/root", "/var/www/html", "/home/admin", "/tmp"])

    elif cmd_type == "ps":
        cmd = "ps aux"
        output = "USER       PID %CPU %MEM COMMAND\nroot         1  0.0  0.1 /sbin/init\nroot       450  0.5  2.0 /usr/bin/python3 server.py"

    elif cmd_type == "netstat":
        cmd = "netstat -tulpn"
        port = random.randint(8000, 9000)
        output = f"Proto Local Address         State       PID/Program\ntcp   0.0.0.0:{port}          LISTEN      1234/python"

    elif cmd_type == "error":
        wrong_cmd = random.choice(["rm", "sudo", "apt", "yum", "docker"])
        cmd = f"{wrong_cmd} --random-flag"
        output = f"bash: {wrong_cmd}: command not found"

    # STRICT FORMAT - No explanations allowed
    prompt = f"### Instruction:\nSimulate the output of a Linux terminal.\n\n### Input:\n{cmd}\n\n### Response:\n{output}"

    dataset.append({"text": prompt})

with open("terminal_large_dataset.jsonl", "w") as f:
    for entry in dataset:
        f.write(json.dumps(entry) + "\n")

print("Done! Saved to terminal_large_dataset.jsonl")