import threading


# Runs the assistant in a background thread and knows nothing about the GUI
class AssistantWorker:
    def __init__(self, process, post_to_ui):
        self.process = process
        self.post_to_ui = post_to_ui

    def submit(self, message, on_result, on_error):
        threading.Thread(
            target=self._run,
            args=(message, on_result, on_error),
            daemon=True
        ).start()

    def _run(self, message, on_result, on_error):
        try:
            response = self.process(message)
        except Exception as error:
            self.post_to_ui(lambda err=error: on_error(err))
            return
        self.post_to_ui(lambda: on_result(response))
