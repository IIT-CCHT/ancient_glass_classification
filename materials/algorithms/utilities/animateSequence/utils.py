from PIL import Image

def resize_with_aspect_ratio(image, target_width):
    img_width, img_height = image.size
    ratio = target_width / img_width
    new_width = int(img_width * ratio)
    new_height = int(img_height * ratio)
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
