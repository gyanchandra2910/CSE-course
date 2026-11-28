import cv2
import matplotlib.pyplot as plt

# --- 1. Load Image ---
img = cv2.imread('pisa.jpg', 0)
rows, cols = img.shape

# --- 2. Define Parameters ---
# Angle to correct the lean
angle = 6 

# --- 3. Calculate Rotation Matrix ---
# cv2.getRotationMatrix2D takes 3 arguments:
#   1. Center of rotation (cols/2, rows/2)
#   2. Angle (Positive = Counter-Clockwise)
#   3. Scale (1.0 means keep original size)
M = cv2.getRotationMatrix2D((cols / 2, rows / 2), angle, 1)

# --- 4. Apply Transformation ---
# cv2.warpAffine applies the matrix 'M' to the image
# flags=cv2.INTER_LINEAR enables Bilinear Interpolation automatically
rotated_builtin = cv2.warpAffine(img, M, (cols, rows), flags=cv2.INTER_LINEAR)

# --- 5. Display Results ---
plt.figure(figsize=(10, 5))
plt.subplot(1, 2, 1)
plt.title("Original (Leaning)")
plt.imshow(img, cmap='gray')
plt.axis('off')

plt.subplot(1, 2, 2)
plt.title(f"Corrected (Built-in, {angle} deg)")
plt.imshow(rotated_builtin, cmap='gray')
plt.axis('off')

plt.show()