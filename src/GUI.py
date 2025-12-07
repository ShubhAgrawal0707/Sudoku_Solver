Python 3.13.2 (tags/v3.13.2:4f8bb39, Feb  4 2025, 15:23:48) [MSC v.1942 64 bit (AMD64)] on win32
Type "help", "copyright", "credits" or "license()" for more information.
>>> import tkinter as tk
... from tkinter import filedialog, messagebox
... from PIL import Image, ImageTk
... import cv2
... import numpy as np  
... from solver import get_board  # Import the get_board function for solving Sudoku
... from tensorflow.keras.models import load_model
... import imutils
... 
... 
... # Set up the model for OCR
... classes = np.arange(0, 10)
... model = load_model('model-OCR.h5')  # Load your pre-trained model
... input_size = 48
... 
... def get_perspective(img, location, height=900, width=900):
...     """Applies perspective transformation to extract Sudoku board."""
...     pts1 = np.float32([location[0], location[3], location[1], location[2]])
...     pts2 = np.float32([[0, 0], [width, 0], [0, height], [width, height]])
...     matrix = cv2.getPerspectiveTransform(pts1, pts2)
...     result = cv2.warpPerspective(img, matrix, (width, height))
...     return result
... 
... 
... def find_board(img):
...     """Detects and extracts Sudoku board from the input image."""
...     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
...     bfilter = cv2.bilateralFilter(gray, 13, 20, 20)
...     edged = cv2.Canny(bfilter, 30, 180)
...     keypoints = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
...     contours = imutils.grab_contours(keypoints)
...     contours = sorted(contours, key=cv2.contourArea, reverse=True)[:15]
... 
...     location = None
...     for contour in contours:
...         approx = cv2.approxPolyDP(contour, 15, True)
        if len(approx) == 4:
            location = approx
            break
    result = get_perspective(img, location)
    return result, location


def split_boxes(board):
    """Splits the Sudoku board into 81 individual cells."""
    rows = np.vsplit(board, 9)
    boxes = []
    for r in rows:
        cols = np.hsplit(r, 9)
        for box in cols:
            box = cv2.resize(box, (input_size, input_size)) / 255.0
            boxes.append(box)
    return boxes


def display_numbers(img, numbers, color=(0, 255, 0)):
    """Displays numbers on the Sudoku board."""
    W = int(img.shape[1] / 9)
    H = int(img.shape[0] / 9)
    for i in range(9):
        for j in range(9):
            if numbers[(j * 9) + i] != 0:
                cv2.putText(img, str(numbers[(j * 9) + i]), (i * W + int(W / 2) - int((W / 4)), int((j + 0.7) * H)),
                            cv2.FONT_HERSHEY_COMPLEX, 2, color, 2, cv2.LINE_AA)
    return img


def process_image_for_sudoku(image_path):
    """Processes the image to extract the Sudoku puzzle and solve it."""
    img = cv2.imread(image_path)

    # Step 2: Detect and extract Sudoku board
    board, location = find_board(img)

    # Step 3: Process Sudoku board
    gray = cv2.cvtColor(board, cv2.COLOR_BGR2GRAY)
    rois = split_boxes(gray)
    rois = np.array(rois).reshape(-1, input_size, input_size, 1)

    # Get predictions
    prediction = model.predict(rois)
    predicted_numbers = [classes[np.argmax(p)] for p in prediction]
    board_num = np.array(predicted_numbers).astype('uint8').reshape(9, 9)

    # Solve the board
    solved_board_nums = get_board(board_num)

    # Display solved Sudoku in the cropped region
    solved_board = board.copy()
    display_numbers(solved_board, solved_board_nums.flatten())

    return solved_board, solved_board_nums, board, board_num


def upload_and_solve():
    """Handles file upload and Sudoku solving."""
    file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
    if not file_path:
        return

    try:
        # Display the input image
        display_image(file_path, input_img_label)

        # Process the image and get the solved Sudoku
        solved_image, solved_board_nums, extracted_board, board_nums = process_image_for_sudoku(file_path)

        # Save intermediate images
        cv2.imwrite("extracted_sudoku.png", extracted_board)
        cv2.imwrite("solved_sudoku.png", solved_image)

        # Display intermediate images
        display_image("extracted_sudoku.png", extracted_img_label)
        display_image("solved_sudoku.png", output_img_label)

        # Show intermediate titles and images after image upload
        extracted_label.grid(row=0, column=1, padx=20, pady=10, sticky="nsew")
        extracted_img_label.grid(row=1, column=1, padx=20, pady=10, sticky="nsew")
        output_label.grid(row=0, column=2, padx=20, pady=10, sticky="nsew")
        output_img_label.grid(row=1, column=2, padx=20, pady=10, sticky="nsew")

        messagebox.showinfo("Success", "Sudoku solved successfully!")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to solve Sudoku: {e}")


def display_image(image_path, label):
    """Displays an image in the given Tkinter label."""
    img = Image.open(image_path)
    img = img.resize((250, 250), Image.Resampling.LANCZOS)  # Resize for display
    img_tk = ImageTk.PhotoImage(img)
    label.config(image=img_tk)
    label.image = img_tk  # Keep reference to avoid garbage collection


# GUI Setup
root = tk.Tk()
root.title("Sudoku Solver")
root.geometry("900x600")  # Fixed window size of 900x600
root.config(bg="#f5f5f5")  # Background color: soft gray

# Title Label (use a modern font with large size, centered)
title_label = tk.Label(root, text="Sudoku Solver", font=("Arial", 28, "bold"), bg="#4CAF50", fg="white", pady=20)
title_label.grid(row=0, column=0, padx=20, pady=30, columnspan=3)

# Upload Button with updated color and rounded corners, centered
upload_button = tk.Button(root, text="Upload Sudoku Image", command=upload_and_solve, font=("Arial", 16), bg="#FF5733", fg="white", relief="flat", height=2, width=20)
upload_button.grid(row=1, column=0, columnspan=3, pady=30)

# Image Display Frames (single horizontal row)
image_frame = tk.Frame(root, bg="#f5f5f5")
image_frame.grid(row=2, column=0, columnspan=3, padx=20, pady=20)

# Input Image Label (hidden initially)
input_label = tk.Label(image_frame, text="Uploaded Image", bg="#f5f5f5", font=("Arial", 14, "bold"), fg="black")
input_label.grid(row=0, column=0, padx=20)
input_img_label = tk.Label(image_frame)
input_img_label.grid(row=1, column=0)

# Intermediate Image Display Labels (hidden initially)
extracted_label = tk.Label(image_frame, text="Extracted Sudoku", font=("Arial", 12, "bold"), bg="#f5f5f5", fg="#333")
extracted_img_label = tk.Label(image_frame)
output_label = tk.Label(image_frame, text="Solved Sudoku", font=("Arial", 12, "bold"), bg="#f5f5f5", fg="#333")
output_img_label = tk.Label(image_frame)

