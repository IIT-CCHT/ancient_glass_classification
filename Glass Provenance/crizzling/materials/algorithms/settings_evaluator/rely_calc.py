import os 
from processing import process_single_image
import cv2

def create_markdown_results(folders, params, main_folder, mask_folder):
    results = []
    processed_images = 0
    total_images = 0

    # Iterate over each folder in the list
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for filename in files:
                total_images += 1
                image_path = os.path.join(root, filename).replace("\\", "/")
                try:
                    original_image = cv2.imread(image_path)
                    output_image, mask_image, intersection_count, line_count = process_single_image(original_image, params, image_path, main_folder, mask_folder)

                    if output_image is not None:
                        processed_images += 1
                        output_image_path = os.path.join(main_folder, 'output', os.path.relpath(image_path, main_folder))
                        edges_image_path = os.path.join(main_folder, 'edges', os.path.relpath(image_path, main_folder))
                        os.makedirs(os.path.dirname(output_image_path), exist_ok=True)
                        os.makedirs(os.path.dirname(edges_image_path), exist_ok=True)

                        cv2.imwrite(output_image_path, output_image)
                        cv2.imwrite(edges_image_path, mask_image)

                        results.append((image_path, edges_image_path, output_image_path, line_count, intersection_count, filename))
                except Exception as e:
                    print(f"Failed to process {image_path}: {e}")

    print(f"Processed {processed_images} out of {total_images} images.")

    # Sort results by intersection count in descending order
    results_sorted = sorted(results, key=lambda x: x[4], reverse=True)

    # Format results into a markdown table
    markdown_table = "| Image | Edges | Detection | Lines | Intersections |\n"
    markdown_table += "|-------|-------|-----------|-------|---------------|\n"
    # Get the current directory
    current_directory = os.getcwd()

    for image_path, edges_image_path, output_image_path, line_count, intersection_count, filename in results_sorted:
        image_rel_path = os.path.relpath(image_path, current_directory).replace("\\", "/")
        edge_rel_path = os.path.relpath(edges_image_path, current_directory).replace("\\", "/")
        lines_rel_path = os.path.relpath(output_image_path, current_directory).replace("\\", "/")
        markdown_table += f"| ![[{image_rel_path}]] | ![[{edge_rel_path}]] | ![[{lines_rel_path}]] | {line_count} | {intersection_count} |\n"
        print("-", end="")  # Print "-" without newline

    # Print markdown table
    print("\nMarkdown Table:")
    print(markdown_table)

    markdown_file = 'line_detection_results1.md'

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")
    return results_sorted

def reliability(results_sorted,folders):
    count_wrong = 0
    crizzlingCount, noCrizzlingCount = count_images(folders)
    totalImages = crizzlingCount + noCrizzlingCount

    # Iterate through the results_sorted. If image path contains the string "no-crizzling" and it is in the top noCrizzlingCount, it is in the wrong place because it shouldn't have any intersection
    for i, (image_path, edges_filename, lines_filename, line_count, intersection_count, filename) in enumerate(results_sorted[:noCrizzlingCount], start=1):
        if "no-crizzling" in image_path:
            print(f"WRONG: Image {filename} appears in the first items.")
            count_wrong += 1

    rely= 1 - (count_wrong / totalImages)
    return rely

def count_images(folders):
    crizzling_count = 0
    no_crizzling_count = 0

    # Supported image file extensions
    image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')

    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(image_extensions):
                    file_path = os.path.join(root, file)
                    if "no-crizzling" in file_path:
                        no_crizzling_count += 1
                    elif "crizzling" in file_path:
                        crizzling_count += 1

    return crizzling_count, no_crizzling_count