from PyQt5.QtCore import Qt, QSettings, QByteArray, QDir
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QFileDialog, QSlider, QVBoxLayout, QWidget, QPushButton, QHBoxLayout

import sys

class TransparentImageViewer(QMainWindow):
    def __init__(self, image_path, app):
        super().__init__()
        self.app = app
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.label = QLabel(self)
        self.pixmap = QPixmap(image_path)
        self.label.setPixmap(self.pixmap)
        self.setCentralWidget(self.label)
        
        self.setMinimumSize(100, 100)
        self.resize(self.pixmap.width(), self.pixmap.height())
        self.setWindowOpacity(0.5)

        # Restore previous geometry if exists
        self.settings = QSettings("MyApp", "TransparentImageViewer")
        self.restoreGeometry(self.settings.value("geometry", QByteArray()))
        
    def closeEvent(self, event):
        # Save geometry before closing
        self.settings.setValue("geometry", self.saveGeometry())
        event.accept()
        self.app.select_image()  # Restart the file selection process

    def resizeEvent(self, event):
        scaled_pixmap = self.pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.label.setPixmap(scaled_pixmap)
        super().resizeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            QApplication.quit()

class OpacitySliderWindow(QWidget):
    def __init__(self, viewer, app):
        super().__init__()
        self.viewer = viewer
        self.app = app
        self.initUI()
        
        # Restore previous geometry if exists
        self.settings = QSettings("MyApp", "OpacitySliderWindow")
        self.restoreGeometry(self.settings.value("geometry", QByteArray()))

    def initUI(self):
        self.setWindowTitle('Adjust Opacity')
        self.setMinimumSize(300, 100)
        
        layout = QVBoxLayout()

        self.slider = QSlider(Qt.Horizontal, self)
        self.slider.setMinimum(10)
        self.slider.setMaximum(100)
        self.slider.setValue(50)  # Initial opacity value (50% = 0.5 opacity)
        self.slider.setTickPosition(QSlider.TicksBelow)
        self.slider.setTickInterval(10)
        self.slider.valueChanged.connect(self.change_opacity)

        # Create a quit button
        self.quit_button = QPushButton("Quit", self)
        self.quit_button.clicked.connect(self.quit_application)
        
        # Add slider and button to the layout
        layout.addWidget(self.slider)
        layout.addWidget(self.quit_button)

        self.setLayout(layout)

    def change_opacity(self, value):
        opacity = value / 100.0
        self.viewer.setWindowOpacity(opacity)

    def quit_application(self):
        self.viewer.close()  # Close the image viewer window
        QApplication.quit()  # Close the entire application

    def closeEvent(self, event):
        # Save geometry before closing
        self.settings.setValue("geometry", self.saveGeometry())
        self.viewer.close()  # Close the image viewer window
        event.accept()
        QApplication.quit()  # Close the entire application

class ImageApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.viewer = None
        self.slider_window = None
        self.select_image()  # Start the file selection process

    def select_image(self):
        # Load last directory
        settings = QSettings("MyApp", "TransparentImageViewer")
        last_dir = settings.value("lastDir", QDir.homePath())

        # Open a file dialog to select an image, starting from the last directory
        image_path, _ = QFileDialog.getOpenFileName(None, 'Select Image', last_dir, 'Images (*.png *.jpg *.jpeg *.bmp *.gif)')
        
        # If an image is selected, open the transparent image viewer and the opacity slider
        if image_path:
            # Save the current directory
            settings.setValue("lastDir", QDir(image_path).absolutePath())

            self.viewer = TransparentImageViewer(image_path, self)
            self.slider_window = OpacitySliderWindow(self.viewer, self)
            
            self.viewer.show()
            self.slider_window.show()

            self.app.exec_()

if __name__ == '__main__':
    ImageApp()
