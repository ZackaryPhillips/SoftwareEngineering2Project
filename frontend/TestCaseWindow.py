import tkinter as tk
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

        print(f'update_window invoked')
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
        update_description = ''
        success = False
        fail_attempt = 0
        while fail_attempt < 3 and not success:
            try:
                update_description = get_test_case(the_bug.get_bug_id())
                success = True

            except Exception as e:
                fail_attempt += 1
                time.sleep(2.0)

        if not success:
            update_description = 'unable to load test case'
        else:
            print('load test case successful')

        print('passed api call line')
        update_description = self.parse_response(update_description)
        self.update_window(update_description)

    def parse_response(self, response: str) -> str:
        print(f"parse_response method invoked")

        new_response = ''
        count = 16
        while count < len(response) - 3:
            new_response += response[count]
            count += 1

        return new_response
        
   