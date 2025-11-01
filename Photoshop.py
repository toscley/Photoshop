from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from PyQt5.QtCore import Qt, QRect, QObject, QEvent
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QLabel, QComboBox, QFileDialog, QMessageBox, QInputDialog
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen
import sys

current_image = None
image_path = None
window = None
combo = None
undo_stack = []
redo_stack = []
crop_mode = False
start_point = None
end_point = None

app = QApplication([])
edit = QWidget()
edit.setWindowTitle('Photoshop.exe')
edit.resize(720, 560)
button1 = QPushButton('Open')
button2 = QPushButton('Save')
button3 = QPushButton('↶')
button4 = QPushButton('↷')
box = QComboBox()
box.addItems(["Select Action", "Image Info", "Grayscale", "Rotate Left", "Rotate Right", "Flip Horizontal", "Enhance Contrast", "Crop", "Resize"])
box.model().item(0).setEnabled(False)
image = QLabel('No Image')
image.setAlignment(Qt.AlignCenter)
image.setStyleSheet('border : 1px solid gray; background : #f0f0f0;')

line1 = QHBoxLayout()
line1.addWidget(button1)
line1.addWidget(button3)
line1.addWidget(button4)

line2 = QHBoxLayout()
line2.addWidget(box, alignment = Qt.AlignLeft)
line2.addWidget(button2, alignment = Qt.AlignRight)

line3 = QVBoxLayout()
line3.addLayout(line1)
line3.addWidget(image)
line3.addLayout(line2)

edit.setLayout(line3)

def show_image() :
    global current_image, image
    if current_image is None : 
        return
    rgb_image = current_image.convert("RGBA")
    data = rgb_image.tobytes("raw", "RGBA")
    qimage = QImage(data, rgb_image.width, rgb_image.height, QImage.Format_RGBA8888)
    pixmap = QPixmap.fromImage(qimage)
    image.setPixmap(pixmap.scaled(image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

def open_image():
    global current_image, image_path
    file_path, _ = QFileDialog.getOpenFileName(window, "Open Image", "", "Images (*.png *.jpg *.jpeg)")
    if file_path:
        current_image = Image.open(file_path)
        image_path = file_path
        undo_stack.clear()
        redo_stack.clear()
        show_image()

def save() :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image to save!")
        return
    file_path, _ = QFileDialog.getSaveFileName(window, "Save Image", "", "PNG Files(*.png);; JPG Files(*.jpg);; JPEG Files(*.jpeg)")
    if file_path :
        current_image.save(file_path)
        QMessageBox.information(window, "Saved", "Image saved succesfully!")

def info() :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    Image_size = current_image.size
    Image_format = current_image.format
    Image_type = current_image.mode
    info_text = f" Size : {Image_size}\n Format : {Image_format}\n Type :{Image_type}\n"
    QMessageBox.information(window, "Image Information", info_text)

def gray() :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    current_image = current_image.convert('L')
    show_image()

def rotate(direction) :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    if direction == "left" :
        current_image = current_image.rotate(90, expand = True)
    elif direction == "right" :
        current_image = current_image.rotate(-90, expand = True)
    show_image()

def mirror() :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    current_image = ImageOps.mirror(current_image)
    show_image()

def enhance() :
    global current_image
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    image = ImageEnhance.Contrast(current_image)
    current_image = image.enhance(1.5)
    show_image()

def crop() :
    global current_image, crop_mode, start_point, end_point
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    crop_mode = True
    start_point = None
    end_point = None
    QMessageBox.information(window, "Crop Mode", "Click and drag on the image to crop.")

def apply_crop():
    global current_image, start_point, end_point, crop_mode
    if not start_point or not end_point:
        crop_mode = False
        return

    label_w, label_h = image.width(), image.height()
    img_w, img_h = current_image.size
    x_ratio = img_w / label_w
    y_ratio = img_h / label_h

    x1 = int(min(start_point.x(), end_point.x()) * x_ratio)
    y1 = int(min(start_point.y(), end_point.y()) * y_ratio)
    x2 = int(max(start_point.x(), end_point.x()) * x_ratio)
    y2 = int(max(start_point.y(), end_point.y()) * y_ratio)

    if x2 - x1 > 5 and y2 - y1 > 5:
        current_image = current_image.crop((x1, y1, x2, y2))
        show_image()
    crop_mode = False

def mouse_press(event):
    global start_point, end_point
    if crop_mode and event.button() == Qt.LeftButton:
        start_point = event.pos()
        end_point = start_point
        image.update()

def mouse_move(event):
    global end_point
    if crop_mode and start_point:
        end_point = event.pos()
        image.update()

def mouse_release(event):
    global end_point
    if crop_mode and event.button() == Qt.LeftButton:
        end_point = event.pos()
        apply_crop()
        image.update()

def paint_overlay(event):
    QLabel.paintEvent(image, event)
    if crop_mode and start_point and end_point:
        painter = QPainter(image)
        pen = QPen(Qt.red, 2, Qt.DashLine)
        painter.setPen(pen)
        rect = QRect(start_point, end_point)
        painter.drawRect(rect)

image.mousePressEvent = mouse_press
image.mouseMoveEvent = mouse_move
image.mouseReleaseEvent = mouse_release
image.paintEvent = paint_overlay

def resize() :
    global current_image 
    if current_image is None :
        QMessageBox.warning(window, "Warning", "No image opened")
        return
    push_undo()
    width, ok1 = QInputDialog.getInt(window, "Resize", "Enter new width :", current_image.width, 1, 5000)
    if not ok1 :
        return
    height, ok2 = QInputDialog.getInt(window, "Resize", "Enter new height :", current_image.height, 1, 5000)
    if not ok2 :
        return
    current_image = current_image.resize((width, height))
    show_image()

def push_undo():
    global current_image, undo_stack
    if current_image :
        undo_stack.append(current_image.copy())
    show_image()

def undo() : 
    global current_image, undo_stack, redo_stack
    if undo_stack :
        redo_stack.append(current_image.copy())
        current_image = undo_stack.pop()
    show_image()

def redo() :
    global current_image, undo_stack, redo_stack
    if redo_stack :
        undo_stack.append(current_image.copy())
        current_image = redo_stack.pop()
    show_image()

def apply_option() :
    option = box.currentText()
    if option == "Image Info" :
        info()
    elif option == "Grayscale" :
        gray()
    elif option == "Rotate Left" :
        rotate("left")
    elif option == "Rotate Right" :
        rotate("right")
    elif option == "Flip Horizontal" :
        mirror()
    elif option == "Enhance Contrast" :
        enhance()
    elif option == "Crop" :
        crop()
    elif option == "Resize" :
        resize()
    print(f"Selected : {option}")
    box.setCurrentIndex(0)
box.currentIndexChanged.connect(apply_option)

button1.clicked.connect(open_image)
button2.clicked.connect(save)
button3.clicked.connect(undo)
button4.clicked.connect(redo)

edit.show()
app.exec_()
