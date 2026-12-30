import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

def preprocess_image(image_path):
    """Load and preprocess the plant image."""
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Image not found: {image_path}")
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    return img, img_rgb

def segment_plant(img):
    """
    Segment plant (green regions) from background using HSV color masking.
    Returns binary mask of plant pixels.
    """

    # b,g,r = cv2.split(img)####
    # green_mask = (g > r) & (g > b)####

    # img_blur = cv2.GaussianBlur(img, (5,5), 0) ####
    # hsv = cv2.cvtColor(img_blur, cv2.COLOR_BGR2HSV)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # Define green color range for plants
    lower_green = np.array([25, 30, 30])
    upper_green = np.array([90, 255, 255])

    # lower_green = np.array([35, 80, 50])
    # upper_green = np.array([85, 255, 255])

    mask = cv2.inRange(hsv, lower_green, upper_green)

    # Morphological operations to clean up mask
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)

    # mask = mask & green_mask ####

    return mask

def calculate_plant_height(mask):
    """
    Calculate plant height in pixels from the binary mask.
    Returns height, top_y, bottom_y coordinates.
    """
    rows = np.any(mask > 0, axis=1)
    if not np.any(rows):
        return 0, 0, 0

    top_y = np.argmax(rows)           # First row with plant pixels
    bottom_y = len(rows) - np.argmax(rows[::-1]) - 1  # Last row with plant pixels
    height_px = bottom_y - top_y

    return height_px, top_y, bottom_y

def calculate_leaf_area(mask):
    """
    Calculate total leaf area as number of green pixels.
    Returns total area in pixels² and individual contour areas.
    """
    total_area_px = np.sum(mask > 0)

    # Find individual leaf contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour_areas = [cv2.contourArea(c) for c in contours if cv2.contourArea(c) > 100]

    return total_area_px, contour_areas, contours

def pixels_to_real_units(px_value, px_per_cm=None, reference_object_cm=None, reference_object_px=None):
    """
    Convert pixel measurements to real-world units.
    Provide either px_per_cm directly, or reference object size.
    """
    if px_per_cm:
        return px_value / px_per_cm
    elif reference_object_cm and reference_object_px:
        scale = reference_object_cm / reference_object_px
        return px_value * scale
    else:
        return None  # Cannot convert without scale reference

def visualize_results(img_rgb, mask, top_y, bottom_y, contours, height_px, total_area_px, px_per_cm=None):
    """Visualize segmentation and measurements on the image."""
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    # Original image
    axes[0].imshow(img_rgb)
    axes[0].set_title("Original Image")
    axes[0].axis("off")

    # Segmentation mask
    axes[1].imshow(mask, cmap='Greens')
    axes[1].set_title("Plant Segmentation Mask")
    axes[1].axis("off")

    # Annotated result
    result = img_rgb.copy()
    # Draw contours
    cv2.drawContours(result, contours, -1, (255, 165, 0), 2)
    # Draw height line
    cols = np.where(np.any(mask > 0, axis=0))[0]
    if len(cols) > 0:
        mid_x = int(np.mean(cols))
        cv2.line(result, (mid_x, top_y), (mid_x, bottom_y), (255, 0, 0), 3)
        cv2.putText(result, f"Height: {height_px}px", (mid_x + 10, (top_y + bottom_y) // 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

    axes[2].imshow(result)
    axes[2].set_title("Measurements Overlay")
    axes[2].axis("off")

    plt.tight_layout()
    plt.savefig("plant_measurements_output.png", dpi=150)
    plt.show()
    print("Output saved to: plant_measurements_output.png")

def analyze_plant(image_path, px_per_cm=None, reference_object_cm=None, reference_object_px=None):
    """
    Main function to analyze plant image and extract measurements.

    Args:
        image_path        : Path to plant image
        px_per_cm         : Scale factor (pixels per cm), if known
        reference_object_cm  : Size of reference object in cm (e.g., ruler)
        reference_object_px  : Size of same reference object in pixels
    """
    print(f"\n{'='*50}")
    print(f"  Analyzing Plant Image: {image_path}")
    print(f"{'='*50}")

    # Step 1: Load image
    img, img_rgb = preprocess_image(image_path)
    h, w = img.shape[:2]
    print(f"Image dimensions: {w}px × {h}px")

    # Step 2: Segment plant
    mask = segment_plant(img)

    # Step 3: Calculate height
    height_px, top_y, bottom_y = calculate_plant_height(mask)
    # print(f"\n📏 Plant Height : {height_px} pixels")

    # Step 4: Calculate leaf area
    total_area_px, contour_areas, contours = calculate_leaf_area(mask)
    # print(f"🌿 Total Leaf Area : {total_area_px} pixels²")
    # print(f"🍃 Number of Leaf Regions Detected: {len(contour_areas)}")

    # Step 5: Convert to real-world units (optional)
    height_cm = pixels_to_real_units(height_px, px_per_cm, reference_object_cm, reference_object_px)
    area_cm2  = pixels_to_real_units(total_area_px, px_per_cm**2 if px_per_cm else None,
                                      reference_object_cm, reference_object_px)

    if height_cm:
        print(f"\n📐 Plant Height (real-world): {height_cm:.2f} cm")
    if area_cm2:
        print(f"📐 Leaf Area (real-world)   : {area_cm2:.2f} cm²")

    # Step 6: Visualize
    # visualize_results(img_rgb, mask, top_y, bottom_y, contours, height_px, total_area_px, px_per_cm)

    return {
        "image_path"     : image_path,
        "image_size"     : (w, h),
        "height_px"      : height_px,
        "height_cm"      : height_cm,
        "leaf_area_px2"  : total_area_px,
        "leaf_area_cm2"  : area_cm2,
        "num_leaf_regions": len(contour_areas),
        "leaf_region_areas": contour_areas
    }


# ─────────────────────────────────────────────
# USAGE
# ─────────────────────────────────────────────
# if __name__ == "__main__":
#     # Basic usage (pixel measurements only)
#     results = analyze_plant(r"C:\Users\Sunitha\plantpro\captured_images\baby-corn-plant-1024x613.webp")

#     # With scale factor (if you know 1 cm = 30 pixels in your image)
#     # results = analyze_plant("plant.jpg", px_per_cm=30)

#     # With reference object (e.g., a ruler of 10 cm that is 300 pixels wide in the image)
#     # results = analyze_plant("plant.jpg", reference_object_cm=10, reference_object_px=300)

#     print("\n--- Full Results ---")
#     for k, v in results.items():
#         print(f"  {k}: {v}")