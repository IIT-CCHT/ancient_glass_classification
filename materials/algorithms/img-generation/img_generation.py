import requests
import io
import time
from PIL import Image

API_URL = "https://api-inference.huggingface.co/models/Kvikontent/midjourney-v6"
headers = {"Authorization": "Bearer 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"}

def query(payload, retries=5, wait_time=60):
    for i in range(retries):
        response = requests.post(API_URL, headers=headers, json=payload)
        if response.status_code == 503:
            error_info = response.json()
            estimated_time = error_info.get("estimated_time", wait_time)
            print(f"Model is loading, retrying in {estimated_time} seconds...")
            time.sleep(estimated_time)
        elif response.status_code != 200:
            raise Exception(f"Request failed with status code {response.status_code}: {response.text}")
        else:
            return response.content
    raise Exception("Failed to get a valid response from the API after several retries.")

try:
    image_bytes = query({
        "inputs": "top view, circular, bomb explosion",
    })

    # Check if the response is actually an image
    if image_bytes.startswith(b'\xff\xd8\xff'):  # JPEG file signature
        image = Image.open(io.BytesIO(image_bytes))
        image.show()
    else:
        print("The response is not a valid image file. Response content:")
        print(image_bytes[:500])  # Print the first 500 bytes of the response for inspection

except Exception as e:
    print(f"An error occurred: {e}")
