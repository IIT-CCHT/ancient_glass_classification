
import openai
from PIL import Image
import requests
from PIL import Image
from io import BytesIO

openai.api_key = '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'



def outpaint_image(prompt):
    response = openai.images.edit(
        image=open("./input/no-crizzling2.png", "rb"),
        mask=open("./input/no-crizzling2.png", "rb"),
        prompt=prompt,
        n=1,
        size="1024x1024"
        )

    return response.data[0].url


# Example usage
prompt = "Image captured with a 5x magnification microscope of a glass slide "
outpainted_image_url = outpaint_image(prompt)
print("Outpainted image URL:", outpainted_image_url)

# Download the outpainted image
response = requests.get(outpainted_image_url)
outpainted_image = Image.open(BytesIO(response.content))

# Display the image
outpainted_image.show()

# Save the image if desired
outpainted_image.save("./output/no-crizzling2.png")
