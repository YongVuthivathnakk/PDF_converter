import sys
import os
from PyQt5.QtWidgets import QApplication
from ui_window import ConverterWindow

def main():
    # Create application
    app = QApplication(sys.argv)
    
    # Create and show main window
    window = ConverterWindow()
    window.show()
    
    # Start event loop
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()