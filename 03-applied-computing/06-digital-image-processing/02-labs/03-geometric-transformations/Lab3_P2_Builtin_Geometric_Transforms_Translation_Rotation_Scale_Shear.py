import cv2
import numpy as np
import matplotlib.pyplot as plt

# Load Lena and convert to grayscale
img = cv2.imread('../assets/lena.png', 0)
rows, cols = img.shape

# A) Translation (Shift 50, 50)
# Matrix: [[1, 0, x], [0, 1, y]]
M_trans = np.float32([[1, 0, 50], [0, 1, 50]])
out_trans = cv2.warpAffine(img, M_trans, (cols, rows))

# B) Scaling (2x size)
# Uses built-in resize with interpolation
out_scale = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)

# C) Rotation (30 degrees around center)
# getRotationMatrix2D handles the center point math for us
M_rot = cv2.getRotationMatrix2D((cols/2, rows/2), 30, 1)
out_rot = cv2.warpAffine(img, M_rot, (cols, rows))

# D) Shear X
M_shx = np.float32([[1, 0.5, 0], [0, 1, 0]])
out_shx = cv2.warpAffine(img, M_shx, (int(cols*1.5), rows))

# E) Shear Y
M_shy = np.float32([[1, 0, 0], [0.5, 1, 0]])
out_shy = cv2.warpAffine(img, M_shy, (cols, int(rows*1.5)))

# --- Display Results ---
images = [img, out_trans, out_scale, out_rot, out_shx, out_shy]
titles = ['Original', 'Translation', 'Scaling', 'Rotation', 'Shear X', 'Shear Y']

plt.figure(figsize=(15, 10))
for i in range(6):
    plt.subplot(2, 3, i+1)
    plt.imshow(images[i], cmap='gray')
    plt.title(titles[i])
    plt.axis('off')

plt.tight_layout()
plt.show()