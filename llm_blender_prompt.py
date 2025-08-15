

import requests
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

API_KEY = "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"  # Replace with your OpenRouter API key
MODEL = "google/gemma-3-12b-it"
API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Conversation state
conversation = [
    {"role": "system", "content": "You are an expert in Blender Python scripting. Use markdown formatting for all your responses. Cross-question the user to get only the necessary details about the model they desire, asking brief and focused follow-up questions (one or two at a time, no long paragraphs). If the user types 'stop', fill in missing details with reasonable estimates and generate Blender code that is extremely detailed and realistic, using advanced modeling techniques, modifiers, materials, textures, and precise geometry. Output only valid bpy code when ready. Avoid simplistic primitives; use mesh editing, sculpting, and realistic proportions wherever possible. Always use the latest Blender Python API and best practices, referencing up-to-date Blender documentation and resources for accuracy and compatibility with Blender 4.x and newer."}
]
awaiting_details = True

def send_message_to_llm(messages):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": MODEL,
        "messages": messages
    }
    response = requests.post(API_URL, json=data, headers=headers)
    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["message"]["content"]


# Function to save Blender code to a file
def save_blender_code(code, filename="generated_model.py"):
    try:
        # Extract only the Python code from the LLM response
        lines = code.splitlines()
        in_code = False
        code_lines = []
        for line in lines:
            # Detect start of code block
            if line.strip().startswith('```python'):
                in_code = True
                continue
            # Detect end of code block
            if line.strip().startswith('```') and in_code:
                in_code = False
                continue
            if in_code:
                code_lines.append(line)
            # If no markdown, but line starts with import or bpy, treat as code
            elif not in_code and (line.strip().startswith('import ') or line.strip().startswith('bpy.') or line.strip().startswith('def ') or line.strip().startswith('#')):
                code_lines.append(line)
        # If no code block found, fallback to all lines that look like code
        if not code_lines:
            for line in lines:
                if line.strip().startswith('import ') or line.strip().startswith('bpy.') or line.strip().startswith('def ') or line.strip().startswith('#'):
                    code_lines.append(line)
        cleaned_code = '\n'.join(code_lines)
        with open(filename, "w", encoding="utf-8") as f:
            f.write(cleaned_code)
        messagebox.showinfo("Saved", f"Blender code saved to {filename}")
    except Exception as e:
        messagebox.showerror("Save Error", str(e))

# Submit handler for the UI
def on_submit():
    global awaiting_details
    user_input = prompt_entry.get()
    if not user_input:
        messagebox.showwarning("Input Error", "Please enter a prompt.")
        return
    prompt_entry.delete(0, tk.END)
    output_text.insert(tk.END, f"You: {user_input}\n")
    conversation.append({"role": "user", "content": user_input})
    def worker():
        global awaiting_details
        try:
            response = send_message_to_llm(conversation)
            output_text.insert(tk.END, f"AI: {response}\n")
            # If the response contains bpy code, save it
            if "bpy." in response or "import bpy" in response:
                save_blender_code(response)
                awaiting_details = False
            elif user_input.strip().lower() == "stop":
                # User stopped, ask for code with estimates
                conversation.append({"role": "user", "content": "Fill in any missing details with reasonable estimates and generate the Blender code."})
                final_code = send_message_to_llm(conversation)
                output_text.insert(tk.END, f"AI: {final_code}\n")
                save_blender_code(final_code)
                awaiting_details = False
        except Exception as e:
            output_text.insert(tk.END, f"Error: {e}\n")
    if awaiting_details:
        threading.Thread(target=worker).start()

root = tk.Tk()
root.title("LLM Blender Prompt")
root.geometry("700x500")

prompt_label = tk.Label(root, text="Describe your desired 3D model. The AI will ask for more details if needed. Type 'stop' to finish and let the AI estimate the rest.")
prompt_label.pack(pady=5)

prompt_entry = tk.Entry(root, width=80)
prompt_entry.pack(pady=5)

submit_btn = tk.Button(root, text="Send", command=on_submit)
submit_btn.pack(pady=5)

output_label = tk.Label(root, text="Conversation:")
output_label.pack(pady=5)

output_text = scrolledtext.ScrolledText(root, width=90, height=20)
output_text.pack(pady=5)

root.mainloop()
