import cv2
import numpy as np
import matplotlib.pyplot as plt

def get_histogram(image):
    """Calculates histogram manually."""
    hist = np.zeros(256, dtype=int)
    h, w = image.shape
    for i in range(h):
        for j in range(w):
            pixel_val = image[i, j]
            hist[pixel_val] += 1
    return hist

def get_cdf(hist, total_pixels):
    """Calculates Cumulative Distribution Function (CDF)."""
    cdf = np.zeros(256, dtype=float)
    current_sum = 0
    for i in range(256):
        current_sum += hist[i]
        cdf[i] = current_sum / total_pixels
    return cdf

def manual_hist_equalization(image):
    """
    Performs Histogram Equalization manually.
    Mapping Formula: s_k = T(r_k) = round((L-1) * CDF(r_k))
    """
    h, w = image.shape
    total_pixels = h * w
    
    # 1. Calculate Histogram and CDF
    hist = get_histogram(image)
    cdf = get_cdf(hist, total_pixels)
    
    # 2. Create Mapping Table (0-255 -> New Value)
    map_table = np.zeros(256, dtype=np.uint8)
    for i in range(256):
        map_table[i] = round(cdf[i] * 255)
        
    # 3. Apply Mapping to create new image
    equalized_img = np.zeros((h, w), dtype=np.uint8)
    for i in range(h):
        for j in range(w):
            equalized_img[i, j] = map_table[image[i, j]]
            
    return equalized_img

def manual_hist_matching(src_img, ref_img):
    """
    Performs Histogram Matching (Specification) manually.
    Goal: Transform src_img so its histogram matches ref_img.
    """
    h, w = src_img.shape
    src_pixels = h * w
    ref_pixels = ref_img.shape[0] * ref_img.shape[1]
    
    # 1. Calculate CDF for both Source and Reference
    src_hist = get_histogram(src_img)
    src_cdf = get_cdf(src_hist, src_pixels)
    
    ref_hist = get_histogram(ref_img)
    ref_cdf = get_cdf(ref_hist, ref_pixels)
    
    # 2. Create Mapping Table
    # For every gray level 'r' in Source, find 'z' in Reference such that
    # CDF_src(r) is closest to CDF_ref(z)
    map_table = np.zeros(256, dtype=np.uint8)
    
    for r in range(256):
        # Find z that minimizes | CDF_src(r) - CDF_ref(z) |
        # We look for the value in ref_cdf that is closest to src_cdf[r]
        closest_diff = float('inf')
        closest_z = 0
        
        for z in range(256):
            diff = abs(src_cdf[r] - ref_cdf[z])
            if diff < closest_diff:
                closest_diff = diff
                closest_z = z
        
        map_table[r] = closest_z
        
    # 3. Apply Mapping
    matched_img = np.zeros((h, w), dtype=np.uint8)
    for i in range(h):
        for j in range(w):
            matched_img[i, j] = map_table[src_img[i, j]]
            
    return matched_img

# --- Main Execution ---
# Load images in Grayscale (0 flag)
img_dark = cv2.imread('pout-dark.jpg', 0)
img_bright = cv2.imread('pout-bright.jpg', 0)

if img_dark is None or img_bright is None:
    print("Error: Images not found. Please download pout-dark.jpg and pout-bright.jpg")
else:
    # 1. Histogram Equalization
    eq_img_manual = manual_hist_equalization(img_dark)

    # 2. Histogram Matching
    matched_img_manual = manual_hist_matching(img_dark, img_bright)

    # Display Results
    plt.figure(figsize=(15, 8))
    
    plt.subplot(2, 3, 1); plt.imshow(img_dark, cmap='gray'); plt.title("Original (Pout-Dark)")
    plt.subplot(2, 3, 2); plt.imshow(eq_img_manual, cmap='gray'); plt.title("Manual Equalization")
    plt.subplot(2, 3, 3); plt.hist(eq_img_manual.ravel(), 256, [0, 256]); plt.title("Equalized Hist")
    
    plt.subplot(2, 3, 4); plt.imshow(img_bright, cmap='gray'); plt.title("Reference (Pout-Bright)")
    plt.subplot(2, 3, 5); plt.imshow(matched_img_manual, cmap='gray'); plt.title("Manual Matching")
    plt.subplot(2, 3, 6); plt.hist(matched_img_manual.ravel(), 256, [0, 256]); plt.title("Matched Hist")
    
    plt.tight_layout()
    plt.show()