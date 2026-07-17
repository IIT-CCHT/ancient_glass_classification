
from torch.utils.data import Dataset
from PIL import Image
import os

class CrackDataset(Dataset):
    def __init__(self, image_dirs, mask_dirs, transform=None):
        self.image_dirs = image_dirs
        self.mask_dirs = mask_dirs
        self.transform = transform
        self.images = self._get_files(image_dirs)
        self.masks = self._get_files(mask_dirs)

    def _get_files(self, dirs):
        files = []
        for d in dirs:
            files.extend([os.path.join(d, f) for f in os.listdir(d)])
        return files

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        img_path = self.images[idx]
        mask_path = self.masks[idx]  # Assuming corresponding masks have same file names
        image = Image.open(img_path).convert("RGB")
        mask = Image.open(mask_path).convert("L")
        if self.transform:
            image = self.transform(image)
            mask = self.transform(mask)
        return image, mask



'''from torch.utils.data import  Dataset
from PIL import Image
import os

class CrackDataset(Dataset):
    def __init__(self, image_dir, mask_dir, transform=None):
        self.image_dir = image_dir
        self.mask_dir = mask_dir
        self.transform = transform
        self.images = os.listdir(image_dir)

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        img_name = self.images[idx]
        image = Image.open(os.path.join(self.image_dir, img_name)).convert("RGB")
        mask = Image.open(os.path.join(self.mask_dir, img_name)).convert("L")
        if self.transform:
            image = self.transform(image)
            mask = self.transform(mask)
        return image, mask
'''