import cv2
import numpy as np
import matplotlib.pyplot as plt
import math

def manual_rotation(image, angle_degree):
    h, w = image.shape
    
    # Convert angle to radians
    theta = math.radians(angle_degree)
    
    # Pre-calculate sine and cosine
    cos_val = math.cos(theta)
    sin_val = math.sin(theta)
    
    cx, cy = w // 2, h // 2
    
    output_img = np.zeros((h, w), dtype=np.uint8)
    
    for i in range(h):          # y
        for j in range(w):      # x
            
            # Shift center to (0,0)
            x_shifted = j - cx
            y_shifted = i - cy
            
            # --- CORRECTION HERE ---
            # To rotate Counter-Clockwise (like OpenCV), we need to rotate 
            # the Output pixel 'Clockwise' to find the Source pixel.
            # In Image coordinates (Y-down), Clockwise rotation is:
            # x_in = x * cos - y * sin
            # y_in = x * sin + y * cos
            
            original_x = x_shifted * cos_val - y_shifted * sin_val + cx
            original_y = x_shifted * sin_val + y_shifted * cos_val + cy
            
            # Check boundaries
            if 0 <= original_x < w - 1 and 0 <= original_y < h - 1:
                
                # Bilinear Interpolation
                x_base = int(original_x)
                y_base = int(original_y)
                
                a = original_x - x_base
                b = original_y - y_base
                
                # Neighbors
                p1 = image[y_base, x_base]         # Top-Left
                p2 = image[y_base, x_base + 1]     # Top-Right
                p3 = image[y_base + 1, x_base]     # Bottom-Left
                p4 = image[y_base + 1, x_base + 1] # Bottom-Right
                
                # Weighted Sum
                pixel_val = (1 - a) * (1 - b) * p1 + \
                            a * (1 - b) * p2 + \
                            (1 - a) * b * p3 + \
                            a * b * p4
                
                output_img[i, j] = int(pixel_val)
                
    return output_img

# --- Main Execution ---
img = cv2.imread('pisa.jpg', 0)

# Now +5 degrees will rotate Counter-Clockwise (Left) to straighten the right-leaning tower
angle = 5 

corrected_img = manual_rotation(img, angle)

plt.figure(figsize=(10, 5))
plt.subplot(1, 2, 1)
plt.imshow(img, cmap='gray')
plt.title("Original (Leaning)")
plt.axis('off')

plt.subplot(1, 2, 2)
plt.imshow(corrected_img, cmap='gray')
plt.title(f"Corrected Manual ({angle} deg)")
plt.axis('off')

plt.show()