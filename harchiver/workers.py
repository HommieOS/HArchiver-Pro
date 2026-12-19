"""Run slow file jobs off the interface thread."""
from PySide6.QtCore import QThread, Signal


class Worker(QThread):
    progress = Signal(int)

    def __init__(self, steps):
        super().__init__()
        self.steps, self.error, self.result = steps, None, None

    def run(self):
        try:
            for i, step in enumerate(self.steps, 1):
                self.result = step()
                self.progress.emit(i)
        except Exception as err:
            self.error = err
