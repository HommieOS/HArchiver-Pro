"""Toolbar and keyboard actions. Each builds a list of steps and runs them in a Worker."""
import os, time
from pathlib import Path
from PySide6.QtWidgets import QDialog, QInputDialog, QListWidget, QMessageBox, QVBoxLayout
from . import core, recent
from .nav import kind_of
from .workers import Worker


class Actions:
    def __init__(self, win):
        self.win, self.clip, self.cut, self.worker, self.undo_stack = win, [], False, None, []

    # helpers
    def tab(self):
        return self.win.stack.currentWidget()

    def folder(self):
        path = self.tab().path
        return path if kind_of(path) == "folder" else None

    def selected(self):
        return [] if self.folder() is None else self.tab().folder.selected()

    def say(self, text):
        self.win.status.setText(text)

    def ask(self, title, label, text=""):
        value, ok = QInputDialog.getText(self.win, title, label, text=text)
        return value.strip() if ok else ""

    def valid(self, name):
        ok = bool(name) and name not in (".", "..") and Path(name).name == name
        if name and not ok:
            QMessageBox.warning(self.win, "Harchiver Pro", "Names cannot contain folders or slashes")
        return ok

    def do(self, name):
        getattr(self, "do_" + name)()

    # running jobs
    def run(self, label, steps, log=None, done=None):
        if self.worker is not None:
            return self.say("Please wait for the current task")
        bar = self.win.progress
        bar.setRange(0, 0 if len(steps) == 1 else len(steps))
        bar.setValue(0)
        bar.show()
        worker = self.worker = Worker(steps)
        worker.progress.connect(bar.setValue)
        worker.finished.connect(lambda: self.finish(label, worker, log, done))
        self.say(label + "...")
        worker.start()

    def finish(self, label, worker, log, done):
        self.worker = None
        self.win.progress.hide()
        if log:
            self.undo_stack.append(log)
        for tab in self.win.all_tabs():
            tab.refresh()
        if worker.error is not None:
            QMessageBox.critical(self.win, label, str(worker.error))
            self.say(label + " failed")
        else:
            self.say(label + " finished")
            if done:
                done(worker.result)
        worker.deleteLater()

    # actions
    def make(self, is_dir):
        folder = self.folder()
        if folder is None:
            return self.say("Open a folder first")
        name = self.ask("New folder" if is_dir else "New file", "Name:")
        if not self.valid(name):
            return
        target, log = folder / name, []

        def job():
            target.mkdir() if is_dir else target.touch(exist_ok=False)
            log.append(("made", None, target))
        self.run("Create", [job], log)

    def do_newfolder(self):
        self.make(True)

    def do_newfile(self):
        self.make(False)

    def do_compress(self):
        items = self.selected()
        if not items:
            return self.say("Select something to compress")
        name = self.ask("Compress", "Name ending in .zip, .7z or .rar:", items[0].stem + ".zip")
        if self.valid(name):
            out, log = core.unique(self.folder() / name), []
            self.run("Compress", [lambda: (core.compress(items, out, log), recent.add(out))], log)

    def do_extract(self):
        items, folder, log = [p for p in self.selected() if p.is_file()], self.folder(), []
        if items:
            self.run("Extract", [lambda p=p: (core.extract(p, folder, log), recent.add(p)) for p in items], log)

    def hold(self, cut):
        items = self.selected()
        if items:
            self.clip, self.cut = items, cut
            self.say(f"{len(items)} item(s) {'cut' if cut else 'copied'}")

    def do_copy(self):
        self.hold(False)

    def do_cut(self):
        self.hold(True)

    def do_paste(self):
        folder, move, log = self.folder(), self.cut, []
        if folder is None or not self.clip:
            return self.say("Nothing to paste here")
        steps = [lambda p=p: core.transfer(p, folder, move, log) for p in self.clip]
        self.run("Move" if move else "Copy", steps, log,
                 done=lambda _: setattr(self, "clip", []) if move else None)

    def do_delete(self):
        items, log = self.selected(), []
        if not items:
            return
        names = "\n".join(p.name for p in items[:8]) + ("\n..." if len(items) > 8 else "")
        question = f"Move {len(items)} item(s) to the Harchiver trash?\n\n{names}"
        if QMessageBox.question(self.win, "Delete", question) == QMessageBox.Yes:
            self.run("Delete", [lambda p=p: core.trash(p, log) for p in items], log)

    def rename_steps(self, pairs, log):
        def one(old, new):
            if os.path.lexists(new):
                raise FileExistsError(f"'{new.name}' already exists")
            old.rename(new)
            log.append(("move", old, new))
        return [lambda o=o, n=n: one(o, n) for o, n in pairs]

    def do_rename(self):
        items, log = self.selected(), []
        if len(items) == 1:
            name = self.ask("Rename", "New name:", items[0].name)
            if self.valid(name) and name != items[0].name:
                pairs = [(items[0], items[0].with_name(name))]
                self.run("Rename", self.rename_steps(pairs, log), log)
        elif items:
            pattern = self.ask("Bulk rename", "Pattern ({name} old name, {n} number):", "{name}_{n}")
            if not pattern:
                return
            try:
                pairs = list(zip(items, core.bulk_names(items, pattern)))
            except ValueError as err:
                return QMessageBox.warning(self.win, "Bulk rename", str(err))
            plan = "\n".join(f"{a.name} -> {b.name}" for a, b in pairs[:12])
            if QMessageBox.question(self.win, "Apply these names?", plan) == QMessageBox.Yes:
                self.run("Rename", self.rename_steps(pairs, log), log)

    def do_undo(self):
        if not self.undo_stack:
            return self.say("Nothing to undo")
        log = self.undo_stack[-1]
        self.run("Undo", [lambda: core.undo_steps(log)],
                 done=lambda _: self.undo_stack.remove(log))

    def do_properties(self):
        items = self.selected()
        target = items[0] if items else self.folder()
        if target is None:
            return self.say("Select something first")

        def info():
            st = target.stat()
            size = (sum(f.stat().st_size for f in core.walk_files(target))
                    if target.is_dir() else st.st_size)
            text = f"{target}\nSize: {core.human(size)}\nModified: {time.ctime(st.st_mtime)}"
            return text + (f"\nSHA-256: {core.sha256(target)}" if target.is_file() else "")
        self.run("Properties", [info],
                 done=lambda text: QMessageBox.information(self.win, "Properties", text))

    def do_duplicates(self):
        root = self.folder()
        if root is None:
            return self.say("Open a folder first")
        self.run("Duplicate scan", [lambda: core.find_duplicates(root)], done=self.show_list)

    def show_list(self, paths):
        if not paths:
            return QMessageBox.information(self.win, "Duplicates", "No duplicate files found")
        dialog = QDialog(self.win)
        dialog.setWindowTitle(f"Duplicates ({len(paths)} files)")
        dialog.resize(720, 420)
        box = QVBoxLayout(dialog)
        view = QListWidget()
        view.addItems([str(p) for p in paths])
        box.addWidget(view)
        dialog.exec()

    def do_hidden(self):
        self.tab().toggle_hidden()

    def extract_some(self, archive, names):
        """Extract chosen members, or everything when names is empty, next to the archive."""
        folder, log = archive.parent, []
        label = "Extract selected" if names else "Extract all"
        self.run(label, [lambda: core.extract_some(archive, names, folder, log)], log)

    def drop(self, paths, folder, copy):
        """Files dropped on a folder or tab: move them, or copy when Ctrl was held."""
        log = []
        steps = [lambda p=p: core.transfer(p, folder, not copy, log) for p in paths]
        self.run("Copy" if copy else "Move", steps, log)
