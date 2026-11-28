import cv2
import matplotlib.pyplot as plt
from skimage.exposure import match_histograms

# Load images
img_dark = cv2.imread('pout-dark.jpg', 0)
img_bright = cv2.imread('pout-bright.jpg', 0)

if img_dark is None or img_bright is None:
    print("Images not found.")
else:
    # 1. Built-in Histogram Equalization (OpenCV)
    # Automatically normalizes brightness and increases contrast
    eq_img_builtin = cv2.equalizeHist(img_dark)

    # 2. Built-in Histogram Matching (Scikit-Image)
    # Matches the cumulative distribution of 'image' to 'reference'
    matched_img_builtin = match_histograms(img_dark, img_bright)

    # --- Display Results ---
    plt.figure(figsize=(15, 5))

    # Row 1: Equalization
    plt.subplot(1, 3, 1)
    plt.imshow(img_dark, cmap='gray')
    plt.title("Original (Dark)")
    plt.axis('off')

    plt.subplot(1, 3, 2)
    plt.imshow(eq_img_builtin, cmap='gray')
    plt.title("Built-in Equalization")
    plt.axis('off')

    # Row 1: Matching
    plt.subplot(1, 3, 3)
    plt.imshow(matched_img_builtin, cmap='gray')
    plt.title("Built-in Matching\n(Matched to Bright)")
    plt.axis('off')

    plt.show()