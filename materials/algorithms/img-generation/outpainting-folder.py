import openai
from PIL import Image
import requests
from io import BytesIO
import os

openai.api_key = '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'

def outpaint_image(image_path, prompt):
    with open(image_path, "rb") as image_file:
        response = openai.images.edit(
            image=image_file,
            mask=image_file,
            prompt=prompt,
            n=1,
            size="1024x1024"
        )
    return response.data[0].url

def process_images_in_folder(input_folder, output_folder, prompt):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for filename in os.listdir(input_folder):
        if filename.endswith(".png") or filename.endswith(".jpg") or filename.endswith(".jpeg"):
            image_path = os.path.join(input_folder, filename)
            try:
                print(f"Processing {filename}...")
                outpainted_image_url = outpaint_image(image_path, prompt)
                
                # Download the outpainted image
                response = requests.get(outpainted_image_url)
                outpainted_image = Image.open(BytesIO(response.content))

                # Save the outpainted image
                output_path = os.path.join(output_folder, filename)
                outpainted_image.save(output_path)
                print(f"Saved outpainted image to {output_path}")
            except Exception as e:
                print(f"Failed to process {filename}: {e}")

# Example usage
input_folder = "./generated-no-crizzling"
output_folder = "./output-inpaint-no-crizzling"
prompt = "Image captured with a 5x magnification microscope of a glass slide"

process_images_in_folder(input_folder, output_folder, prompt)
