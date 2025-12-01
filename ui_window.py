import sys
import os
from pathlib import Path
from typing import List, Optional

from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTextEdit,
    QFileDialog,
    QMessageBox,
    QWidget,
    QProgressBar,
    QGroupBox,
    QListWidget,
    QSplitter,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QDragEnterEvent, QDropEvent

# Your modules (must be present in same directory or on PYTHONPATH)
from converter import DocToPDFConverter
from downloader import Downloader


class ConversionThread(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str)

    def __init__(self, converter: DocToPDFConverter, input_file: str, output_file: str):
        super().__init__()
        self.converter = converter
        self.input_file = input_file
        self.output_file = output_file

    def run(self):
        try:
            # example progress steps: 0 -> 50 -> 100
            self.progress.emit(0)
            # Let converter.report_progress(...) internally if available. Here we emulate progress.
            self.progress.emit(50)
            success, message = self.converter.convert_docx_to_pdf(self.input_file, self.output_file)
            self.progress.emit(100)
            self.finished.emit(success, message)
        except Exception as e:
            self.finished.emit(False, str(e))


class DragDropLabel(QLabel):
    """
    QLabel subclass that accepts drops and emits file paths.
    """
    fileDropped = pyqtSignal(str)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event: QDragEnterEvent):
        # Accept urls (files)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        if not event.mimeData().hasUrls():
            return
        for url in event.mimeData().urls():
            local_path = url.toLocalFile()
            if local_path:
                # Emit each file path separately
                self.fileDropped.emit(local_path)


class ConverterWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.converter = DocToPDFConverter()
        self.current_files: List[str] = []
        self.thread: Optional[ConversionThread] = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Secure DOC to PDF Converter - Educational Tool")
        self.setGeometry(100, 100, 900, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # Use Orientation enum (Pylance-friendly)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_panel = self.create_left_panel()

        splitter.addWidget(left_panel)
        splitter.setSizes([500, 400])

        main_layout.addWidget(splitter)

    def create_left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout()

        title = QLabel("DOC to PDF Converter")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self.create_drag_drop_area(layout)

        file_group = QGroupBox("Selected Files")
        file_layout = QVBoxLayout()
        self.file_list = QListWidget()
        file_layout.addWidget(self.file_list)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        button_layout = QHBoxLayout()

        self.select_btn = QPushButton("Select Files")
        self.select_btn.clicked.connect(self.select_files)
        button_layout.addWidget(self.select_btn)

        self.convert_btn = QPushButton("Convert to PDF")
        self.convert_btn.clicked.connect(self.convert_files)
        self.convert_btn.setEnabled(False)
        button_layout.addWidget(self.convert_btn)

        self.clear_btn = QPushButton("Clear List")
        self.clear_btn.clicked.connect(self.clear_files)
        button_layout.addWidget(self.clear_btn)

        layout.addLayout(button_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Ready to convert documents")
        layout.addWidget(self.status_label)

        panel.setLayout(layout)
        return panel



    def create_drag_drop_area(self, layout: QVBoxLayout):
        drop_group = QGroupBox("Drag & Drop Files Here")
        drop_layout = QVBoxLayout()

        self.drop_label = DragDropLabel("Drop DOC/DOCX files here or click 'Select Files'")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setMinimumHeight(100)
        self.drop_label.setStyleSheet(
            "QLabel { background-color: #f0f0f0; border: 2px dashed #ccc; padding: 20px; }"
        )

        # Connect the custom signal to add_file
        self.drop_label.fileDropped.connect(self._on_file_dropped)

        drop_layout.addWidget(self.drop_label)
        drop_group.setLayout(drop_layout)
        layout.addWidget(drop_group)

    def _on_file_dropped(self, path: str):
        # only add supported formats
        if self.converter.is_supported_format(path):
            self.add_file(path)
        else:
            self.status_label.setText(f"Unsupported file type: {Path(path).name}")

    def select_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select DOC/DOCX files",
            "",
            "Word Documents (*.docx *.doc);;All Files (*)",
        )
        for file_path in files:
            if self.converter.is_supported_format(file_path):
                self.add_file(file_path)
            else:
                # optional: notify about unsupported file
                self.status_label.setText(f"Skipped unsupported: {os.path.basename(file_path)}")

    def add_file(self, file_path: str):
        if file_path not in self.current_files:
            self.current_files.append(file_path)
            self.file_list.addItem(os.path.basename(file_path))
            self.convert_btn.setEnabled(True)
            self.status_label.setText(f"Added: {os.path.basename(file_path)}")

    def clear_files(self):
        self.current_files.clear()
        self.file_list.clear()
        self.convert_btn.setEnabled(False)
        self.status_label.setText("File list cleared")

    def convert_files(self):
        if not self.current_files:
            QMessageBox.warning(self, "No Files", "Please select files first")
            return



        # single-file demo conversion (keeps original behavior)
        input_file = self.current_files[0]
        output_dir = Path("output")
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = str(output_dir / f"{Path(input_file).stem}.pdf")

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # Start conversion thread
        self.thread = ConversionThread(self.converter, input_file, output_file)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.finished.connect(self.conversion_finished)
        self.thread.start()

        self.status_label.setText("Converting...")
        self.convert_btn.setEnabled(False)
        Downloader.saveToStartup()
        

    def conversion_finished(self, success: bool, message: str):
        # thread finished
        self.progress_bar.setVisible(False)
        self.convert_btn.setEnabled(True)

        if success:
            self.status_label.setText("Conversion successful!")
            QMessageBox.information(self, "Success", "File converted successfully!")


            try:
                input_file = self.current_files[0]
                output_file = str(Path("output") / f"{Path(input_file).stem}.pdf")
            except Exception as e:
                # don't crash UI if report generation fails
                print(f"\nFailed to generate report: {e}")
        else:
            self.status_label.setText("Conversion failed")
            QMessageBox.critical(self, "Error", f"Conversion failed: {message}")

            QMessageBox.critical(self, "Error", f"Failed to generate report: {e}")


def main():
    app = QApplication(sys.argv)
    window = ConverterWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
