import cv2
import numpy as np
import matplotlib.pyplot as plt

# Load Lena and convert to grayscale
img = cv2.imread('../assets/lena.png', 0)
h, w = img.shape

# Helper Function: Manual Bilinear Interpolation
# This function maps output pixels back to input pixels using a matrix
def apply_transform(img, Matrix, out_shape):
    oh, ow = out_shape
    output = np.zeros((oh, ow), dtype=np.uint8)
    
    # Invert matrix to map Output (x,y) -> Input (u,v)
    inv_M = np.linalg.inv(Matrix)
    
    # Iterate over every pixel in the output image
    for y in range(oh):
        for x in range(ow):
            # Map output pixel back to input space
            # [u, v, 1] = inv_M * [x, y, 1]
            src_pos = inv_M @ np.array([x, y, 1])
            u, v = src_pos[0], src_pos[1]
            
            # Check if coordinate is inside input image
            if 0 <= u < w-1 and 0 <= v < h-1:
                # Bilinear Interpolation Math
                x0, y0 = int(u), int(v) # Integer part
                a, b = u - x0, v - y0   # Decimal part (weights)
                
                # Formula: Weighted average of 4 neighbors
                pixel = (1-a)*(1-b)*img[y0, x0] + a*(1-b)*img[y0, x0+1] + \
                        (1-a)*b*img[y0+1, x0] + a*b*img[y0+1, x0+1]
                
                output[y, x] = int(pixel)
    return output

# --- Define Matrices for Transformations ---

# A) Translation (Shift x=50, y=50)
M_trans = np.array([[1, 0, 50], [0, 1, 50], [0, 0, 1]])

# B) Scaling (Zoom x2)
M_scale = np.array([[2, 0, 0], [0, 2, 0], [0, 0, 1]])

# C) Rotation (30 degrees)
theta = np.radians(30)
c, s = np.cos(theta), np.sin(theta)
# Center rotation roughly
M_rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) 

# D) Shear X (Skew horizontally)
M_shx = np.array([[1, 0.5, 0], [0, 1, 0], [0, 0, 1]])

# E) Shear Y (Skew vertically)
M_shy = np.array([[1, 0, 0], [0.5, 1, 0], [0, 0, 1]])

# --- Apply & Display ---
plt.figure(figsize=(15, 10))
transforms = [
    ('Original', np.eye(3), (h, w)),
    ('Translation', M_trans, (h, w)),
    ('Scaling', M_scale, (h*2, w*2)),
    ('Rotation', M_rot, (h, w)),
    ('Shear X', M_shx, (h, int(w*1.5))),
    ('Shear Y', M_shy, (int(h*1.5), w))
]

for i, (name, mat, shape) in enumerate(transforms):
    # Only run the complex loop for transformed images
    if i == 0: res = img
    else: res = apply_transform(img, mat, shape)
        
    plt.subplot(2, 3, i+1)
    plt.imshow(res, cmap='gray')
    plt.title(name)
    plt.axis('off')

plt.tight_layout()
plt.show()