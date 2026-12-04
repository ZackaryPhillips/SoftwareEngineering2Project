import tkinter as tk
from tkinter import messagebox, filedialog
from queue import Empty, Queue
import sqlite3
from threading import Thread
import time
from typing import Literal
import uuid
from api import post_bug, get_AI_response, get_ai_status, post_decision, relative_names, select_files
from fix_validator import validate_fix
from lib.model import Bug_Report
from history_store import HistoryStore
from TestCaseWindow import TestCaseWindow


DECISION_LABELS = {"accept": "Accepted", "reject": "Rejected", "modify": "Modified"}

# How each validate_fix() verdict is described to the user.
TEST_VERDICTS = {
    "verified": "Verified by tests",
    "not verified": "Not verified by tests",
    "inconclusive": "Inconclusive: no test failed before the fix, so these tests don't show that it works",
}

# Text and color of the indicator for each AI status.
AI_STATUS = {
    "remote": ("Remote AI (instructor's service)", "#1e6b34"),
    "local": ("Local AI (Ollama)", "#1a5fb4"),
    "mock": ("Mock AI (sample answers only)", "#8a5a00"),
    "unavailable": ("AI is unavailable", "#a1260d"),
    "no backend": ("Can't reach the backend", "#a1260d"),
}


class AppWindow:
    """GUI for a debugging assistant: describe a bug, get an AI diagnosis."""

    def __init__(self):
        root = tk.Tk()
        root.title("Debugging Application")
        root.geometry("1400x900")
        root.minsize(1000, 640)
        self.save_history_var = tk.BooleanVar(value=False)

        self.label_ai_status = tk.Label(root, text="Checking the AI...", anchor="e", fg="#555555")
        self.label_ai_status.pack(fill="x", padx=10)

        main_frame = tk.Frame(root)
        main_frame.pack(fill="both", expand=True)
        main_frame.grid_rowconfigure(0, weight=3)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=3, uniform="main")
        main_frame.grid_columnconfigure(1, weight=2, uniform="main")

        # Text boxes ask for little space and stretch to fill what's there, so buttons are never cut off.

        # --- AI response area (read-only) ---
        ai_response_frame = tk.LabelFrame(main_frame, text="AI Response")
        ai_response_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        ai_response_frame.grid_rowconfigure(0, weight=1)
        ai_response_frame.grid_columnconfigure(0, weight=1)

        self.text_ai_description = tk.Text(ai_response_frame, width=40, height=8,
                                           state="disabled", wrap="word")
        self.text_ai_description.grid(row=0, column=0, padx=(5, 0), pady=5, sticky="nsew")
        ai_scrollbar = tk.Scrollbar(ai_response_frame, command=self.text_ai_description.yview)
        ai_scrollbar.grid(row=0, column=1, padx=(0, 5), pady=5, sticky="ns")
        self.text_ai_description.config(yscrollcommand=ai_scrollbar.set)
        # Styles for the diagnosis: original code in red, the AI's replacement in green.
        self.text_ai_description.tag_configure("heading", font=("TkDefaultFont", 10, "bold"),
                                               spacing1=8, spacing3=2)
        self.text_ai_description.tag_configure("file", font=("TkDefaultFont", 10, "bold"),
                                               spacing1=6)
        self.text_ai_description.tag_configure("muted", foreground="#555555")
        self.text_ai_description.tag_configure("label_original", foreground="#a1260d",
                                               font=("TkDefaultFont", 9, "bold"), lmargin1=10)
        self.text_ai_description.tag_configure("label_replacement", foreground="#1e6b34",
                                               font=("TkDefaultFont", 9, "bold"), lmargin1=10)
        self.text_ai_description.tag_configure("code_original", font="TkFixedFont",
                                               background="#fdecea", lmargin1=10, lmargin2=10)
        self.text_ai_description.tag_configure("code_replacement", font="TkFixedFont",
                                               background="#e6f4ea", lmargin1=10, lmargin2=10)

        ai_status_frame = tk.LabelFrame(ai_response_frame, text="Status")
        ai_status_frame.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        self.text_status_description = tk.Text(ai_status_frame, width=40, height=2,
                                           state="disabled", wrap="word")
        self.text_status_description.pack(fill="x", padx=5, pady=5)

        # Enabled once a diagnosis is shown; the developer makes the final call on the fix.
        decision_frame = tk.Frame(ai_response_frame)
        decision_frame.grid(row=2, column=0, columnspan=2, pady=5)
        self.button_accept = tk.Button(decision_frame, text="Accept fix", state="disabled",
                                       command=lambda: self.decide("accept"))
        self.button_accept.pack(side="left", padx=5)
        self.button_reject = tk.Button(decision_frame, text="Reject fix", state="disabled",
                                       command=lambda: self.decide("reject"))
        self.button_reject.pack(side="left", padx=5)
        self.button_modify = tk.Button(decision_frame, text="Modify fix", state="disabled",
                                       command=self.open_modify_dialog)
        self.button_modify.pack(side="left", padx=5)

        self.button_test_fix = tk.Button(decision_frame, text="Test fix", state="disabled",
                                         command=self.test_fix)
        self.button_test_fix.pack(side="left", padx=5)

        self.button_copy_fix = tk.Button(decision_frame, text="Copy fix", state="disabled",
                                         command=self.copy_fix)
        self.button_copy_fix.pack(side="left", padx=5)

        # sprint 4
        self.button_test_case = tk.Button(decision_frame, text="Request Test Case", state="disabled",
                                       command=lambda: self.show_test_case(self.current_bug))
        self.button_test_case.pack(side="left", padx=5)

        # -- AI response history ---
        ai_history_frame = tk.LabelFrame(main_frame, text="AI History")
        ai_history_frame.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")
        ai_history_frame.grid_rowconfigure(1, weight=1)
        ai_history_frame.grid_rowconfigure(3, weight=2)
        ai_history_frame.grid_columnconfigure(0, weight=1)
        tk.Checkbutton(
            ai_history_frame,
            text="Save new AI history locally",
            variable=self.save_history_var,
        ).grid(row=0, column=0, columnspan=2, padx=5, sticky="w")
        self.list_ai_history = tk.Listbox(ai_history_frame, width=30, height=4,
                                          activestyle="dotbox")
        self.list_ai_history.grid(row=1, column=0, padx=(5, 0), pady=5, sticky="nsew")
        history_scrollbar = tk.Scrollbar(ai_history_frame, command=self.list_ai_history.yview)
        history_scrollbar.grid(row=1, column=1, padx=(0, 5), pady=5, sticky="ns")
        self.list_ai_history.config(yscrollcommand=history_scrollbar.set)
        self.list_ai_history.bind("<<ListboxSelect>>", self.show_selected_history)
        history_button_frame = tk.Frame(ai_history_frame)
        history_button_frame.grid(row=2, column=0, columnspan=2, padx=5, pady=(0, 5), sticky="w")
        tk.Button(
            history_button_frame,
            text="Remove selected",
            command=self.remove_selected_history,
        ).pack(side="left", padx=5)
        self.text_ai_history_detail = tk.Text(ai_history_frame, width=30, height=4,
                                              state="disabled", wrap="word")
        self.text_ai_history_detail.grid(row=3, column=0, columnspan=2, padx=5, pady=5,
                                         sticky="nsew")

        # --- Bug input area ---
        bug_description_frame = tk.LabelFrame(main_frame, text="Bug Description")
        bug_description_frame.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
        bug_description_frame.grid_rowconfigure(1, weight=1)
        bug_description_frame.grid_columnconfigure((0, 1), weight=1, uniform="input")
        tk.Label(bug_description_frame, text="What's wrong?", anchor="w").grid(
            row=0, column=0, padx=5, sticky="w")
        tk.Label(bug_description_frame, text="Error output / stack trace (optional)", anchor="w").grid(
            row=0, column=1, padx=5, sticky="w")
        self.entry_bug_description = tk.Text(bug_description_frame, width=20, height=6,
                                             wrap="word")
        self.entry_bug_description.grid(row=1, column=0, padx=5, pady=(0, 5), sticky="nsew")
        # Fixed-width font so tracebacks keep their indentation.
        self.entry_error_output = tk.Text(bug_description_frame, width=20, height=6,
                                          wrap="word", font="TkFixedFont")
        self.entry_error_output.grid(row=1, column=1, padx=5, pady=(0, 5), sticky="nsew")

        file_frame = tk.LabelFrame(main_frame, text="File Information")
        file_frame.grid(row=1, column=1, padx=5, pady=5, sticky="nsew")
        file_frame.grid_rowconfigure(1, weight=1)
        file_frame.grid_columnconfigure(0, weight=1)
        self.label_file_count = tk.Label(file_frame, anchor="w")
        self.label_file_count.grid(row=0, column=0, columnspan=2, padx=5, sticky="ew")
        self.list_files = tk.Listbox(file_frame, width=30, height=4, selectmode="extended",
                                     activestyle="none")
        self.list_files.grid(row=1, column=0, padx=(5, 0), pady=5, sticky="nsew")
        file_scrollbar = tk.Scrollbar(file_frame, command=self.list_files.yview)
        file_scrollbar.grid(row=1, column=1, padx=(0, 5), pady=5, sticky="ns")
        self.list_files.config(yscrollcommand=file_scrollbar.set)
        file_button_frame = tk.Frame(file_frame)
        file_button_frame.grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky="w")
        tk.Button(file_button_frame, text="Attach files", command=self.retrieve_file).pack(side="left", padx=5)
        self.button_attach_folder = tk.Button(file_button_frame, text="Attach folder", command=self.attach_folder)
        self.button_attach_folder.pack(side="left", padx=5)
        tk.Button(file_button_frame, text="Remove selected", command=self.remove_selected_files).pack(side="left", padx=5)
        tk.Button(file_button_frame, text="Clear files", command=self.clear_files).pack(side="left", padx=5)

        button_frame = tk.Frame(bug_description_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=5)
        self.button_submit = tk.Button(button_frame, text="Submit bug", command=self.submit_bug)
        self.button_submit.pack(side="left", padx=5)

        self.attached_file = []
        self.root = root
        self.ui_updates = Queue()
        self.history_store = HistoryStore()
        self.history_entries = {}
        self.history_order = []
        self.history_save_flags = {}
        try:
            for entry in self.history_store.load():
                history_id = entry["id"]
                self.history_entries[history_id] = {
                    "description": entry["description"],
                    "ai_response": entry["ai_response"],
                    "decision": entry["decision"],
                }
                self.history_order.append(history_id)
                self.history_save_flags[history_id] = True
        except (OSError, sqlite3.Error) as error:
            messagebox.showerror(
                "History could not be loaded",
                f"Saved history could not be read: {error}",
                parent=root,
            )
        self._refresh_history_list()
        self.show_welcome()
        self.current_bug = None         # the bug whose diagnosis is on screen
        self.current_history_id = None
        self.refresh_file_list()
        root.after(50, self._process_ui_updates)
        Thread(target=self._watch_ai_status, daemon=True).start()
        root.mainloop()

    # ---------------- interaction ----------------

    def submit_bug(self):

        the_bug = Bug_Report('', '', self.attached_file)

        the_bug.set_bug_description(self.entry_bug_description.get('1.0', 'end').strip())
        the_bug.set_error_output(self.entry_error_output.get('1.0', 'end').strip())
        if not the_bug.get_bug_description():
            messagebox.showwarning("Empty", "Please describe the bug first.")
            return

        self.set_input_buttons("disabled")
        history_id = uuid.uuid4().hex
        self.history_save_flags[history_id] = self.save_history_var.get()
        description = the_bug.get_bug_description()
        self.update_history(history_id, description, "Submitting...")
        self.set_status("Submitting bug...")

        # Network calls run in a background thread so the UI stays responsive.
        Thread(
            target=self._process_bug,
            args=(description, the_bug, history_id),
            daemon=True,
        ).start()

    def _process_bug(self, description: str, the_bug: Bug_Report, history_id: str):
        try:
            bug_id = post_bug(the_bug)
            the_bug.set_bug_id(bug_id)
        except Exception as e:
            self.ui_updates.put(
                lambda error=e: self.finish_failed_submission(
                    history_id, description, error
                )
            )
            return

        self.ui_updates.put(
            lambda: self.mark_diagnosis_pending(history_id, description)
        )
        try:
            response = get_AI_response(bug_id)
            the_bug.set_ai_response(response["answer"])
            the_bug.set_diagnosis(response["diagnosis"])
        except Exception as e:
            self.ui_updates.put(
                lambda error=e: self.finish_failed_diagnosis(
                    history_id, description, error
                )
            )
            return
        self.ui_updates.put(
            lambda: self.finish_submission(the_bug, description, history_id)
        )

    def decide(self, decision: str, edited_fix: list | None = None):
        the_bug, history_id = self.current_bug, self.current_history_id
        self.set_decision_buttons("disabled")
        self.set_status("Recording your decision...")
        Thread(
            target=self._process_decision,
            args=(the_bug, history_id, decision, edited_fix),
            daemon=True,
        ).start()

    def _process_decision(self, the_bug: Bug_Report, history_id: str, decision: str,
                          edited_fix: list | None = None):
        try:
            bug_id = the_bug.get_bug_id()
            if bug_id is None:
                raise RuntimeError("The bug report has not been submitted.")
            post_decision(bug_id, decision, edited_fix)
        except Exception as e:
            self.ui_updates.put(
                lambda error=e: self.finish_failed_decision(the_bug, error)
            )
            return
        self.ui_updates.put(
            lambda: self.finish_decision(the_bug, history_id, decision, edited_fix)
        )

    def open_modify_dialog(self):
        """Let the user edit the AI's replacement code, then save it as a "modify" decision."""
        if self.current_bug is None:
            messagebox.showwarning(
                "No bug report",
                "Submit a bug report before modifying a suggested fix.",
                parent=self.root,
            )
            return

        fixes = self.current_bug.get_proposed_fix()
        dialog = tk.Toplevel(self.root)
        dialog.title("Modify suggested fix")
        dialog.transient(self.root)
        dialog.grab_set()   # keep the main window locked while editing
        tk.Label(dialog, anchor="w", justify="left",
                 text="Edit the replacement code below. The original is shown for reference.").pack(
            fill="x", padx=10, pady=(10, 0))

        editors = []
        for fix in fixes:
            original = fix.get("original", "").rstrip()
            replacement = fix.get("replacement", "").rstrip()
            height = max(3, min(10, max(original.count("\n"), replacement.count("\n")) + 2))
            frame = tk.LabelFrame(dialog, text=fix.get("file", "?"))
            frame.pack(fill="both", expand=True, padx=10, pady=5)
            tk.Label(frame, text="Original", fg="#a1260d").pack(anchor="w", padx=5)
            text_original = tk.Text(frame, width=90, height=height, font="TkFixedFont",
                                    background="#fdecea", wrap="none")
            text_original.insert("1.0", original)
            text_original.config(state="disabled")
            text_original.pack(fill="x", padx=5)
            tk.Label(frame, text="Replacement (edit this)", fg="#1e6b34").pack(anchor="w", padx=5, pady=(5, 0))
            text_replacement = tk.Text(frame, width=90, height=height, font="TkFixedFont",
                                       background="#e6f4ea", wrap="none", undo=True)
            text_replacement.insert("1.0", replacement)
            text_replacement.pack(fill="both", expand=True, padx=5, pady=(0, 5))
            editors.append((fix, text_replacement))

        def save():
            edited_fix = [
                {"file": fix.get("file", ""), "original": fix.get("original", ""),
                 "replacement": editor.get("1.0", "end-1c")}
                for fix, editor in editors
            ]
            if all(e["replacement"].rstrip() == f.get("replacement", "").rstrip()
                   for e, (f, _) in zip(edited_fix, editors)):
                messagebox.showinfo("No changes",
                                    "You haven't changed the fix. Edit the replacement, "
                                    "or close this window and use Accept fix.", parent=dialog)
                return
            dialog.destroy()
            self.decide("modify", edited_fix)

        buttons = tk.Frame(dialog)
        buttons.pack(pady=10)
        tk.Button(buttons, text="Save modified fix", command=save).pack(side="left", padx=5)
        tk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)
        self.modify_dialog, self.modify_editors, self.modify_save = dialog, editors, save
        editors[0][1].focus_set()

    def copy_fix(self):
        """Copy the replacement code, so the user can paste it into their own file."""
        fixes = self.current_bug.get_current_fix()
        self.root.clipboard_clear()
        self.root.clipboard_append("\n\n".join(fix.get("replacement", "").rstrip() for fix in fixes))
        self.set_status("Replacement code copied. Paste it over the original code in "
                        + ", ".join(dict.fromkeys(fix.get("file", "your file") for fix in fixes)) + ".")

    def test_fix(self):
        """Let the user choose test files to run on the original code and on the fixed code."""
        test_paths = filedialog.askopenfilenames(title="Choose the pytest files to run",
                                                 filetypes=[("Python files", "*.py")])
        if test_paths:
            self.run_tests(self.current_bug, self.current_history_id, list(test_paths))

    def run_tests(self, the_bug: Bug_Report, history_id: str, test_paths: list = (),
                  test_code: str = "", on_done=None):
        """Test the fix with the user's test files, or with test_code written by the AI.

        on_done(message) is called with the outcome, for windows that show it themselves.
        """
        fix = the_bug.get_current_fix()
        if the_bug is self.current_bug:
            self.button_test_fix.config(state="disabled")
        self.set_status("Running the tests on the original code and the fixed code...", show_timer=True)

        def finish(results, error):
            message = self.finish_test_fix(the_bug, history_id, fix, results, error)
            if on_done:
                on_done(message)
            elif error:
                messagebox.showerror("Fix not tested", message, parent=self.root)

        def work():
            results = validate_fix(the_bug.get_files(), test_paths, fix, test_code=test_code)
            if test_code:
                results["summary"] += " (AI-written test)"
            return results

        self.run_in_background(work, finish)

    def finish_test_fix(self, the_bug: Bug_Report, history_id: str, fix: list,
                        results: dict | None, error: Exception | None) -> str:
        """Record and show the results. Returns a message describing the outcome."""
        is_current = the_bug is self.current_bug
        if is_current:
            self.button_test_fix.config(state="normal")
        if error:
            self.set_status("The fix could not be tested.")
            return str(error)
        if fix is not the_bug.get_current_fix():
            message = "The fix changed while the tests were running. Test it again."
            self.set_status(message)
            return message

        the_bug.set_test_results(results)
        if the_bug.get_decision():
            self.save_decision_to_history(the_bug, history_id)
        message = f"{TEST_VERDICTS[results['verdict']]}. {results['summary']}."
        if is_current:
            self.load_AI_response(the_bug)
            self.text_ai_description.see('end')
            self.set_status(message)
        return message

    # ---------------- helpers ----------------

    def run_in_background(self, work, done):
        """Run work() in a thread, then call done(result, error) on the UI thread."""
        def run():
            result = error = None
            try:
                result = work()
            except Exception as e:
                error = e
            self.ui_updates.put(lambda: done(result, error))

        Thread(target=run, daemon=True).start()

    def _watch_ai_status(self):
        while True:
            try:
                status = get_ai_status()
            except Exception:
                status = "no backend"
            text, color = AI_STATUS[status]
            self.ui_updates.put(lambda t=text, c=color: self.label_ai_status.config(text=f"\u25cf {t}", fg=c))
            time.sleep(2 if status == "no backend" else 15)

    def _process_ui_updates(self):
        self.root.after(50, self._process_ui_updates)
        while True:
            try:
                update = self.ui_updates.get_nowait()
            except Empty:
                break
            update()

    @staticmethod
    def _submission_error_message(error: Exception) -> str:
        return (
            f"Request failed: {error}\n\n"
            "Please try a debugging-focused report that includes:\n"
            "- What you expected to happen\n"
            "- What actually happened\n"
            "- Steps or input to reproduce the problem\n"
            "- The relevant code and full error message or traceback"
        )

    def finish_failed_submission(
        self, history_id: str, description: str, error: Exception
    ):
        self.update_history(history_id, description, f"Submission failed: {error}")
        self.show_submission_error(self._submission_error_message(error))

    def show_submission_error(self, message: str):
        self.set_input_buttons("normal")
        self.set_status("Request failed. Your description was kept so you can edit and retry.")
        messagebox.showerror("Request failed", message)

    def mark_diagnosis_pending(self, history_id: str, description: str):
        self.update_history(history_id, description, "Diagnosis pending...")
        self.set_status("Report submitted. Waiting for the AI...", show_timer=True)

    def finish_failed_diagnosis(
        self, history_id: str, description: str, error: Exception
    ):
        self.update_history(history_id, description, f"Diagnosis failed: {error}")
        # The AI failed, not the report, so skip the advice on writing a better one.
        self.show_submission_error(str(error))

    def finish_submission(
        self, the_bug: Bug_Report, description: str, history_id: str
    ):
        self.update_history(history_id, description, the_bug.get_ai_response())
        self.load_AI_response(the_bug)
        if self.entry_bug_description.get('1.0', 'end').strip() == description:
            self.entry_bug_description.delete('1.0', 'end')
        if self.entry_error_output.get('1.0', 'end').strip() == the_bug.get_error_output():
            self.entry_error_output.delete('1.0', 'end')
        if self.attached_file == the_bug.get_files():
            self.clear_files()
        self.current_bug, self.current_history_id = the_bug, history_id
        self.set_input_buttons("normal")
        self.set_decision_buttons("normal")
        # sprint 4: test cases stay available after the user decides on the fix
        self.button_test_case.config(state="normal")
        fix_state = "normal" if the_bug.get_proposed_fix() else "disabled"
        self.button_test_fix.config(state=fix_state)
        self.button_copy_fix.config(state=fix_state)
        if the_bug.get_proposed_fix():
            self.set_status("AI response received. Review and test the suggested fix, "
                            "then accept, modify or reject it.")
        else:
            self.set_status("AI response received, but there is no suggested fix to accept.")

    def finish_decision(self, the_bug: Bug_Report, history_id: str, decision: str,
                        edited_fix: list | None = None):
        the_bug.set_decision(decision)
        label = DECISION_LABELS[decision]
        if edited_fix:
            the_bug.set_edited_fix(edited_fix)
            if the_bug is self.current_bug:
                self.load_AI_response(the_bug)   # show the user's version
        self.save_decision_to_history(the_bug, history_id)
        self.set_status(f"Suggested fix {label.lower()}.")

    def save_decision_to_history(self, the_bug: Bug_Report, history_id: str):
        """Record the decision along with the test evidence for the fix."""
        decision, results = the_bug.get_decision(), the_bug.get_test_results()
        text = DECISION_LABELS[decision]
        if results:
            text += f"\n{TEST_VERDICTS[results['verdict']]}\n{results['summary']}"
        elif decision != "reject":
            text += " (not tested)"
        text += "".join(f"\n\nYour fix for {fix['file']}:\n{fix['replacement']}"
                        for fix in the_bug.get_edited_fix() or [])
        self.update_history(history_id, the_bug.get_bug_description(),
                            the_bug.get_ai_response(), decision=text)

    def finish_failed_decision(self, the_bug: Bug_Report, error: Exception):
        # Let the user retry, unless a newer diagnosis has replaced this one on screen.
        if the_bug is self.current_bug:
            self.set_decision_buttons("normal")
        self.set_status("Your decision could not be saved. Please try again.")
        messagebox.showerror("Decision not saved", f"Request failed: {error}")

    def set_input_buttons(self, state: Literal["normal", "disabled"]):
        # Disabled while a report is being sent or files are being chosen, to prevent double submissions.
        self.button_submit.config(state=state)
        self.button_attach_folder.config(state=state)

    def set_decision_buttons(self, state: Literal["normal", "disabled"]):
        # Accept and Modify need a suggested fix; Reject is always available.
        has_fix = bool(self.current_bug and self.current_bug.get_proposed_fix())
        fix_state = state if has_fix else "disabled"
        self.button_accept.config(state=fix_state)
        self.button_modify.config(state=fix_state)
        self.button_reject.config(state=state)

    def show_welcome(self):
        text = self.text_ai_description
        text.config(state="normal")
        text.insert('end', "How to fix a bug\n", "heading")
        text.insert('end', "1. Describe the bug below, and paste any error message.\n"
                           "2. Attach your files, or attach a folder and let the AI choose the files.\n"
                           "3. Click Submit bug. The AI's explanation and suggested fix will appear here.\n")
        text.config(state="disabled")

    def load_AI_response(self, the_bug: Bug_Report):
        text = self.text_ai_description
        text.config(state="normal")
        text.delete('1.0', 'end')

        diagnosis = the_bug.get_diagnosis()
        if not diagnosis or diagnosis.get("parse_error"):
            # The AI didn't reply in the expected format: show what it said as-is.
            text.insert('end', the_bug.get_ai_response())
            if diagnosis:
                text.insert('end', "\nThe AI's reply wasn't in the expected format, "
                                   "so no suggested fix can be shown.\n", "muted")
        elif the_bug.get_edited_fix():
            self._insert_diagnosis(dict(diagnosis, proposed_fix=the_bug.get_edited_fix()),
                                   fix_heading="Your modified fix")
        else:
            self._insert_diagnosis(diagnosis)
        if the_bug.get_proposed_fix():
            self._insert_test_results(the_bug.get_test_results())

        text.see('1.0')
        text.config(state="disabled")

    def _insert_diagnosis(self, d: dict, fix_heading: str = "Suggested fix"):
        text = self.text_ai_description
        text.insert('end', "Summary\n", "heading")
        text.insert('end', f"{d.get('summary', '')}\n")
        text.insert('end', f"Confidence: {d.get('confidence', 'unknown')}\n", "muted")

        text.insert('end', "Explanation\n", "heading")
        text.insert('end', f"{d.get('explanation', '')}\n")

        locations = d.get("suspected_locations", [])
        if locations:
            text.insert('end', "Where the bug is likely to be\n", "heading")
            for loc in locations:
                where = loc.get("file", "?")
                if loc.get("function"):
                    where += f" in {loc['function']}()"
                if loc.get("line"):
                    where += f", line {loc['line']}"
                text.insert('end', f"• {where}: {loc.get('reason', '')}\n")

        fixes = d.get("proposed_fix", [])
        text.insert('end', f"{fix_heading}\n", "heading")
        if not fixes:
            text.insert('end', "The AI didn't suggest a code change.\n", "muted")
        for fix in fixes:
            text.insert('end', f"{fix.get('file', '?')}\n", "file")
            text.insert('end', "Original\n", "label_original")
            text.insert('end', f"{fix.get('original', '').rstrip()}\n", "code_original")
            text.insert('end', "Replacement\n", "label_replacement")
            text.insert('end', f"{fix.get('replacement', '').rstrip()}\n", "code_replacement")

    def _insert_test_results(self, results: dict | None):
        text = self.text_ai_description
        text.insert('end', "Test results\n", "heading")
        if not results:
            text.insert('end', "This fix hasn't been tested yet. Click Test fix to run your own tests on it.\n", "muted")
            return
        text.insert('end', f"{TEST_VERDICTS[results['verdict']]}\n{results['summary']}\n")
        for test in results["tests"]:
            passed = test["after"] == "passed"
            text.insert('end', f"{test['name']}\n", "file")
            text.insert('end', f"Original code: {test['before']}. Fixed code: {test['after']}.\n",
                        "code_replacement" if passed else "code_original")
            if test["message"] and not passed:
                text.insert('end', f"{test['message']}\n", "muted")

    def retrieve_file(self):
        paths = filedialog.askopenfilenames(title="Attach source files to the bug report")
        new_paths = [p for p in paths if p not in self.attached_file]
        if new_paths:
            self.attached_file.extend(new_paths)
            self.refresh_file_list()
            self.list_files.see('end')

    def attach_folder(self):
        """Let the AI choose the files in a project folder that are relevant to the bug."""
        description = self.entry_bug_description.get('1.0', 'end').strip()
        if not description:
            messagebox.showinfo("Describe the bug first", "Describe the bug first, so the AI can tell "
                                "which files are relevant.", parent=self.root)
            return
        folder = filedialog.askdirectory(title="Choose the project folder")
        if not folder:
            return
        error_output = self.entry_error_output.get('1.0', 'end').strip()
        self.set_input_buttons("disabled")
        self.set_status("The AI is choosing the relevant files...", show_timer=True)
        self.run_in_background(lambda: select_files(folder, description, error_output), self.finish_attach_folder)

    def finish_attach_folder(self, paths: list | None, error: Exception | None):
        self.set_input_buttons("normal")
        if error:
            self.set_status("No files were attached.")
            messagebox.showerror("Files not attached", str(error), parent=self.root)
            return
        self.attached_file.extend(p for p in paths if p not in self.attached_file)
        self.refresh_file_list()
        self.set_status(f"The AI chose {len(paths)} file{'s' if len(paths) != 1 else ''}. "
                        "Check the list under File Information, then submit the bug.")

    def remove_selected_files(self):
        selected = set(self.list_files.curselection())
        self.attached_file = [p for i, p in enumerate(self.attached_file) if i not in selected]
        self.refresh_file_list()

    def clear_files(self):
        self.attached_file = []
        self.refresh_file_list()

    def refresh_file_list(self):
        # Names are shown the same way they're sent to the AI.
        self.list_files.delete(0, 'end')
        for name in relative_names(self.attached_file):
            self.list_files.insert('end', name)
        count = len(self.attached_file)
        self.label_file_count.config(
            text=f"{count} file{'s' if count != 1 else ''} attached" if count else "No files attached"
        )

    def update_history(self, bug_id: str, description: str, ai_response: str, decision: str = ""):
        if bug_id not in self.history_save_flags:
            return  # the user removed this entry, so later updates shouldn't bring it back

        is_new = bug_id not in self.history_entries
        if is_new:
            self.history_order.append(bug_id)
        self.history_entries[bug_id] = {
            "description": description,
            "ai_response": ai_response,
            "decision": decision,
        }

        selection = self.list_ai_history.curselection()
        selected_id = self.history_order[selection[0]] if selection else None
        if is_new or selected_id is None:
            selected_id = bug_id

        if self.history_save_flags.get(bug_id, False):
            try:
                self.history_store.save(bug_id, description, ai_response, decision)
            except (OSError, sqlite3.Error) as error:
                self.history_save_flags[bug_id] = False
                self.save_history_var.set(False)
                messagebox.showerror(
                    "History could not be saved",
                    f"This report will remain available until the app closes, "
                    f"but could not be saved locally: {error}",
                    parent=self.root,
                )

        self._refresh_history_list(selected_id)

    def _refresh_history_list(self, selected_id: str | None = None):
        self.list_ai_history.delete(0, "end")
        for index, history_id in enumerate(self.history_order, start=1):
            preview = self.history_entries[history_id]["description"].replace("\n", " ").strip()
            if len(preview) > 55:
                preview = preview[:52] + "..."
            self.list_ai_history.insert("end", f"Report {index}: {preview}")

        if not self.history_order:
            self.text_ai_history_detail.config(state="normal")
            self.text_ai_history_detail.delete("1.0", "end")
            self.text_ai_history_detail.config(state="disabled")
            return
        if selected_id not in self.history_entries:
            selected_id = self.history_order[-1]
        selected_index = self.history_order.index(selected_id)
        self.list_ai_history.selection_set(selected_index)
        self.list_ai_history.activate(selected_index)
        self.list_ai_history.see(selected_index)
        self.show_selected_history()

    def remove_selected_history(self):
        selection = self.list_ai_history.curselection()
        if not selection:
            messagebox.showinfo(
                "No history selected",
                "Select a history entry to remove.",
                parent=self.root,
            )
            return

        history_id = self.history_order[selection[0]]
        if not messagebox.askyesno(
            "Remove history",
            "Remove the selected AI history entry?",
            parent=self.root,
        ):
            return

        if self.history_save_flags.get(history_id, False):
            try:
                self.history_store.delete(history_id)
            except (OSError, sqlite3.Error) as error:
                messagebox.showerror(
                    "History could not be removed",
                    f"The selected history could not be removed: {error}",
                    parent=self.root,
                )
                return

        selected_index = selection[0]
        self.history_order.remove(history_id)
        del self.history_entries[history_id]
        self.history_save_flags.pop(history_id, None)
        next_selected_id = None
        if self.history_order:
            next_selected_id = self.history_order[min(selected_index, len(self.history_order) - 1)]
        self._refresh_history_list(next_selected_id)

    def show_selected_history(self, _event=None):
        selection = self.list_ai_history.curselection()
        if not selection:
            return

        history_id = self.history_order[selection[0]]
        entry = self.history_entries[history_id]
        details = (
            f"Bug Description:\n{entry['description']}\n\n"
            f"AI Response:\n{entry['ai_response']}\n"
        )
        if entry["decision"]:
            details += f"\nDecision: {entry['decision']}\n"

        self.text_ai_history_detail.config(state="normal")
        self.text_ai_history_detail.delete("1.0", "end")
        self.text_ai_history_detail.insert("end", details)
        self.text_ai_history_detail.config(state="disabled")

    def set_status(self, status_message: str, show_timer: bool = False):
        """Show a message. With show_timer, count the seconds until the next message replaces it."""
        self.current_status = this_status = object()
        started = time.monotonic()

        def show():
            if self.current_status is not this_status:
                return  # a newer message replaced this one
            seconds = f" {int(time.monotonic() - started)}s" if show_timer else ""
            self.text_status_description.config(state="normal")
            self.text_status_description.delete('1.0', 'end')
            self.text_status_description.insert('end', status_message + seconds)
            self.text_status_description.config(state="disabled")
            if show_timer:
                self.root.after(1000, show)

        show()

    # sprint 4
    def show_test_case(self, the_bug: Bug_Report | None):
        if the_bug is None:
            messagebox.showwarning(
                "No bug report",
                "Submit a bug report before requesting a test case.",
                parent=self.root,
            )
            return

        self.test_case_window = TestCaseWindow(self, the_bug, self.current_history_id)


