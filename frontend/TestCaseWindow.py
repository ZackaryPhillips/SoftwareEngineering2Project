import tkinter as tk
from tkinter import filedialog, messagebox

from api import generate_test_code, get_test_case
from lib.model import Bug_Report


class TestCaseWindow:
    """Shows the AI's suggested test case, then turns it into a test file the user can run or save."""

    def __init__(self, app, the_bug: Bug_Report, history_id: str):
        self.app, self.the_bug, self.history_id = app, the_bug, history_id
        window = self.window = tk.Toplevel(app.root)
        window.title("Test Case Window")
        window.geometry("900x700")

        suggestion_frame = tk.LabelFrame(window, text="Suggested test case")
        suggestion_frame.pack(fill="x", padx=5, pady=5)
        self.text_suggestion = tk.Text(suggestion_frame, height=9, state="disabled", wrap="word")
        self.text_suggestion.pack(fill="x", padx=5, pady=5)
        self.button_generate = tk.Button(suggestion_frame, text="Generate test file", state="disabled",
                                         command=self.generate)
        self.button_generate.pack(pady=(0, 5))

        self.label_status = tk.Label(window, anchor="w", justify="left", wraplength=870)
        self.label_status.pack(side="bottom", fill="x", padx=10, pady=(0, 10))

        code_frame = tk.LabelFrame(window, text="Test file (review and edit it before running)")
        code_frame.pack(fill="both", expand=True, padx=5, pady=5)
        buttons = tk.Frame(code_frame)
        buttons.pack(side="bottom", pady=5)
        self.button_run = tk.Button(buttons, text="Run on suggested fix", state="disabled", command=self.run)
        self.button_run.pack(side="left", padx=5)
        self.button_save = tk.Button(buttons, text="Save test file", state="disabled", command=self.save)
        self.button_save.pack(side="left", padx=5)
        self.text_code = tk.Text(code_frame, font="TkFixedFont", wrap="none", undo=True)
        self.text_code.pack(fill="both", expand=True, padx=5, pady=5)

        self.show_suggestion("Loading test case...")
        app.run_in_background(lambda: get_test_case(the_bug.get_bug_id()), self.finish_suggestion)

    def show_suggestion(self, text: str):
        self.text_suggestion.config(state="normal")
        self.text_suggestion.delete('1.0', 'end')
        self.text_suggestion.insert('end', text)
        self.text_suggestion.config(state="disabled")

    def finish_suggestion(self, suggestion: str | None, error: Exception | None):
        if not self.window.winfo_exists():
            return  # the window was closed before the reply arrived
        self.show_suggestion(f"Unable to load test case: {error}" if error else suggestion)
        if not error:
            self.button_generate.config(state="normal")

    def generate(self):
        suggestion = self.text_suggestion.get('1.0', 'end').strip()
        self.button_generate.config(state="disabled")
        self.label_status.config(text="The AI is writing the test file...")
        self.app.run_in_background(lambda: generate_test_code(self.the_bug.get_bug_id(), suggestion),
                                   self.finish_generate)

    def finish_generate(self, code: str | None, error: Exception | None):
        if not self.window.winfo_exists():
            return
        self.button_generate.config(state="normal")
        if error:
            self.label_status.config(text=f"The test file could not be generated: {error}")
            return
        self.text_code.delete('1.0', 'end')
        self.text_code.insert('end', code)
        self.button_save.config(state="normal")
        if self.the_bug.get_proposed_fix() and self.the_bug.get_files():
            self.button_run.config(state="normal")
            self.label_status.config(text="Check that the test is correct, then run it on the original and fixed code.")
        else:
            self.label_status.config(text="You can save this test. Running it here needs attached files and a suggested fix.")

    def run(self):
        self.button_run.config(state="disabled")
        self.label_status.config(text="Running the test on the original code and the fixed code...")
        self.app.run_tests(self.the_bug, self.history_id, test_code=self.text_code.get('1.0', 'end-1c'),
                           on_done=self.finish_run)

    def finish_run(self, message: str):
        if self.window.winfo_exists():
            self.button_run.config(state="normal")
            self.label_status.config(text=message)

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.window, title="Save test file", initialfile="test_bug.py",
                                            defaultextension=".py", filetypes=[("Python files", "*.py")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.text_code.get('1.0', 'end-1c'))
        except OSError as e:
            messagebox.showerror("Test not saved", str(e), parent=self.window)
        else:
            self.label_status.config(text=f"Saved to {path}")
