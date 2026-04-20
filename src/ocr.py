from db import get_connection
import pytesseract
from PIL import Image
import fitz
import cv2
import numpy as np

# set tesseract path (IMPORTANT for Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class OCRProcessor:

    def preprocess_image(self, image_path):
        """Improved preprocessing for blurred + noisy images (robust OCR pipeline)"""
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError("Image not found or cannot be read")

        img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.fastNlMeansDenoising(gray, h=10)
        gaussian = cv2.GaussianBlur(gray, (0, 0), 3)
        sharp = cv2.addWeighted(gray, 1.5, gaussian, -0.5, 0)
        binary = cv2.adaptiveThreshold(
            sharp,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            10
        )

        return binary

    def extract_text_from_image(self, image_path):
        """Extract text using Tesseract with improved preprocessing"""
        try:
            # Preprocess image
            processed_img = self.preprocess_image(image_path)

            # Direct OCR on numpy array (no file saving needed)
            custom_config = r'--oem 3 --psm 6'
            text = pytesseract.image_to_string(processed_img, config=custom_config)

            return text

        except Exception as e:
            print(f"Error preprocessing image: {e}")

            # Fallback to basic extraction
            img = Image.open(image_path)
            return pytesseract.image_to_string(img)

    def extract_text_from_image_easyocr(self, image_path):
        """
        Alternative: Extract text using EasyOCR (more robust for blur)
        Install: pip install easyocr
        """
        try:
            import easyocr
            reader = easyocr.Reader(['en'])
            result = reader.readtext(image_path)
            text = "\n".join([item[1] for item in result])
            return text
        except ImportError:
            print("EasyOCR not installed. Install with: pip install easyocr")
            return self.extract_text_from_image(image_path)

    def extract_text_from_pdf_images(self, pdf_path):
        text = ""
        doc = fitz.open(pdf_path)

        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            pix = page.get_pixmap()
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            page_text = pytesseract.image_to_string(img)
            text += page_text + "\n"

        return text
    

    def save_document(self, filename, content):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO documents (filename, content)
            VALUES (?, ?)
        """, (filename, content))

        conn.commit()
        cursor.close()
        conn.close()