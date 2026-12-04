class Bug_Report:

	def __init__(self, description, error_output='', files: list = None):
		self.description = description
		self.error_output = error_output	# error message / stack trace from the user
		self.files = list(files) if files else []	# paths of attached source files
		self.bug_id = None			# assigned by the backend on submit
		self.ai_response = ''		# diagnosis as plain text (shown in the history)
		self.diagnosis = None		# structured diagnosis from the backend, incl. proposed_fix
		self.decision = None		# 'accept', 'reject' or 'modify' once the user has reviewed the fix
		self.edited_fix = None		# the user's version of proposed_fix when they modify it
		self.test_results = None	# what validate_fix() found for the current fix, if it was tested

	def get_error_output(self):
		return self.error_output

	def get_bug_description(self):
		return self.description

	def get_files(self):
		return self.files

	def get_bug_id(self):
		return self.bug_id

	def get_ai_response(self):
		return self.ai_response

	def get_diagnosis(self):
		return self.diagnosis

	def get_proposed_fix(self):
		return self.diagnosis.get('proposed_fix', []) if self.diagnosis else []

	def get_decision(self):
		return self.decision

	def get_edited_fix(self):
		return self.edited_fix

	def get_current_fix(self):
		"""The fix as it stands: the user's version if they modified it, otherwise the AI's."""
		return self.get_edited_fix() or self.get_proposed_fix()

	def get_test_results(self):
		return self.test_results

	def set_error_output(self, error_output):
		self.error_output = error_output

	def set_bug_description(self, description):
		self.description = description

	def set_bug_id(self, bug_id):
		self.bug_id = bug_id

	def set_ai_response(self, ai_response):
		self.ai_response = ai_response

	def set_diagnosis(self, diagnosis):
		self.diagnosis = diagnosis

	def set_decision(self, decision):
		self.decision = decision

	def set_edited_fix(self, edited_fix):
		self.edited_fix = edited_fix
		self.test_results = None	# any earlier results were for a different fix

	def set_test_results(self, test_results):
		self.test_results = test_results

	def get_report(self):
		return f'Bug Description: \n' + \
					self.get_bug_description() + f'\n\n' + \
					'AI Response: \n' + \
					self.get_ai_response() + f'\n\n'
