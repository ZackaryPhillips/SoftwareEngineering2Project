import tkinter as tk
from tkinter import messagebox, filedialog
from lib.model import Bug_Report

# sprint 4
import time
from threading import Thread
from api import get_test_case

class TestCaseWindow:    

    def __init__(self, the_bug: Bug_Report):
        root = tk.Tk()
        root.title("Test Case Window")
        root.geometry("1000x700")

        # --- Test Case Description Area ---
        test_case_frame = tk.LabelFrame(root, text="Test Case Description")
        test_case_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")

        self.text_test_case_description = tk.Text(test_case_frame, width=100, height=30,
                                           state="disabled", wrap="word")
        self.text_test_case_description.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.text_test_case_description.config(state="normal")
        self.text_test_case_description.insert('end', 'Loading test case...')
        self.text_test_case_description.see('end')
        self.text_test_case_description.config(state="disabled")

        self.initiate_test_case(the_bug)
        
        root.mainloop()

    def update_window(self, update_info: str):

        print(f'update_window invoked; update_info={update_info}')
        self.text_test_case_description.config(state="normal")
        self.text_test_case_description.delete('1.0', 'end')
        self.text_test_case_description.insert('end', update_info)
        self.text_test_case_description.see('end')
        self.text_test_case_description.config(state="disabled")

    def initiate_test_case(self, the_bug: Bug_Report):

        # Create thread to retrieve test case network call.
        Thread(
            target=self._retrieve_test_case,
            args=(the_bug,),
            daemon=True,
        ).start()

    def _retrieve_test_case(self, the_bug: Bug_Report):        

        print('retrieve_test_case invoked')
        print(get_test_case(the_bug.get_bug_id()))
        print('passed api call line')
        update_description = "window has been updated=" + the_bug.description
        self.update_window(update_description)

        # return the_bug.description

   